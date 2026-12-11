"""Portfolio's settings, on top of the shared package's base.

Nothing here is a secret, so constructing this reads no AWS and importing needs none.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from functools import lru_cache
from typing import ClassVar

from pydantic import field_validator
from webbpulse.config import BaseServiceSettings, Environment

LOCALHOST_ORIGINS: tuple[str, ...] = (
    "http://localhost:3000",
    "http://localhost:4000",
    "http://localhost:5173",
    "http://127.0.0.1:3000",
    "http://127.0.0.1:4000",
    "http://127.0.0.1:5173",
)

DEFAULT_CORS_ORIGINS: str = (
    "http://localhost:3000,http://localhost:5173,http://localhost:4000,https://portfolio.webbpulse.com"
)


class Settings(BaseServiceSettings):
    """Portfolio's settings. Constructing this reads no AWS.

    The upper case fields are the names the Lambda environment and local stacks set; the
    base class mirrors each onto its own lower case field through `legacy_field_map`, maps
    free-text `ENVIRONMENT` spellings, and lands an unrecognised one on "local". The
    localhost origins join CORS only when the environment is explicitly a local spelling.
    """

    legacy_field_map: ClassVar[Mapping[str, str]] = {
        "ENVIRONMENT": "environment",
        "LOG_LEVEL": "log_level",
        "CORS_ORIGINS": "cors_allow_origins",
    }
    unknown_environment: ClassVar[Environment | None] = "local"
    localhost_origins: ClassVar[Sequence[str]] = LOCALHOST_ORIGINS

    ENVIRONMENT: str = "development"
    DYNAMODB_TABLE_PREFIX: str = "webbpulse-development"
    DYNAMODB_ENDPOINT_URL: str | None = None

    APP_NAME: str = "Portfolio Blog API"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"
    CORS_ORIGINS: str = DEFAULT_CORS_ORIGINS

    @field_validator("LOG_LEVEL", mode="before")
    @classmethod
    def _normalise_app_log_level(cls, value: object) -> object:
        """Accept `info` as well as `INFO`, like the base class's `log_level`.

        Args:
            value: The raw `LOG_LEVEL` input.

        Returns:
            The upper cased level when it is a string, otherwise the input unchanged.
        """
        return value.strip().upper() if isinstance(value, str) else value


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """The process-wide settings, built on first use rather than at import."""
    return Settings()


def reset_settings_cache() -> None:
    """Drop the cached settings. For tests that change the environment."""
    get_settings.cache_clear()


settings = get_settings()
