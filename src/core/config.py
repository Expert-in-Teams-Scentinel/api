from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file="../.env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_port: int = Field(default=8000, description="Port to run the application on")

    # CORS
    cors_origins: str = Field(
        default="*",
        description="Comma-separated list of allowed CORS origins",
    )

    # API Key
    api_key: str = Field(
        default="", description="API key required for protected endpoints"
    )
    superuser_api_key: str = Field(
        default="", description="API key for superuser access to protected endpoints"
    )

    # Database
    database_url: str = Field(
        default="postgresql://scentinel:scentinel_dev_pass@localhost:5432/scentinel_db",
        description="PostgreSQL connection string",
    )

    # Supabase
    supabase_database_url: str = Field(
        default="", description="Supabase PostgreSQL connection string"
    )

    def get_cors_origins_list(self) -> list[str]:
        """Parse CORS origins from comma-separated string."""
        return [origin.strip() for origin in self.cors_origins.split(",")]


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
