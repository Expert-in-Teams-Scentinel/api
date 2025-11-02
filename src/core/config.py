import os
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

    # JWT Security
    secret_key: str = Field(
        default="09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7",
        description="Secret key for JWT token signing (generate with: openssl rand -hex 32)",
    )
    algorithm: str = Field(default="HS256", description="JWT algorithm")
    access_token_expire_minutes: int = Field(
        default=30, description="JWT access token expiration time in minutes"
    )

    # Database
    postgres_user: str = Field(default="scentinel", description="Database user")
    postgres_password: str = Field(
        default="scentinel_dev_pass", description="Database password"
    )
    postgres_host: str = Field(default="localhost", description="Database host")
    postgres_port: int = Field(default=5432, description="Database port")
    postgres_db: str = Field(default="scentinel_db", description="Database name")

    @property
    def database_url(self) -> str:
        """Construct database URL from components or use DATABASE_URL env var."""
        database_url_env = os.getenv("DATABASE_URL")
        if database_url_env:
            return database_url_env
        return f"postgresql://{self.postgres_user}:{self.postgres_password}@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"

    def get_cors_origins_list(self) -> list[str]:
        """Parse CORS origins from comma-separated string."""
        return [origin.strip() for origin in self.cors_origins.split(",")]


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
