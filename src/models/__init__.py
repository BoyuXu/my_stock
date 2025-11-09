"""Data models for the stock scoring system."""

from enum import Enum


class ScoringRequestStatus(str, Enum):
    """Status of a scoring request."""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class LLMProvider(str, Enum):
    """Supported LLM providers."""

    GPT = "gpt"
    GEMINI = "gemini"
    QWEN = "qwen"


class DocumentFormat(str, Enum):
    """Supported document formats."""

    TXT = "txt"
    PDF = "pdf"
    DOCX = "docx"
    MD = "md"


__all__ = [
    "ScoringRequestStatus",
    "LLMProvider",
    "DocumentFormat",
]
