from contextlib import asynccontextmanager
import logging
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.database import init_db
from app.api.v1.router import api_router
from app.services.gateway.middleware import GatewayLoggingMiddleware

logger = logging.getLogger("safecache")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Initialize Database and tables
    logger.info("Initializing SafeCache X database tables...")
    init_db()
    logger.info("SafeCache X Foundation initialized successfully.")
    yield
    # Shutdown
    logger.info("SafeCache X shutting down...")


app = FastAPI(
    title=settings.PROJECT_NAME,
    version="1.0.0",
    description="Trust-Aware, Cost-Optimized and Self-Adaptive Semantic Caching Middleware for LLM Applications",
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url=f"{settings.API_V1_STR}/docs",
    redoc_url=f"{settings.API_V1_STR}/redoc",
    lifespan=lifespan,
)

# Gateway Middleware
app.add_middleware(GatewayLoggingMiddleware)

# CORS Middleware (supports external chatbot widgets and client apps)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API Routers
app.include_router(api_router, prefix=settings.API_V1_STR)


@app.get("/")
def root():
    return {
        "message": "Welcome to SafeCache X Middleware API",
        "version": "1.0.0",
        "docs": f"{settings.API_V1_STR}/docs",
        "health": f"{settings.API_V1_STR}/health",
    }


@app.exception_handler(Exception)
def global_exception_handler(request: Request, exc: Exception):
    request_id = getattr(request.state, "request_id", "unknown")
    logger.error(f"Unhandled exception for request {request_id}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "InternalServerError",
            "message": "An unexpected error occurred while processing your request.",
            "request_id": request_id,
        },
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
