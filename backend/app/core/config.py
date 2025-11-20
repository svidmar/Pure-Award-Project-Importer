from pydantic_settings import BaseSettings
from typing import List, Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Environment selection
    pure_environment: str = "production"  # "production" or "staging"

    # Production Pure API
    pure_api_url: str
    pure_api_key: str

    # Staging Pure API (with basic auth)
    pure_staging_url: Optional[str] = None
    pure_staging_api_key: Optional[str] = None
    pure_staging_basic_auth_user: Optional[str] = None
    pure_staging_basic_auth_password: Optional[str] = None

    # CORS
    cors_origins: List[str] = ["http://localhost:3000", "http://localhost:5173"]

    class Config:
        env_file = ".env"
        case_sensitive = False

    def get_active_api_url(self) -> str:
        """Get the active API URL based on environment."""
        if self.pure_environment == "staging" and self.pure_staging_url:
            return self.pure_staging_url
        return self.pure_api_url

    def get_active_api_key(self) -> str:
        """Get the active API key based on environment."""
        if self.pure_environment == "staging" and self.pure_staging_api_key:
            return self.pure_staging_api_key
        return self.pure_api_key

    def get_basic_auth(self) -> Optional[tuple]:
        """Get basic auth credentials if in staging mode."""
        if self.pure_environment == "staging":
            if self.pure_staging_basic_auth_user and self.pure_staging_basic_auth_password:
                return (self.pure_staging_basic_auth_user, self.pure_staging_basic_auth_password)
        return None


settings = Settings()
