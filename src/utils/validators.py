"""Input validation utilities."""

import hashlib
import re
from pathlib import Path


def validate_ticker(ticker: str) -> bool:
    """
    Validate stock ticker format.

    Args:
        ticker: Stock ticker symbol

    Returns:
        True if valid, False otherwise

    Examples:
        >>> validate_ticker("AAPL")
        True
        >>> validate_ticker("invalid ticker")
        False
    """
    if not ticker:
        return False

    # Ticker must be 1-10 uppercase alphanumeric characters
    pattern = r"^[A-Z0-9]{1,10}$"
    return bool(re.match(pattern, ticker))


def validate_score_range(score: int | float) -> bool:
    """
    Validate score is within 0-100 range.

    Args:
        score: Score value to validate

    Returns:
        True if valid (0-100), False otherwise

    Examples:
        >>> validate_score_range(85)
        True
        >>> validate_score_range(150)
        False
    """
    try:
        score_val = float(score)
        return 0 <= score_val <= 100
    except (ValueError, TypeError):
        return False


def validate_file_size(file_path: str | Path, max_size_bytes: int = 52_428_800) -> bool:
    """
    Validate file size is within limits.

    Args:
        file_path: Path to file
        max_size_bytes: Maximum allowed size in bytes (default: 50MB)

    Returns:
        True if file size is acceptable, False otherwise

    Examples:
        >>> validate_file_size("/path/to/small_file.txt")
        True
        >>> validate_file_size("/path/to/huge_file.pdf", max_size_bytes=1000)
        False
    """
    try:
        path = Path(file_path)
        if not path.exists():
            return False

        file_size = path.stat().st_size
        return file_size <= max_size_bytes
    except (OSError, ValueError):
        return False


def validate_checksum(file_path: str | Path) -> str:
    """
    Calculate SHA256 checksum for a file.

    Args:
        file_path: Path to file

    Returns:
        Lowercase hex string of SHA256 checksum

    Raises:
        FileNotFoundError: If file doesn't exist
        OSError: If file cannot be read

    Examples:
        >>> checksum = validate_checksum("/path/to/file.txt")
        >>> len(checksum)
        64
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    sha256_hash = hashlib.sha256()

    with open(path, "rb") as f:
        # Read file in chunks to handle large files
        for chunk in iter(lambda: f.read(4096), b""):
            sha256_hash.update(chunk)

    return sha256_hash.hexdigest()


def calculate_file_checksum(file_path: str | Path) -> str:
    """
    Alias for validate_checksum for clarity.

    Args:
        file_path: Path to file

    Returns:
        Lowercase hex string of SHA256 checksum
    """
    return validate_checksum(file_path)
