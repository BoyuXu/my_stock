"""Scoring request and result models."""

from datetime import datetime
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, field_validator

from . import LLMProvider, ScoringRequestStatus


class ScoringRequest(BaseModel):
    """Represents a request to score one or more stocks."""

    id: UUID = Field(default_factory=uuid4)
    tickers: list[str] = Field(..., min_items=1, max_items=100)
    selected_models: list[str] = Field(..., min_items=1, max_items=3)
    knowledge_doc_ids: list[UUID] = Field(default_factory=list, max_items=100)
    perfect_case_ids: list[UUID] = Field(default_factory=list, max_items=10)
    stock_data_days: int = Field(default=30, ge=1, le=365)
    created_at: datetime = Field(default_factory=datetime.now)
    status: ScoringRequestStatus = ScoringRequestStatus.PENDING
    batch_mode: bool = False

    @field_validator("tickers")
    @classmethod
    def validate_tickers(cls, v: list[str]) -> list[str]:
        """Validate each ticker format."""
        for ticker in v:
            if not (1 <= len(ticker) <= 10):
                raise ValueError(f"Ticker '{ticker}' must be 1-10 characters")
            if not ticker.isalnum() or not ticker.isupper():
                raise ValueError(f"Ticker '{ticker}' must be uppercase alphanumeric")
        return v

    @field_validator("selected_models")
    @classmethod
    def validate_models(cls, v: list[str]) -> list[str]:
        """Validate model names."""
        valid_models = {e.value for e in LLMProvider}
        for model in v:
            if model not in valid_models:
                raise ValueError(f"Model '{model}' not in valid models: {valid_models}")
        return v

    class Config:
        """Pydantic configuration."""

        json_encoders = {
            UUID: lambda v: str(v),
            datetime: lambda v: v.isoformat(),
        }


class ScoreResult(BaseModel):
    """Output of a stock evaluation by one LLM model."""

    id: UUID = Field(default_factory=uuid4)
    request_id: UUID
    ticker: str = Field(..., min_length=1, max_length=10)
    model_used: str
    score: int = Field(..., ge=0, le=100)
    reasoning: str = Field(..., min_length=50, max_length=5000)
    strengths: list[str] = Field(default_factory=list, max_items=10)
    concerns: list[str] = Field(default_factory=list, max_items=10)
    knowledge_refs: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.now)
    llm_response_time_ms: int = Field(..., ge=0)
    tokens_used: int | None = Field(None, ge=0)
    raw_response: str

    @field_validator("ticker")
    @classmethod
    def validate_ticker_format(cls, v: str) -> str:
        """Validate ticker is uppercase alphanumeric."""
        if not v.isalnum() or not v.isupper():
            raise ValueError("Ticker must be uppercase alphanumeric")
        return v

    @field_validator("model_used")
    @classmethod
    def validate_model_used(cls, v: str) -> str:
        """Validate model name."""
        valid_models = {e.value for e in LLMProvider}
        if v not in valid_models:
            raise ValueError(f"Model '{v}' not in valid models: {valid_models}")
        return v

    class Config:
        """Pydantic configuration."""

        json_encoders = {
            UUID: lambda v: str(v),
            datetime: lambda v: v.isoformat(),
        }


class ModelComparisonResult(BaseModel):
    """Comparison of scores from different models for the same stock."""

    ticker: str
    results: list[ScoreResult]
    score_variance: float = Field(..., ge=0)
    consensus_score: float = Field(..., ge=0, le=100)
    agreement_level: str  # "high", "medium", "low"

    @field_validator("agreement_level")
    @classmethod
    def validate_agreement_level(cls, v: str) -> str:
        """Validate agreement level."""
        if v not in ["high", "medium", "low"]:
            raise ValueError("Agreement level must be 'high', 'medium', or 'low'")
        return v

    class Config:
        """Pydantic configuration."""

        json_encoders = {
            UUID: lambda v: str(v),
            datetime: lambda v: v.isoformat(),
        }
