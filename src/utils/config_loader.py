"""Configuration loading utilities."""

import os
from pathlib import Path
from typing import Any

import yaml

from src.models.config import AppConfig, DatabaseConfig, LLMProviderConfig
from src.utils.exceptions import ConfigurationError
from src.utils.logging import get_logger

logger = get_logger(__name__)


def load_yaml_config(file_path: Path) -> dict[str, Any]:
    """
    Load configuration from YAML file.

    Args:
        file_path: Path to YAML configuration file

    Returns:
        Dictionary of configuration values

    Raises:
        FileNotFoundError: If config file doesn't exist
        ConfigurationError: If YAML parsing fails
    """
    if not file_path.exists():
        raise FileNotFoundError(f"Config file not found: {file_path}")

    try:
        with open(file_path) as f:
            config = yaml.safe_load(f)
            logger.debug(f"Loaded config from {file_path}")
            return config or {}
    except yaml.YAMLError as e:
        raise ConfigurationError(f"Failed to parse YAML config: {e}")


def load_app_config(env_file: str | None = None) -> AppConfig:
    """
    Load application configuration from environment and .env file.

    Args:
        env_file: Optional path to .env file (default: .env in current dir)

    Returns:
        Loaded AppConfig instance

    Raises:
        ConfigurationError: If required configuration is missing
    """
    try:
        if env_file and Path(env_file).exists():
            config = AppConfig(_env_file=env_file)
        else:
            config = AppConfig()

        logger.info("Loaded application configuration")
        return config
    except Exception as e:
        raise ConfigurationError(f"Failed to load app config: {e}")


def load_llm_config(
    yaml_file: Path | None = None,
) -> dict[str, LLMProviderConfig]:
    """
    Load LLM provider configurations from YAML file.

    Args:
        yaml_file: Path to LLM config YAML (default: data/config/llm_config.yaml)

    Returns:
        Dictionary mapping provider name to LLMProviderConfig

    Raises:
        ConfigurationError: If config is invalid
    """
    if yaml_file is None:
        yaml_file = Path("data/config/llm_config.yaml")

    if not yaml_file.exists():
        logger.warning(f"LLM config file not found: {yaml_file}")
        return {}

    try:
        config_dict = load_yaml_config(yaml_file)
        llm_configs = {}

        providers = config_dict.get("llm_providers", {})
        for provider_name, provider_config in providers.items():
            # Get API key from environment or config
            api_key_env = f"{provider_name.upper()}_API_KEY"
            api_key = os.getenv(api_key_env, "")

            if not api_key and not provider_config.get("enabled", True):
                logger.info(f"Skipping disabled provider: {provider_name}")
                continue

            llm_config = LLMProviderConfig(
                provider=provider_name,
                api_key=api_key,
                model_name=provider_config.get("model", ""),
                temperature=provider_config.get("temperature", 0.7),
                max_tokens=provider_config.get("max_tokens", 2000),
                timeout_seconds=provider_config.get("timeout_seconds", 30),
                is_enabled=provider_config.get("enabled", True),
            )
            llm_configs[provider_name] = llm_config

        logger.info(f"Loaded {len(llm_configs)} LLM provider configs")
        return llm_configs

    except Exception as e:
        raise ConfigurationError(f"Failed to load LLM config: {e}")


def load_database_config(yaml_file: Path | None = None) -> DatabaseConfig:
    """
    Load database configuration from YAML file and environment.

    Args:
        yaml_file: Path to database config YAML (default: data/config/db_config.yaml)

    Returns:
        DatabaseConfig instance

    Raises:
        ConfigurationError: If config is invalid
    """
    if yaml_file is None:
        yaml_file = Path("data/config/db_config.yaml")

    if not yaml_file.exists():
        logger.warning(f"Database config file not found: {yaml_file}, using env vars")
        # Fall back to environment variables
        return DatabaseConfig(
            host=os.getenv("DB_HOST", "localhost"),
            port=int(os.getenv("DB_PORT", "3306")),
            database=os.getenv("DB_DATABASE", "stock_data"),
            username=os.getenv("DB_USERNAME", "readonly_user"),
            password=os.getenv("DB_PASSWORD", ""),
        )

    try:
        config_dict = load_yaml_config(yaml_file)
        db_config = config_dict.get("database", {})

        # Environment variables override YAML
        password = os.getenv("DB_PASSWORD", db_config.get("password", ""))

        database_config = DatabaseConfig(
            host=db_config.get("host", "localhost"),
            port=db_config.get("port", 3306),
            database=db_config.get("database", "stock_data"),
            username=db_config.get("username", "readonly_user"),
            password=password,
            pool_size=db_config.get("pool_size", 5),
            max_overflow=db_config.get("max_overflow", 10),
            connect_timeout=db_config.get("connect_timeout", 10),
        )

        logger.info(f"Loaded database config: {database_config.host}:{database_config.port}")
        return database_config

    except Exception as e:
        raise ConfigurationError(f"Failed to load database config: {e}")
