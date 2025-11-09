"""Abstract base class for LLM providers."""

from abc import ABC, abstractmethod


class LLMProvider(ABC):
    """
    Abstract base class for all LLM provider implementations.

    Each provider (GPT, Gemini, Qwen) must implement this interface
    to ensure consistent behavior across different LLM models.
    """

    @abstractmethod
    async def score_stock(self, prompt: str, temperature: float = 0.7) -> str:
        """
        Generate a stock score and reasoning from the LLM.

        Args:
            prompt: Complete prompt including knowledge docs, stock data, instructions
            temperature: Sampling temperature (0.0 = deterministic, 2.0 = very random)

        Returns:
            Raw LLM response text containing score and reasoning

        Raises:
            LLMAPIError: API request failed (network, auth, rate limit)
            LLMTimeoutError: Request exceeded timeout
            LLMInvalidResponseError: Response format unparseable
        """
        pass

    @abstractmethod
    def get_token_limit(self) -> int:
        """
        Return maximum context window size for this model.

        Returns:
            Max tokens (prompt + response)
        """
        pass

    @abstractmethod
    def get_provider_name(self) -> str:
        """
        Return human-readable provider name.

        Returns:
            Provider name (e.g., "OpenAI GPT-4", "Google Gemini Pro")
        """
        pass

    @abstractmethod
    def validate_config(self) -> bool:
        """
        Check if provider is properly configured.

        Returns:
            True if ready to use, False otherwise

        Raises:
            ConfigurationError: Missing API key or invalid model name
        """
        pass
