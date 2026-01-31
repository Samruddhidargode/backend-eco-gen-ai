"""
FastAPI application entry point.

Responsibilities:
- Initialize FastAPI app
- Register routers
- Configure middleware (CORS, logging)
- Initialize database connections
"""
from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import logging
import time
import traceback

from backend.config import settings
from backend.database import init_db
from backend.routers import telemetry, runs, dashboard, recommendations, limits_alerts, team, api_keys, auth, organizations, projects, emissions, benchmarks

# Configure logging
handlers = [logging.StreamHandler()]
if settings.log_file:
    import os
    os.makedirs(os.path.dirname(settings.log_file), exist_ok=True)
    handlers.append(logging.FileHandler(settings.log_file))

logging.basicConfig(
    level=settings.log_level,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=handlers
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="ECO GEN AI - Carbon Platform API",
    description="Carbon-Intelligent Generative AI Operations Platform",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request timing middleware
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    """Add X-Process-Time header to responses."""
    try:
        logger.debug(f"Request: {request.method} {request.url.path}")
        start_time = time.time()
        response = await call_next(request)
        process_time = time.time() - start_time
        response.headers["X-Process-Time"] = str(process_time)
        logger.debug(f"Response: {response.status_code} ({process_time:.3f}s)")
        return response
    except Exception as e:
        logger.error(f"Middleware error: {e}", exc_info=True)
        raise


# HTTP exception handler (for 401, 404, etc.)
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Handle HTTP exceptions gracefully."""
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail}
    )


# Global exception handler - MUST NEVER CRASH
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Catch-all exception handler with absolute safety."""
    try:
        logger.error("Unhandled exception", exc_info=True)
        
        return JSONResponse(
            status_code=500,
            content={
                "error": "Internal Server Error",
                "message": str(exc) if settings.api_reload else "An error occurred",
                "path": str(request.url)
            }
        )
    except Exception as handler_error:
        # Absolute fallback - NEVER crash the server
        print("FATAL: exception handler failed:", handler_error)
        print(traceback.format_exc())
        return JSONResponse(
            status_code=500,
            content={"error": "Critical failure"}
        )


# Register routers
app.include_router(telemetry.router)
app.include_router(runs.router)
app.include_router(dashboard.router)
app.include_router(recommendations.router)
app.include_router(limits_alerts.router)
app.include_router(team.router)
app.include_router(api_keys.router)
app.include_router(auth.router)
app.include_router(organizations.router)
app.include_router(projects.router)
app.include_router(emissions.router)
app.include_router(benchmarks.router)


@app.on_event("startup")
async def startup_event():
    """Initialize services on startup."""
    logger.info("Starting ECO GEN AI Carbon Platform API")
    logger.info(f"Environment: {'Development' if settings.api_reload else 'Production'}")
    
    # Initialize database (create tables if needed)
    try:
        init_db()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        raise


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    logger.info("Shutting down ECO GEN AI Carbon Platform API")


# Health check endpoints
@app.get("/health")
async def health_check():
    """Basic health check."""
    return {
        "status": "healthy",
        "service": "eco-gen-ai-backend",
        "version": "1.0.0"
    }


@app.get("/")
async def root():
    """API root endpoint."""
    return {
        "message": "ECO GEN AI - Carbon Platform API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }


@app.get("/v1/zones")
async def get_supported_zones():
    """Get list of supported ElectricityMap zones."""
    return {
        "zones": settings.default_zones_list,
        "note": "These are the primary zones for Allianz global operations"
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.api_reload,
        log_level=settings.log_level.lower()
    )
