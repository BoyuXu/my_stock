"""OpenAI GPT provider implementation."""

import time

from openai import APIError, APITimeoutError, AsyncOpenAI, RateLimitError

from src.llm_providers.base import LLMProvider
from src.models.config import LLMProviderConfig
from src.utils.exceptions import (
    ConfigurationError,
    LLMAPIError,
    LLMInvalidResponseError,
    LLMTimeoutError,
)
from src.utils.logging import LoggerMixin


class OpenAIProvider(LLMProvider, LoggerMixin):
    """OpenAI GPT provider implementation."""

    def __init__(self, config: LLMProviderConfig):
        """
        Initialize OpenAI provider.

        Args:
            config: LLM provider configuration
        """
        self.config = config
        self.client: AsyncOpenAI | None = None

        if not self.config.api_key:
            raise ConfigurationError("OpenAI API key is required")

        self.client = AsyncOpenAI(
            api_key=self.config.api_key,
            timeout=self.config.timeout_seconds,
        )

        self.logger.info(f"Initialized OpenAI provider: {self.config.model_name}")

    async def score_stock(self, prompt: str, temperature: float = 0.7) -> str:
        """
        Generate a stock score and reasoning from GPT.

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
            raise ConfigurationError("OpenAI client not initialized")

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
                raise LLMInvalidResponseError("Empty response from OpenAI")

            content = response.choices[0].message.content
            self.logger.debug(
                f"OpenAI response received in {elapsed_ms}ms "
                f"({response.usage.total_tokens if response.usage else 0} tokens)"
            )

            return content

        except APITimeoutError as e:
            self.logger.error(f"OpenAI timeout: {e}")
            raise LLMTimeoutError(f"OpenAI request timed out: {e}")
        except RateLimitError as e:
            self.logger.error(f"OpenAI rate limit: {e}")
            raise LLMAPIError(f"OpenAI rate limit exceeded: {e}")
        except APIError as e:
            self.logger.error(f"OpenAI API error: {e}")
            raise LLMAPIError(f"OpenAI API error: {e}")
        except Exception as e:
            self.logger.error(f"Unexpected OpenAI error: {e}")
            raise LLMAPIError(f"Unexpected error calling OpenAI: {e}")

    def get_token_limit(self) -> int:
        """Return maximum context window size for GPT models."""
        # Common GPT model token limits
        token_limits = {
            "gpt-4-turbo": 128000,
            "gpt-4-turbo-preview": 128000,
            "gpt-4": 8192,
            "gpt-4-32k": 32768,
            "gpt-3.5-turbo": 16385,
            "gpt-3.5-turbo-16k": 16385,
        }

        return token_limits.get(self.config.model_name, 8192)

    def get_provider_name(self) -> str:
        """Return human-readable provider name."""
        return f"OpenAI {self.config.model_name}"

    def validate_config(self) -> bool:
        """
        Check if provider is properly configured.

        Returns:
            True if ready to use

        Raises:
            ConfigurationError: Missing API key or invalid model
        """
        if not self.config.api_key:
            raise ConfigurationError("OpenAI API key is missing")

        if not self.config.model_name:
            raise ConfigurationError("OpenAI model name is missing")

        if not self.client:
            raise ConfigurationError("OpenAI client not initialized")

        return True
