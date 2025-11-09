# Data Model: LLM-Based Stock Scoring System

**Date**: 2025-11-06
**Phase**: 1 - Design & Contracts
**Related**: [plan.md](./plan.md) | [research.md](./research.md)

## Overview

This document defines all data entities, their attributes, relationships, and validation rules for the stock scoring system. All models are implemented as Pydantic classes for type safety and validation.

---

## Core Entities

### 1. KnowledgeDocument

**Purpose**: Represents a user's investment knowledge document (principles, strategies, criteria).

**Attributes**:
```python
class KnowledgeDocument:
    id: UUID                    # Unique identifier
    filename: str               # Original filename (e.g., "investment_principles.pdf")
    filepath: Path              # Absolute path to stored file
    content: str                # Extracted text content
    file_size_bytes: int        # Original file size
    format: str                 # File extension: "txt", "pdf", "docx"
    uploaded_at: datetime       # Upload timestamp
    category: Optional[str]     # Optional category (e.g., "fundamental", "technical")
    is_active: bool = True      # Whether to include in scoring prompts
    word_count: int             # Cached word count
    checksum: str               # SHA256 hash for deduplication
```

**Validation Rules**:
- `filename`: Max 255 characters, no path separators
- `file_size_bytes`: Max 50MB (52,428,800 bytes)
- `format`: Must be in ["txt", "pdf", "docx", "md"]
- `content`: Max 500,000 characters (truncate with warning)
- `category`: Max 50 characters, alphanumeric + hyphen/underscore
- `checksum`: 64 hex characters (SHA256)

**Relationships**:
- One-to-many with `ScoreResult` (which docs influenced a score)

**State Transitions**:
1. Uploaded → Active (default)
2. Active → Inactive (user deactivates)
3. Inactive → Active (user reactivates)

---

### 2. PerfectCaseExample

**Purpose**: Represents a "model" stock that exemplifies ideal investment characteristics.

**Attributes**:
```python
class PerfectCaseExample:
    id: UUID
    ticker: str                          # Stock ticker symbol
    company_name: Optional[str]          # Company name for display
    description: str                     # Why this is a perfect example
    characteristics: List[str]           # Key traits (e.g., ["high ROE", "consistent growth"])
    snapshot_date: date                  # When this example was captured
    snapshot_data: Dict[str, Any]        # Historical data at snapshot_date
    added_at: datetime
    is_active: bool = True
```

**Validation Rules**:
- `ticker`: 1-10 uppercase alphanumeric characters
- `description`: 10-2000 characters
- `characteristics`: 1-20 items, each 5-100 characters
- `snapshot_data`: Must contain keys ["price", "volume"] at minimum

**Relationships**:
- Referenced in `ScoringRequest` to provide few-shot examples

---

### 3. StockData

**Purpose**: Represents daily stock market data from MySQL database (read-only).

**Attributes**:
```python
class StockData:
    ticker: str
    date: date
    open: Decimal           # Opening price
    high: Decimal           # High price
    low: Decimal            # Low price
    close: Decimal          # Closing price
    volume: int             # Trading volume
    # Optional technical indicators (if available in MySQL)
    ma_20: Optional[Decimal]    # 20-day moving average
    ma_50: Optional[Decimal]    # 50-day moving average
    rsi: Optional[float]        # Relative Strength Index
```

**Validation Rules**:
- `ticker`: 1-10 uppercase alphanumeric
- `open`, `high`, `low`, `close`: > 0, precision 2 decimals
- `volume`: >= 0
- `high` >= `low`
- `high` >= `open`, `close`
- `low` <= `open`, `close`

**Data Source**: External MySQL table `stock_daily_data` (schema TBD by user)

**Relationships**:
- Read-only, no foreign keys from application
- Referenced in `ScoringRequest` for context

---

### 4. ScoringRequest

**Purpose**: Represents a request to score one or more stocks.

**Attributes**:
```python
class ScoringRequest:
    id: UUID
    tickers: List[str]                      # Stocks to score (1-100)
    selected_models: List[str]              # LLM models to use
    knowledge_doc_ids: List[UUID]           # Which docs to inject
    perfect_case_ids: List[UUID]            # Which examples to include
    stock_data_days: int = 30               # Days of historical data to fetch
    created_at: datetime
    status: ScoringRequestStatus            # Enum: pending, processing, completed, failed
    batch_mode: bool                        # Single vs batch request
```

**Validation Rules**:
- `tickers`: 1-100 items, each valid ticker format
- `selected_models`: 1-3 items from ["gpt", "gemini", "qwen"]
- `knowledge_doc_ids`: 0-100 items (warn if 0)
- `perfect_case_ids`: 0-10 items
- `stock_data_days`: 1-365

**State Transitions**:
```
pending → processing → completed
         ↘ failed
```

**Relationships**:
- One-to-many with `ScoreResult`
- References multiple `KnowledgeDocument` and `PerfectCaseExample`

---

### 5. ScoreResult

**Purpose**: Output of a stock evaluation by one LLM model.

