"""DeepSeek LLM provider implementation."""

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


class DeepSeekProvider(LLMProvider, LoggerMixin):
    """DeepSeek LLM provider implementation using OpenAI-compatible API."""

    def __init__(self, config: LLMProviderConfig):
        """
        Initialize DeepSeek provider.

        Args:
            config: LLM provider configuration
        """
        self.config = config
        self.client: AsyncOpenAI | None = None

        if not self.config.api_key:
            raise ConfigurationError("DeepSeek API key is required")

        # DeepSeek uses OpenAI-compatible API
        self.client = AsyncOpenAI(
            api_key=self.config.api_key,
            base_url="https://api.deepseek.com",
            timeout=self.config.timeout_seconds,
        )

        self.logger.info(f"Initialized DeepSeek provider: {self.config.model_name}")

    async def score_stock(self, prompt: str, temperature: float = 0.7) -> str:
        """
        Generate a stock score and reasoning from DeepSeek.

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
            raise ConfigurationError("DeepSeek client not initialized")

        try:
            start_time = time.time()

            response = await self.client.chat.completions.create(
                model=self.config.model_name,
                messages=[
                    {
                        "role": "system",
                        "content": "你是一位专业的投资分析师，擅长技术分析和基本面分析。",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=temperature,
                max_tokens=self.config.max_tokens,
            )

            elapsed_ms = int((time.time() - start_time) * 1000)

            if not response.choices or not response.choices[0].message.content:
                raise LLMInvalidResponseError("Empty response from DeepSeek")

            content = response.choices[0].message.content
            self.logger.debug(
                f"DeepSeek response received in {elapsed_ms}ms "
                f"({response.usage.total_tokens if response.usage else 0} tokens)"
            )

            return content

        except APITimeoutError as e:
            self.logger.error(f"DeepSeek timeout: {e}")
            raise LLMTimeoutError(f"DeepSeek request timed out: {e}")
        except RateLimitError as e:
            self.logger.error(f"DeepSeek rate limit: {e}")
            raise LLMAPIError(f"DeepSeek rate limit exceeded: {e}")
        except APIError as e:
            self.logger.error(f"DeepSeek API error: {e}")
            raise LLMAPIError(f"DeepSeek API error: {e}")
        except Exception as e:
            self.logger.error(f"Unexpected DeepSeek error: {e}")
            raise LLMAPIError(f"Unexpected error calling DeepSeek: {e}")

    def get_token_limit(self) -> int:
        """Return maximum context window size for DeepSeek models."""
        # DeepSeek model token limits
        token_limits = {
            "deepseek-chat": 32768,
            "deepseek-coder": 16384,
        }

        return token_limits.get(self.config.model_name, 32768)

    def get_provider_name(self) -> str:
        """Return human-readable provider name."""
        return f"DeepSeek {self.config.model_name}"

    def validate_config(self) -> bool:
        """
        Check if provider is properly configured.

        Returns:
            True if ready to use

        Raises:
            ConfigurationError: Missing API key or invalid model
        """
        if not self.config.api_key:
            raise ConfigurationError("DeepSeek API key is missing")

        if not self.config.model_name:
            raise ConfigurationError("DeepSeek model name is missing")

        if not self.client:
            raise ConfigurationError("DeepSeek client not initialized")

        return True
