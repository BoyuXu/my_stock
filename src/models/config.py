"""Configuration models for LLM providers and database."""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class LLMProviderConfig(BaseSettings):
    """Configuration for a single LLM provider."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="allow",
    )

    provider: str
    api_key: str
    model_name: str
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(default=2000, ge=100, le=8000)
    timeout_seconds: int = Field(default=30, ge=10, le=120)
    is_enabled: bool = True


class DatabaseConfig(BaseSettings):
    """MySQL database connection configuration."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="allow",
    )

    host: str = "localhost"
    port: int = Field(default=3306, ge=1, le=65535)
    database: str
    username: str
    password: str
    pool_size: int = Field(default=5, ge=1, le=20)
    max_overflow: int = Field(default=10, ge=0, le=50)
    connect_timeout: int = Field(default=10, ge=5, le=60)


class AppConfig(BaseSettings):
    """Application-wide configuration."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
    )

    # Database settings
    db_host: str = "localhost"
    db_port: int = 3306
    db_database: str = "stock_data"
    db_username: str = "readonly_user"
    db_password: str = ""

    # LLM API Keys
    openai_api_key: str | None = None
    deepseek_api_key: str | None = None
    qwen_api_key: str | None = None

    # Application settings
    log_level: str = "INFO"
    max_workers: int = 5

    def get_database_config(self) -> DatabaseConfig:
        """Get database configuration from app config."""
        return DatabaseConfig(
            host=self.db_host,
            port=self.db_port,
            database=self.db_database,
            username=self.db_username,
            password=self.db_password,
        )
