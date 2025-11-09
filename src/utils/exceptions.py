"""Custom exceptions for the stock scoring system."""


class StockScorerException(Exception):
    """Base exception for all stock scorer errors."""

    pass


# LLM Provider Exceptions


class LLMAPIError(StockScorerException):
    """API request failed (network, auth, rate limit)."""

    pass


class LLMTimeoutError(StockScorerException):
    """Request exceeded timeout."""

    pass


class LLMInvalidResponseError(StockScorerException):
    """Response format unparseable."""

    pass


# Data Access Exceptions


class TickerNotFoundError(StockScorerException):
    """Ticker doesn't exist in database."""

    def __init__(self, ticker: str):
        self.ticker = ticker
        super().__init__(f"Ticker '{ticker}' not found in database")


class DatabaseConnectionError(StockScorerException):
    """Cannot connect to MySQL database."""

    pass


class NoKnowledgeDocsError(StockScorerException):
    """No knowledge documents available for scoring."""

    pass


# Parsing Exceptions


class ParseError(StockScorerException):
    """Response doesn't match expected format."""

    pass


class ValidationError(StockScorerException):
    """Score out of range or missing fields."""

    pass


# Configuration Exceptions


class ConfigurationError(StockScorerException):
    """Missing API key or invalid configuration."""

    pass


# File Processing Exceptions


class UnsupportedFormatError(StockScorerException):
    """File format not supported."""

    def __init__(self, format: str):
        self.format = format
        super().__init__(f"Unsupported file format: {format}")


class FileTooLargeError(StockScorerException):
    """File exceeds size limit."""

    def __init__(self, size_bytes: int, max_size_bytes: int):
        self.size_bytes = size_bytes
        self.max_size_bytes = max_size_bytes
        super().__init__(f"File size {size_bytes} bytes exceeds limit of {max_size_bytes} bytes")


class DuplicateDocumentError(StockScorerException):
    """Same checksum already exists."""

    def __init__(self, checksum: str):
        self.checksum = checksum
        super().__init__(f"Document with checksum {checksum} already exists")


class DocumentNotFoundError(StockScorerException):
    """Document ID doesn't exist."""

    def __init__(self, doc_id: str):
        self.doc_id = doc_id
        super().__init__(f"Document with ID {doc_id} not found")


class PerfectCaseNotFoundError(StockScorerException):
    """Perfect case ID doesn't exist."""

    def __init__(self, case_id: str):
        self.case_id = case_id
        super().__init__(f"Perfect case with ID {case_id} not found")


# Scoring Exceptions


class AllModelsFailedError(StockScorerException):
    """All LLM providers returned errors."""

    pass
