"""
Application configuration management.

Loads settings from environment variables and provides
centralized configuration access across the application.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False
    )
    
    # Database
    database_url: str = "postgresql://postgres:password@localhost:5432/carbon_platform"
    database_pool_size: int = 20
    database_max_overflow: int = 10
    
    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_reload: bool = True
    api_workers: int = 4
    
    # Authentication
    secret_key: str = "dev-secret-key-change-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # Frontend
    frontend_url: str = "http://localhost:3000"

    # OAuth - Google & GitHub
    google_client_id: str = ""
    google_client_secret: str = ""
    github_client_id: str = ""
    github_client_secret: str = ""
    
    # ElectricityMap
    electricitymap_api_url: str = "https://api.electricitymaps.com/v3"
    electricitymap_api_key: str = ""
    
    # Carbon Intensity Cache
    carbon_cache_ttl_hours: int = 24
    
    # Redis
    redis_url: str = "redis://localhost:6379/0"
    
    # Logging
    log_level: str = "INFO"
    log_file: str = "logs/carbon-platform.log"
    
    # CORS (comma-separated string, will be split)
    cors_origins: str = "http://localhost:3000,http://localhost:3001"
    
    # Default zones for Allianz global operations (comma-separated string)
    default_zones: str = "IN,DE,FR,IT,GB,US,CN,JP,AU,CH,AT,BE,NL,ES"
    
    @property
    def cors_origins_list(self) -> List[str]:
        """Parse comma-separated CORS origins."""
        return [origin.strip() for origin in self.cors_origins.split(",")]
    
    @property
    def default_zones_list(self) -> List[str]:
        """Parse comma-separated zones."""
        return [zone.strip() for zone in self.default_zones.split(",")]
    
    @property
    def database_url_async(self) -> str:
        """Convert sync database URL to async version."""
        return self.database_url.replace("postgresql://", "postgresql+asyncpg://")


# Global settings instance
settings = Settings()
