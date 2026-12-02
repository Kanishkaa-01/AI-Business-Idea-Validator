import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.routes.analysis import router as analysis_router
from app.routes.history import router as history_router

logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager to safely initialize database tables on startup."""
    try:
        from app.db.init_db import init_db
        init_db()
    except Exception as e:
        logger.warning(f"Database table initialization deferred (connection error): {e}")
    yield

app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Backend API for AI-Powered Business Idea Validator (College Mini Project)",
    lifespan=lifespan
)

# Configure CORS so Vite React frontend can communicate seamlessly
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routers
app.include_router(analysis_router)
app.include_router(history_router)


@app.get("/", tags=["Root"])
async def root():
    """Root welcoming endpoint with links to documentation and health check."""
    return {
        "message": f"Welcome to {settings.APP_NAME} API",
        "docs_url": "/docs",
        "health_check": "/health",
        "version": "1.0.0"
    }

@app.get("/health", tags=["Health"])
async def health_check():
    """Basic health check endpoint to verify backend service status."""
    return {
        "status": "healthy",
        "service": settings.APP_NAME,
        "environment": settings.ENVIRONMENT,
        "version": "1.0.0"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host=settings.HOST, port=settings.PORT, reload=True)
