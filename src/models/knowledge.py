"""Knowledge document and perfect case example models."""

from datetime import date, datetime
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, field_validator

from . import DocumentFormat


class KnowledgeDocument(BaseModel):
    """Represents a user's investment knowledge document."""

    id: UUID = Field(default_factory=uuid4)
    filename: str = Field(..., min_length=1, max_length=255)
    filepath: Path
    content: str = Field(..., max_length=500_000)
    file_size_bytes: int = Field(..., le=52_428_800)  # 50MB
    format: DocumentFormat
    uploaded_at: datetime = Field(default_factory=datetime.now)
    category: str | None = Field(None, max_length=50)
    is_active: bool = True
    word_count: int = Field(..., ge=0)
    checksum: str = Field(..., min_length=64, max_length=64)

    @field_validator("filename")
    @classmethod
    def validate_filename(cls, v: str) -> str:
        """Ensure filename has no path separators."""
        if "/" in v or "\\" in v:
            raise ValueError("Filename cannot contain path separators")
        return v

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str | None) -> str | None:
        """Validate category format."""
        if v is not None:
            if not v.replace("-", "").replace("_", "").isalnum():
                raise ValueError("Category must be alphanumeric with hyphens/underscores")
        return v

    @field_validator("checksum")
    @classmethod
    def validate_checksum(cls, v: str) -> str:
        """Validate SHA256 checksum format."""
        if not all(c in "0123456789abcdef" for c in v.lower()):
            raise ValueError("Checksum must be valid SHA256 hex string")
        return v.lower()

    class Config:
        """Pydantic configuration."""

        json_encoders = {
            UUID: lambda v: str(v),
            Path: lambda v: str(v),
            datetime: lambda v: v.isoformat(),
        }


class PerfectCaseExample(BaseModel):
    """Represents a 'model' stock that exemplifies ideal characteristics."""

    id: UUID = Field(default_factory=uuid4)
    ticker: str = Field(..., min_length=1, max_length=10)
    company_name: str | None = None
    description: str = Field(..., min_length=10, max_length=2000)
    characteristics: list[str] = Field(..., min_items=1, max_items=20)
    snapshot_date: date = Field(default_factory=date.today)
    snapshot_data: dict[str, Any] = Field(default_factory=dict)
    added_at: datetime = Field(default_factory=datetime.now)
    is_active: bool = True

    @field_validator("ticker")
    @classmethod
    def validate_ticker_format(cls, v: str) -> str:
        """Validate ticker is uppercase alphanumeric."""
        if not v.isalnum() or not v.isupper():
            raise ValueError("Ticker must be uppercase alphanumeric")
        return v

    @field_validator("characteristics")
    @classmethod
    def validate_characteristics(cls, v: list[str]) -> list[str]:
        """Validate each characteristic length."""
        for char in v:
            if not (5 <= len(char) <= 100):
                raise ValueError("Each characteristic must be 5-100 characters")
        return v

    @field_validator("snapshot_data")
    @classmethod
    def validate_snapshot_data(cls, v: dict[str, Any]) -> dict[str, Any]:
        """Validate snapshot data contains minimum required keys."""
        if v and ("price" not in v or "volume" not in v):
            raise ValueError("Snapshot data must contain 'price' and 'volume' keys")
        return v

    class Config:
        """Pydantic configuration."""

        json_encoders = {
            UUID: lambda v: str(v),
            date: lambda v: v.isoformat(),
            datetime: lambda v: v.isoformat(),
        }
