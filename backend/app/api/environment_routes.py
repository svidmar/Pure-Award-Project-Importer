from fastapi import APIRouter
from app.core.config import settings

router = APIRouter(prefix="/environment", tags=["environment"])


@router.get("/status")
async def get_environment_status():
    """Get the current Pure environment configuration."""
    return {
        "environment": settings.pure_environment,
        "api_url": settings.get_active_api_url(),
        "has_basic_auth": settings.get_basic_auth() is not None,
        "is_staging": settings.pure_environment == "staging"
    }


@router.post("/switch/{environment}")
async def switch_environment(environment: str):
    """Switch between staging and production environments."""
    if environment not in ["staging", "production"]:
        return {"error": "Invalid environment. Use 'staging' or 'production'"}

    # Check if staging is configured
    if environment == "staging" and not settings.pure_staging_url:
        return {"error": "Staging environment is not configured"}

    settings.pure_environment = environment

    return {
        "environment": settings.pure_environment,
        "api_url": settings.get_active_api_url(),
        "has_basic_auth": settings.get_basic_auth() is not None,
        "is_staging": settings.pure_environment == "staging"
    }
