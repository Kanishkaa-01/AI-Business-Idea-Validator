"""
External research service integrating Tavily Search API.
Provides bounded, deduplicated search results with graceful fallback for market and competitor research.
"""
import os
import logging
import asyncio
from typing import List, Optional, Set
from urllib.parse import urlparse, urlunparse, parse_qsl, urlencode

from app.core.config import settings
from app.models.schemas import SourceReference

logger = logging.getLogger("uvicorn.error")

# Bounded timeouts and constraints
MAX_QUERY_LENGTH = 200
MAX_SEARCH_RESULTS = 5
DEFAULT_SEARCH_TIMEOUT_SECONDS = 8.0


def is_tavily_configured() -> bool:
    """
    Checks whether a valid Tavily API key is configured.
    Safely rejects placeholders and empty keys without exposing the secret.
    """
    key = settings.TAVILY_API_KEY.strip() if settings.TAVILY_API_KEY else ""
    if not key or key == "your_tavily_api_key_here" or key.startswith("placeholder"):
        return False
    return True


def normalize_url(url: str) -> str:
    """
    Normalizes a URL for deterministic deduplication:
    - Strips leading/trailing whitespace
    - Lowercases scheme and netloc
    - Strips common marketing tracking parameters (utm_*, ref, fbclid)
    - Strips trailing slashes from path
    """
    if not url or not isinstance(url, str):
        return ""

    url_str = url.strip()
    try:
        parsed = urlparse(url_str)
        if not parsed.scheme or not parsed.netloc:
            return url_str.lower()

        # Filter out tracking query parameters
        filtered_queries = [
            (k, v)
            for k, v in parse_qsl(parsed.query, keep_blank_values=True)
            if not k.lower().startswith("utm_") and k.lower() not in {"ref", "fbclid", "gclid"}
        ]
        clean_query = urlencode(filtered_queries)

        clean_path = parsed.path.rstrip("/").lower() if parsed.path != "/" else "/"

        normalized = urlunparse((
            parsed.scheme.lower(),
            parsed.netloc.lower(),
            clean_path,
            parsed.params,
            clean_query,
            "",  # Strip fragment
        ))
        return normalized
    except Exception:
        return url_str.lower()


def _parse_tavily_response(raw_response: dict) -> List[SourceReference]:
    """
    Parses raw Tavily search response into validated, deduplicated SourceReference models.
    Treats search snippets as external evidence (evidence_status='inferred'), not verified truth.
    """
    if not isinstance(raw_response, dict):
        return []

    results_list = raw_response.get("results", [])
    if not isinstance(results_list, list):
        return []

    sources: List[SourceReference] = []
    seen_urls: Set[str] = set()

    for item in results_list:
        if not isinstance(item, dict):
            continue

        raw_url = str(item.get("url", "")).strip()
        if not raw_url:
            continue

        norm_url = normalize_url(raw_url)
        if norm_url in seen_urls:
            continue
        seen_urls.add(norm_url)

        title = str(item.get("title", "External Source")).strip() or "External Source"
        snippet = str(item.get("content", "")).strip()
        pub_date = item.get("published_date")
        pub_date_str = str(pub_date).strip() if pub_date else None

        # Truncate overly long snippet to 300 chars for clean reporting
        relevance = snippet[:300] + ("..." if len(snippet) > 300 else "") if snippet else None

        source = SourceReference(
            title=title,
            url=raw_url,
            source_type="web_search",
            relevance_summary=relevance,
            publication_date=pub_date_str,
            evidence_status="inferred",
        )
        sources.append(source)

    return sources


async def search_web(
    query: str,
    max_results: int = 3,
    topic: str = "general",
    timeout_seconds: float = DEFAULT_SEARCH_TIMEOUT_SECONDS,
) -> List[SourceReference]:
    """
    Executes a bounded web search query via TavilyClient in a non-blocking thread.
    Gracefully returns an empty list upon missing keys, network timeouts, or API errors.
    Never exposes internal credentials, keys, or provider stack traces.
    """
    if not is_tavily_configured():
        logger.info("Tavily API key not configured; skipping external web research.")
        return []

    # Sanitize and bound query
    clean_query = " ".join(query.strip().split())[:MAX_QUERY_LENGTH]
    if not clean_query:
        return []

    bounded_max_results = min(max(1, max_results), MAX_SEARCH_RESULTS)

    try:
        from tavily import TavilyClient

        client = TavilyClient(api_key=settings.TAVILY_API_KEY)

        # TavilyClient.search is synchronous; run in thread with strict timeout
        response = await asyncio.wait_for(
            asyncio.to_thread(
                client.search,
                query=clean_query,
                search_depth="basic",
                topic=topic,
                max_results=bounded_max_results,
            ),
            timeout=timeout_seconds,
        )

        sources = _parse_tavily_response(response)
        logger.info(
            "Tavily search retrieved %d unique sources for query: '%.50s...'",
            len(sources),
            clean_query,
        )
        return sources

    except asyncio.TimeoutError:
        logger.warning(
            "Tavily search timed out after %.1fs for query: '%.50s...'",
            timeout_seconds,
            clean_query,
        )
        return []

    except Exception as exc:
        # Non-sensitive error logging — NEVER log the API key or full headers
        error_name = type(exc).__name__
        logger.warning(
            "Tavily search failed gracefully (%s) for query '%.50s...': %s",
            error_name,
            clean_query,
            str(exc)[:120],
        )
        return []


async def search_market_evidence(
    industry: str,
    title: str,
    max_results: int = 3,
) -> List[SourceReference]:
    """
    Helper to search for industry trends, customer demand signals, and market opportunities.
    """
    query = f"{industry} {title} market trends customer demand growth"
    return await search_web(query=query, max_results=max_results, topic="general")


async def search_competitor_evidence(
    industry: str,
    title: str,
    max_results: int = 3,
) -> List[SourceReference]:
    """
    Helper to search for competing offerings, market alternatives, and industry solutions.
    """
    query = f"{industry} {title} top competitors alternatives market solutions"
    return await search_web(query=query, max_results=max_results, topic="general")
