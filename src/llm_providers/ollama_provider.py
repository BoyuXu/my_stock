"""Ollama local LLM provider implementation."""

import time

from openai import APIError, APITimeoutError, AsyncOpenAI

from src.llm_providers.base import LLMProvider
from src.models.config import LLMProviderConfig
from src.utils.exceptions import (
    ConfigurationError,
    LLMAPIError,
    LLMInvalidResponseError,
    LLMTimeoutError,
)
from src.utils.logging import LoggerMixin


class OllamaProvider(LLMProvider, LoggerMixin):
    """Ollama local LLM provider implementation.

    Uses OpenAI-compatible API provided by Ollama.
    Default endpoint: http://localhost:11434/v1
    """

    def __init__(self, config: LLMProviderConfig, base_url: str = "http://localhost:11434/v1"):
        """
        Initialize Ollama provider.

        Args:
            config: LLM provider configuration
            base_url: Ollama API endpoint (default: local)
        """
        self.config = config
        self.base_url = base_url
        self.client: AsyncOpenAI | None = None

        # Ollama doesn't need a real API key, but we keep the interface consistent
        self.client = AsyncOpenAI(
            base_url=base_url,
            api_key="ollama",  # Dummy key for Ollama
            timeout=self.config.timeout_seconds,
        )

        self.logger.info(f"Initialized Ollama provider: {self.config.model_name} at {base_url}")

    async def score_stock(self, prompt: str, temperature: float = 0.7) -> str:
        """
        Generate a stock score and reasoning from local Ollama model.

        Args:
            prompt: Complete prompt including knowledge docs, stock data, instructions
            temperature: Sampling temperature

        Returns:
            Raw LLM response text

        Raises:
            LLMAPIError: API request failed
            LLMTimeoutError: Request exceeded timeout
            LLMInvalidResponseError: Response format unparseable
        """
        if not self.client:
            raise ConfigurationError("Ollama client not initialized")

        try:
            start_time = time.time()

            response = await self.client.chat.completions.create(
                model=self.config.model_name,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert investment analyst.",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=temperature,
                max_tokens=self.config.max_tokens,
            )

            elapsed_ms = int((time.time() - start_time) * 1000)

            if not response.choices or not response.choices[0].message.content:
                raise LLMInvalidResponseError("Empty response from Ollama")

            content = response.choices[0].message.content
            self.logger.debug(
                f"Ollama response received in {elapsed_ms}ms (model: {self.config.model_name})"
            )

            return content

        except APITimeoutError as e:
            self.logger.error(f"Ollama timeout: {e}")
            raise LLMTimeoutError(f"Ollama request timed out: {e}")
        except APIError as e:
            self.logger.error(f"Ollama API error: {e}")
            raise LLMAPIError(f"Ollama API error: {e}")
        except Exception as e:
            self.logger.error(f"Unexpected Ollama error: {e}")
            raise LLMAPIError(f"Unexpected error calling Ollama: {e}")

    def get_token_limit(self) -> int:
        """Return maximum context window size for Ollama models."""
        # Common Ollama model token limits
        token_limits = {
            "llama3": 8192,
            "llama3:8b": 8192,
            "llama3:70b": 8192,
            "llama3.1": 128000,
            "llama3.1:8b": 128000,
            "llama3.1:70b": 128000,
            "qwen2.5": 32768,
            "qwen2.5:7b": 32768,
            "mistral": 8192,
            "mixtral": 32768,
        }

        # Try exact match first, then check prefix
        if self.config.model_name in token_limits:
            return token_limits[self.config.model_name]

        # Check if model name starts with known model
        for model_prefix, limit in token_limits.items():
            if self.config.model_name.startswith(model_prefix):
                return limit

        # Default for unknown models
        return 8192

    def get_provider_name(self) -> str:
        """Return human-readable provider name."""
        return f"Ollama {self.config.model_name}"

    def validate_config(self) -> bool:
        """
        Check if provider is properly configured.

        Returns:
            True if ready to use

        Raises:
            ConfigurationError: Missing configuration
        """
        if not self.config.model_name:
            raise ConfigurationError("Ollama model name is missing")

        if not self.client:
            raise ConfigurationError("Ollama client not initialized")

        return True
