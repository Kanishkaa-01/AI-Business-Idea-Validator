import logging
from typing import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from app.core.config import settings

logger = logging.getLogger(__name__)

# Normalize PostgreSQL URL scheme 
database_url = settings.DATABASE_URL.strip()
if database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql://", 1)

# Configure SQLAlchemy engine
# pool_pre_ping checks connection liveness before executing queries
if database_url:
    engine = create_engine(
        database_url,
        pool_pre_ping=True,
        pool_size=10,
        max_overflow=20,
        echo=False
    )
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
else:
    logger.warning("DATABASE_URL is not configured. Database features will be unavailable.")
    engine = None
    SessionLocal = None

# Declarative base class for models
Base = declarative_base()

def get_db() -> Generator:
    """FastAPI dependency that provides a database session per request."""
    if SessionLocal is None:
        raise RuntimeError("Database is not configured. Please set DATABASE_URL.")
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
