from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):

    # Environment flags
    ENVIRONMENT: str = Field(default="prod")
    DEBUG: bool = Field(default=False)

    # GCS configs
    GCS_PROJECT_ID: str = Field(default="pings-to-flow-480113")
    GCS_BUCKET: str = Field(default="pings-to-flow")
    CITY: str = Field(default="LA")

    # CORS
    CORS_ALLOW_ORIGINS: str = Field(default="*")

    # Pydantic v2 config (replacement for old Config class)
    model_config = {
        "env_file": ".env",
        "extra": "ignore"
    }

    @property
    def cors_origins_list(self) -> List[str]:
        """Return list form for FastAPI CORS middleware."""
        if self.CORS_ALLOW_ORIGINS == "*":
            return ["*"]
        return [origin.strip() for origin in self.CORS_ALLOW_ORIGINS.split(",")]


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

