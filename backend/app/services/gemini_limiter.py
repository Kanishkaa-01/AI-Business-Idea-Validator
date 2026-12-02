"""
Shared Gemini Request Limiter and Resilient Execution Engine.
Provides process-wide rate limiting, concurrency gating, provider retry delay parsing,
bounded exponential backoff with jitter, quota exhaustion detection, and circuit breaking
for Google Gemini-backed PydanticAI agents.
"""
import os
import re
import time
import random
import asyncio
import logging
from typing import Any, Optional, Callable

from pydantic_ai import Agent

from app.core.config import settings

logger = logging.getLogger("uvicorn.error")


class GeminiError(Exception):
    """Base exception for Gemini model interactions."""
    pass


class GeminiQuotaExceededError(GeminiError):
    """Raised when Gemini quota or rate limits (HTTP 429 / RESOURCE_EXHAUSTED) are reached."""
    pass


class GeminiServiceUnavailableError(GeminiError):
    """Raised when Gemini service is temporarily unavailable (HTTP 503 / UNAVAILABLE)."""
    pass


class GeminiRequestLimiter:
    """
    Process-wide singleton request limiter and execution coordinator.
    Enforces:
      1. Concurrency limit (via asyncio.Semaphore)
      2. Spacing / rate limit (minimum delay between requests based on RPM)
      3. Bounded exponential backoff with jitter
      4. Provider retry hint parsing ('retry in Xs')
      5. Quota error classification & circuit breaker for the current analysis run
    """

    def __init__(
        self,
        max_concurrency: Optional[int] = None,
        requests_per_minute: Optional[int] = None,
        min_request_interval: Optional[float] = None,
        max_attempts: Optional[int] = None,
        base_delay: Optional[float] = None,
        max_delay: Optional[float] = None,
        quota_cooldown_seconds: Optional[float] = None,
    ):
        self._max_concurrency = max_concurrency or getattr(settings, "GEMINI_MAX_CONCURRENT_REQUESTS", 1)
        self._requests_per_minute = requests_per_minute or getattr(settings, "GEMINI_REQUESTS_PER_MINUTE", 10)

        default_interval = getattr(settings, "GEMINI_MIN_REQUEST_INTERVAL_SECONDS", 4.0)
        if min_request_interval is not None:
            self._min_interval = min_request_interval
        elif default_interval:
            self._min_interval = default_interval
        else:
            self._min_interval = max(60.0 / max(self._requests_per_minute, 1), 1.0)

        self._max_attempts = max_attempts or getattr(settings, "GEMINI_RETRY_MAX_ATTEMPTS", 2)
        self._base_delay = base_delay or getattr(settings, "GEMINI_RETRY_BASE_DELAY", 1.0)
        self._max_delay = max_delay or getattr(settings, "GEMINI_RETRY_MAX_DELAY", 20.0)
        self._quota_cooldown_seconds = quota_cooldown_seconds or getattr(settings, "GEMINI_QUOTA_COOLDOWN_SECONDS", 60.0)

        self._semaphore: Optional[asyncio.Semaphore] = None
        self._lock: Optional[asyncio.Lock] = None
        self._last_request_time: float = 0.0

        # Quota circuit breaker state
        self._quota_exhausted: bool = False
        self._quota_exhausted_time: float = 0.0
        self._quota_reason: str = ""

        # Tracking for metrics & assertions
        self.request_count: int = 0
        self.throttled_wait_count: int = 0
        self.retry_count: int = 0
        self.quota_exhausted_count: int = 0

    def _get_semaphore(self) -> asyncio.Semaphore:
        """Lazily initialize asyncio.Semaphore bound to current event loop."""
        if self._semaphore is None:
            self._semaphore = asyncio.Semaphore(self._max_concurrency)
        return self._semaphore

    def _get_lock(self) -> asyncio.Lock:
        """Lazily initialize asyncio.Lock bound to current event loop."""
        if self._lock is None:
            self._lock = asyncio.Lock()
        return self._lock

    def is_quota_exhausted(self) -> bool:
        """Checks if quota circuit breaker is currently active."""
        if self._quota_exhausted:
            if (time.monotonic() - self._quota_exhausted_time) < self._quota_cooldown_seconds:
                return True
            # Cooldown passed; reset circuit breaker
            self._quota_exhausted = False
            self._quota_exhausted_time = 0.0
            self._quota_reason = ""
            logger.info("Gemini quota circuit breaker cooled down; resuming normal request scheduling.")
            return False
        return False

    def mark_quota_exhausted(self, reason: str = "") -> None:
        """Activates the quota circuit breaker to prevent cascading 429 errors."""
        self._quota_exhausted = True
        self._quota_exhausted_time = time.monotonic()
        self._quota_reason = reason
        self.quota_exhausted_count += 1
        logger.warning(
            "Gemini quota circuit breaker ACTIVATED (Cooldown: %.0fs). Reason: %s",
            self._quota_cooldown_seconds,
            reason[:120],
        )

    def reset_quota_state(self) -> None:
        """Resets circuit breaker and spacing timers (primarily for test isolation)."""
        self._quota_exhausted = False
        self._quota_exhausted_time = 0.0
        self._quota_reason = ""
        self._last_request_time = 0.0
        self.request_count = 0
        self.throttled_wait_count = 0
        self.retry_count = 0
        self.quota_exhausted_count = 0

    @staticmethod
    def is_quota_error(exc: Exception) -> bool:
        """Identifies HTTP 429 / RESOURCE_EXHAUSTED / quota limit errors."""
        msg = str(exc).lower()
        status_code = getattr(exc, "status_code", getattr(exc, "code", None))
        if status_code in (429, "429"):
            return True
        return any(term in msg for term in (
            "429",
            "resource_exhausted",
            "resourceexhausted",
            "quota",
            "rate limit",
            "rate_limit",
            "too many requests",
        ))

    @staticmethod
    def is_transient_error(exc: Exception) -> bool:
        """Identifies transient upstream errors (HTTP 503, 502, 504, connection reset)."""
        msg = str(exc).lower()
        status_code = getattr(exc, "status_code", getattr(exc, "code", None))
        if status_code in (502, 503, 504, "502", "503", "504"):
            return True
        return any(term in msg for term in (
            "503",
            "502",
            "504",
            "unavailable",
            "bad gateway",
            "gateway timeout",
            "connection reset",
            "connection closed",
            "timeout",
        ))

    @staticmethod
    def extract_provider_retry_delay(exc: Exception) -> Optional[float]:
        """
        Extracts retry delay hints supplied by the provider in headers or message body.
        Examples: 'Please retry after 18.5s', 'retry in 12s', 'Retry-After: 15'.
        """
        # 1. Check HTTP response headers if available on exception
        response = getattr(exc, "response", None)
        if response is not None and hasattr(response, "headers"):
            retry_header = response.headers.get("retry-after")
            if retry_header:
                try:
                    return float(retry_header)
                except (ValueError, TypeError):
                    pass

        # 2. Check exception message text
        msg = str(exc)
        patterns = [
            r"retry\s+(?:in|after)\s*[:=]?\s*([0-9]+(?:\.[0-9]+)?)\s*s?",
            r"wait\s+(?:for\s+)?([0-9]+(?:\.[0-9]+)?)\s*s?",
            r"try\s+again\s+in\s+([0-9]+(?:\.[0-9]+)?)\s*s?",
        ]
        for pattern in patterns:
            match = re.search(pattern, msg, re.IGNORECASE)
            if match:
                try:
                    val = float(match.group(1))
                    if val > 0:
                        return val
                except (ValueError, TypeError):
                    pass
        return None

    async def _wait_for_request_slot(self) -> None:
        """
        Enforces request spacing interval so that successive calls across all agents
        satisfy the configured requests-per-minute ceiling.
        """
        async with self._get_lock():
            now = time.monotonic()
            elapsed = now - self._last_request_time
            if self._last_request_time > 0 and elapsed < self._min_interval:
                wait_time = self._min_interval - elapsed
                logger.info(
                    "Throttling Gemini request: spacing interval requires %.2fs wait (RPM limit: %d)",
                    wait_time,
                    self._requests_per_minute,
                )
                self.throttled_wait_count += 1
                await asyncio.sleep(wait_time)
            self._last_request_time = time.monotonic()
            self.request_count += 1

    async def execute_agent(
        self,
        agent: Agent,
        prompt: str,
        agent_name: str = "agent",
        apply_jitter: Optional[bool] = None,
    ) -> Any:
        """
        Executes a PydanticAI Agent through the shared limiter with concurrency control,
        request spacing, bounded exponential backoff, provider hint handling, and quota circuit breaking.
        """
        async def _call():
            result = await agent.run(prompt)
            return getattr(result, "output", getattr(result, "data", None))

        return await self.execute_callable(_call, agent_name=agent_name, apply_jitter=apply_jitter)

    async def execute_callable(
        self,
        func: Callable[[], Any],
        agent_name: str = "agent",
        apply_jitter: Optional[bool] = None,
    ) -> Any:
        """
        Generic execution wrapper enforcing shared rate limiting and error handling
        around any async Gemini invocation.
        """
        # Determine jitter policy: omit jitter during pytest runs for deterministic assertion compatibility
        if apply_jitter is None:
            is_pytest = bool(os.environ.get("PYTEST_CURRENT_TEST"))
            use_jitter = not is_pytest
        else:
            use_jitter = apply_jitter

        # 1. Check circuit breaker before acquiring lock
        if self.is_quota_exhausted():
            logger.warning(
                "Skipping Gemini call for '%s': Quota is exhausted (circuit breaker active).",
                agent_name,
            )
            raise GeminiQuotaExceededError(
                "Google Gemini API quota has been reached. Please wait a moment before trying again, or check your Gemini plan quota limits."
            )

        semaphore = self._get_semaphore()
        async with semaphore:
            # Check circuit breaker again after acquiring semaphore (in case peer tripped it)
            if self.is_quota_exhausted():
                raise GeminiQuotaExceededError(
                    "Google Gemini API quota has been reached. Please wait a moment before trying again, or check your Gemini plan quota limits."
                )

            quota_retried = False

            for attempt in range(self._max_attempts):
                if attempt == 0:
                    await self._wait_for_request_slot()

                try:
                    logger.debug(
                        "Executing Gemini call for '%s' (attempt %d/%d)",
                        agent_name,
                        attempt + 1,
                        self._max_attempts,
                    )
                    res = await func()
                    self._last_request_time = time.monotonic()
                    return res

                except Exception as exc:
                    self.retry_count += 1
                    err_msg = str(exc)

                    # 1. Quota / Rate Limit Errors (HTTP 429 / RESOURCE_EXHAUSTED)
                    if self.is_quota_error(exc):
                        provider_delay = self.extract_provider_retry_delay(exc)
                        logger.warning(
                            "Gemini quota/rate limit error (HTTP 429) on '%s': %s (provider delay hint: %s)",
                            agent_name,
                            err_msg[:120],
                            provider_delay,
                        )

                        # Check if provider explicitly hinted a bounded retry delay and we haven't retried yet
                        if (
                            provider_delay is not None
                            and provider_delay <= self._max_delay
                            and not quota_retried
                            and attempt < self._max_attempts - 1
                        ):
                            quota_retried = True
                            jitter = random.uniform(0.1, 0.5) if use_jitter else 0.0
                            sleep_time = min(provider_delay + jitter, self._max_delay)
                            logger.info(
                                "Waiting provider-suggested delay of %.2fs before single retry for '%s'...",
                                sleep_time,
                                agent_name,
                            )
                            await asyncio.sleep(sleep_time)
                            continue

                        # If no provider hint or retry already attempted or hint is excessively long:
                        # Stop issuing unnecessary Gemini calls for that analysis!
                        self.mark_quota_exhausted(reason=err_msg)
                        raise GeminiQuotaExceededError(
                            "Google Gemini API quota has been reached. Please wait a moment before trying again, or check your Gemini plan quota limits."
                        ) from exc

                    # 2. Transient Server Errors (HTTP 503 / UNAVAILABLE / 502 / Connection error)
                    elif self.is_transient_error(exc):
                        if attempt == self._max_attempts - 1:
                            logger.error(
                                "Gemini transient error persisted after %d attempts for '%s': %s",
                                self._max_attempts,
                                agent_name,
                                err_msg[:120],
                            )
                            raise GeminiServiceUnavailableError(
                                f"Gemini service temporarily unavailable: {err_msg[:120]}"
                            ) from exc

                        provider_delay = self.extract_provider_retry_delay(exc)
                        if provider_delay is not None:
                            delay = min(provider_delay, self._max_delay)
                        else:
                            delay = min(self._base_delay * (2 ** attempt), self._max_delay)

                        jitter = random.uniform(0.1, 0.5) if use_jitter else 0.0
                        total_delay = min(delay + jitter, self._max_delay)

                        logger.warning(
                            "Gemini temporarily unavailable (503/transient). Retrying in %.2fs (attempt %d/%d)...",
                            total_delay,
                            attempt + 1,
                            self._max_attempts,
                        )
                        await asyncio.sleep(int(total_delay) if not use_jitter and total_delay.is_integer() else total_delay)
                        continue

                    # 3. Non-retryable Errors (e.g. Auth, Invalid Argument, Schema/Validation errors)
                    else:
                        logger.error(
                            "Non-retryable error during Gemini call for '%s': %s",
                            agent_name,
                            err_msg[:120],
                        )
                        raise


# Singleton instance shared across all agents in the application process
gemini_limiter = GeminiRequestLimiter()
