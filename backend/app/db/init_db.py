import logging
from app.db.session import engine, Base
# Import models so SQLAlchemy metadata registers all tables
from app.models.db_models import BusinessIdea, BusinessAnalysis

logger = logging.getLogger(__name__)

def init_db() -> bool:
    """Creates all database tables defined in metadata if they don't already exist."""
    if engine is None:
        logger.warning("Database engine is not initialized. Skipping table creation.")
        return False

    try:
        logger.info("Initializing database tables...")
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables initialized successfully.")
        return True
    except Exception as e:
        logger.error(f"Failed to initialize database tables: {e}")
        raise
