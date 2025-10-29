"""Application settings using Pydantic Settings."""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration from environment variables.

    All settings can be overridden using environment variables.
    Load from .env file automatically if present.

    Attributes:
        openai_api_key: OpenAI API key for authentication.
        openai_model: The OpenAI model to use for evaluation.
        max_retries: Maximum number of retry attempts for failed API calls.
        request_timeout: Request timeout in seconds.
        max_concurrent_requests: Maximum number of concurrent API requests.
    """

    openai_api_key: str = Field(
        ...,
        description="OpenAI API key",
        min_length=20,
    )
    openai_model: str = Field(
        default="gpt-4o",
        description="OpenAI model to use for evaluation",
    )
    max_retries: int = Field(
        default=3,
        description="Maximum retry attempts for API calls",
        ge=1,
        le=10,
    )
    request_timeout: int = Field(
        default=30,
        description="Request timeout in seconds",
        ge=5,
        le=300,
    )
    max_concurrent_requests: int = Field(
        default=5,
        description="Maximum concurrent API requests",
        ge=1,
        le=20,
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )
