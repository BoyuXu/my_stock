"""Stock data models."""

from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator


class StockData(BaseModel):
    """Daily stock market data from MySQL database."""

    ticker: str = Field(..., min_length=1, max_length=10)
    date: date
    open: Decimal = Field(..., gt=0, decimal_places=2)
    high: Decimal = Field(..., gt=0, decimal_places=2)
    low: Decimal = Field(..., gt=0, decimal_places=2)
    close: Decimal = Field(..., gt=0, decimal_places=2)
    volume: int = Field(..., ge=0)

    # Optional technical indicators
    ma_20: Decimal | None = Field(None, decimal_places=2)
    ma_50: Decimal | None = Field(None, decimal_places=2)
    rsi: float | None = Field(None, ge=0, le=100)

    @field_validator("ticker")
    @classmethod
    def validate_ticker_format(cls, v: str) -> str:
        """Validate ticker is uppercase alphanumeric."""
        if not v.isalnum() or not v.isupper():
            raise ValueError("Ticker must be uppercase alphanumeric")
        return v

    @field_validator("high")
    @classmethod
    def validate_high_price(cls, v: Decimal, info) -> Decimal:
        """Validate high >= low, open, close."""
        values = info.data
        if "low" in values and v < values["low"]:
            raise ValueError("High must be >= low")
        if "open" in values and v < values["open"]:
            raise ValueError("High must be >= open")
        if "close" in values and v < values["close"]:
            raise ValueError("High must be >= close")
        return v

    @field_validator("low")
    @classmethod
    def validate_low_price(cls, v: Decimal, info) -> Decimal:
        """Validate low <= high, open, close."""
        values = info.data
        if "open" in values and v > values["open"]:
            raise ValueError("Low must be <= open")
        if "close" in values and v > values["close"]:
            raise ValueError("Low must be <= close")
        return v

    class Config:
        """Pydantic configuration."""

        json_encoders = {
            Decimal: lambda v: float(v),
            date: lambda v: v.isoformat(),
        }
