from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes_v2 import router
from app.api.import_routes import router as import_router
from app.api.template_routes import router as template_router
from app.api.environment_routes import router as environment_router
from app.core.config import settings

app = FastAPI(
    title="Pure Award & Project Importer API",
    description="API for importing awards and projects into Pure (New API v6+)",
    version="2.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(router, prefix="/api")
app.include_router(import_router, prefix="/api")
app.include_router(template_router, prefix="/api")
app.include_router(environment_router, prefix="/api")


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Pure Award & Project Importer API",
        "version": "2.0.0",
        "api_version": "Pure API v6+",
        "environment": settings.pure_environment,
        "pure_url": settings.get_active_api_url(),
        "docs": "/docs",
        "features": [
            "Award creation",
            "Project creation",
            "Award-Project linking",
            "Duplicate detection",
            "Bulk import",
            "Staging environment support"
        ]
    }