**Attributes**:
```python
class ScoreResult:
    id: UUID
    request_id: UUID                    # Parent ScoringRequest
    ticker: str
    model_used: str                     # "gpt", "gemini", or "qwen"
    score: int                          # 0-100
    reasoning: str                      # LLM's explanation
    strengths: List[str]                # Extracted key strengths
    concerns: List[str]                 # Extracted key concerns
    knowledge_refs: List[str]           # Which principles were referenced
    created_at: datetime
    llm_response_time_ms: int           # API latency
    tokens_used: Optional[int]          # If available from API
    raw_response: str                   # Full LLM output for debugging
```

**Validation Rules**:
- `score`: 0-100 inclusive
- `reasoning`: 50-5000 characters
- `strengths`, `concerns`: 0-10 items each
- `llm_response_time_ms`: >= 0

**Parsing Logic**:
```python
# Extract from LLM response format:
# SCORE: 85
# REASONING: ...
# STRENGTHS: ...
# CONCERNS: ...

def parse_llm_response(raw: str) -> ScoreResult:
    score = extract_score(raw)  # Parse "SCORE: 85"
    reasoning = extract_section(raw, "REASONING")
    strengths = extract_bullet_list(raw, "STRENGTHS")
    concerns = extract_bullet_list(raw, "CONCERNS")
    knowledge_refs = find_principle_references(raw, loaded_docs)
    ...
```

**Relationships**:
- Many-to-one with `ScoringRequest`
- References `KnowledgeDocument` ids used in prompt

---

### 6. LLMProviderConfig

**Purpose**: Configuration for each LLM provider (API keys, model settings).

**Attributes**:
```python
class LLMProviderConfig:
    provider: str               # "openai", "gemini", "qwen"
    api_key: str                # Secret API key
    model_name: str             # Specific model (e.g., "gpt-4-turbo")
    temperature: float = 0.7    # Sampling temperature
    max_tokens: int = 2000      # Max response length
    timeout_seconds: int = 30   # Request timeout
    is_enabled: bool = True     # Whether this provider is active
```

**Validation Rules**:
- `provider`: Must be in ["openai", "gemini", "qwen"]
- `api_key`: Non-empty, treat as secret
- `temperature`: 0.0-2.0
- `max_tokens`: 100-8000
- `timeout_seconds`: 10-120

**Storage**: YAML config file + environment variables (see research.md #6)

---

### 7. DatabaseConfig

**Purpose**: MySQL connection configuration.

**Attributes**:
```python
class DatabaseConfig:
    host: str
    port: int = 3306
    database: str
    username: str
    password: str               # Secret
    pool_size: int = 5
    max_overflow: int = 10
    connect_timeout: int = 10
```

**Validation Rules**:
- `host`: Valid hostname or IP
- `port`: 1-65535
- `pool_size`: 1-20
- `max_overflow`: 0-50

---

## Enumerations

### ScoringRequestStatus
```python
from enum import Enum

class ScoringRequestStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
```

### LLMProvider
```python
class LLMProvider(str, Enum):
    GPT = "gpt"
    GEMINI = "gemini"
    QWEN = "qwen"
```

### DocumentFormat
```python
class DocumentFormat(str, Enum):
    TXT = "txt"
    PDF = "pdf"
    DOCX = "docx"
    MD = "md"
```

---

## Relationships Diagram

```
KnowledgeDocument (1) ──┐
                        │
                        ├── (many) ScoringRequest (1) ── (many) ScoreResult
                        │
PerfectCaseExample (1) ─┘

StockData (read-only MySQL) ──> (referenced by) ScoringRequest

LLMProviderConfig ──> (used by) ScoreResult (via model_used)
DatabaseConfig ──> (used to fetch) StockData
```

---

## Storage Strategy

### Application-Managed Storage

**SQLite Database** (optional, for metadata):
- `knowledge_documents` table
- `perfect_case_examples` table
- `scoring_requests` table
- `score_results` table

**Filesystem**:
- `data/knowledge_docs/`: Original uploaded files
- `data/perfect_cases/`: JSON files with example details
- `data/config/`: YAML config files

### External Storage (Read-Only)

**MySQL Database**:
- `stock_daily_data` table (managed externally)

---

## Data Validation Examples

### Valid KnowledgeDocument
```python
doc = KnowledgeDocument(
    id=uuid4(),
    filename="my_strategy.pdf",
    filepath=Path("/data/knowledge_docs/abc123.pdf"),
    content="Invest in companies with strong moats...",
    file_size_bytes=1_500_000,
    format="pdf",
    uploaded_at=datetime.now(),
    category="fundamental",
    is_active=True,
    word_count=5420,
    checksum="a3b5c..."
)
```

### Invalid Examples (Should Raise ValidationError)
```python
# File too large
doc = KnowledgeDocument(
    file_size_bytes=100_000_000,  # > 50MB
    ...
)

# Invalid ticker
request = ScoringRequest(
    tickers=["invalid ticker!"],  # Contains space
    ...
)

# Score out of range
result = ScoreResult(
    score=150,  # > 100
    ...
)
```

---

## Summary

All entities use Pydantic models for:
- ✅ Type safety at runtime
- ✅ Automatic validation
- ✅ JSON serialization
- ✅ Environment variable parsing (configs)
- ✅ Clear error messages

Next: See [contracts/](./contracts/) for service interfaces using these models.
