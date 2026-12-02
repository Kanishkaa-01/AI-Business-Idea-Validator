from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict

# Path to backend directory and backend/.env file
BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
ENV_FILE = BACKEND_DIR / ".env"


class Settings(BaseSettings):
    APP_NAME: str = "AI-Powered Business Idea Validator"
    ENVIRONMENT: str = "development"
    PORT: int = 8000
    HOST: str = "0.0.0.0"
    
    # CORS Origins allowed to interact with the API (e.g. Vite frontend)
    CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]
    
    # Gemini Configuration
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.6-flash"

    # Gemini Rate Limiting & Concurrency Settings (Free-tier safe defaults)
    GEMINI_MAX_CONCURRENT_REQUESTS: int = 1
    GEMINI_REQUESTS_PER_MINUTE: int = 10
    GEMINI_MIN_REQUEST_INTERVAL_SECONDS: float = 4.0
    GEMINI_RETRY_MAX_ATTEMPTS: int = 2
    GEMINI_RETRY_BASE_DELAY: float = 1.0
    GEMINI_RETRY_MAX_DELAY: float = 20.0
    GEMINI_QUOTA_COOLDOWN_SECONDS: float = 60.0

    # Tavily Search Configuration (Optional external research)
    TAVILY_API_KEY: str = ""

    DATABASE_URL: str = ""

    model_config = SettingsConfigDict(
        env_file=(str(ENV_FILE), ".env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
