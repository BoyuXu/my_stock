# Technical Research: LLM-Based Stock Scoring System

**Date**: 2025-11-06
**Phase**: 0 - Research & Decisions
**Related**: [plan.md](./plan.md) | [spec.md](./spec.md)

## 1. LLM SDK Selection and Integration

### Decision: Use Official SDKs with Unified Interface

**Chosen Approach**:
- **OpenAI**: `openai` package (v1.0+) - official Python SDK
- **Google Gemini**: `google-generativeai` package - official SDK
- **Qwen**: `dashscope` package - Alibaba Cloud official SDK

**Rationale**:
- Official SDKs provide best compatibility and support
- Handle authentication, rate limiting, retries automatically
- Consistent async/await patterns across all three
- Active maintenance and security updates

**Implementation Pattern**:
```python
# Abstract base class
class LLMProvider(ABC):
    @abstractmethod
    async def score_stock(self, prompt: str, temperature: float) -> str:
        """Return raw LLM response"""
        pass

    @abstractmethod
    def get_token_limit(self) -> int:
        """Return max context window"""
        pass
```

**Alternatives Considered**:
- LangChain: Too heavy, adds unnecessary abstraction layers
- LiteLLM: Interesting unified API but adds dependency risk
- Direct REST API: More control but loses retry/auth handling

**Configuration Structure**:
```yaml
llm_providers:
  openai:
    api_key: ${OPENAI_API_KEY}
    model: gpt-4-turbo
    temperature: 0.7
    max_tokens: 2000
  gemini:
    api_key: ${GEMINI_API_KEY}
    model: gemini-1.5-pro
    temperature: 0.7
  qwen:
    api_key: ${QWEN_API_KEY}
    model: qwen-max
    temperature: 0.7
```

---

## 2. Prompt Engineering for Stock Scoring

### Decision: Structured Template with Few-Shot Learning

**Chosen Approach**: Multi-section prompt template

**Template Structure**:
```
[SYSTEM ROLE]
You are an expert investment analyst evaluating stocks based on specific investment criteria.

[INVESTMENT KNOWLEDGE]
<User's knowledge documents injected here>
Key principles:
- Principle 1...
- Principle 2...

[PERFECT CASE EXAMPLES]
The following stocks represent ideal investment targets based on the criteria:
Example 1: <ticker> - <characteristics>
Example 2: <ticker> - <characteristics>

[STOCK DATA]
Ticker: <TICKER>
Current Price: <price>
Volume: <volume>
<Additional metrics from MySQL>

[SCORING TASK]
Based on the investment principles and perfect case examples above, evaluate this stock.
Provide:
1. A score from 0-100 (100 = perfect match with investment criteria)
2. Detailed reasoning referencing specific principles
3. Key strengths and concerns

Format your response as:
SCORE: <number>
REASONING: <detailed explanation>
```

**Rationale**:
- Few-shot learning (perfect cases) improves alignment with user preferences
- Structured output format easier to parse programmatically
- Explicit reference to principles ensures reasoning grounding
- Temperature 0.7 balances creativity with consistency

**Token Management**:
- Truncate knowledge docs if >50% of context window
- Prioritize most recently uploaded docs
- Log truncation warnings

**Alternatives Considered**:
- Chain-of-thought prompting: Too verbose, token-expensive
- JSON mode: Not all models support it reliably
- Multi-turn conversation: Increases API costs unnecessarily

---

## 3. MySQL Connection and Query Patterns

### Decision: Connection Pooling with Read-Only Access

**Chosen Approach**: `pymysql` with `sqlalchemy` for connection pooling

**Implementation**:
```python
from sqlalchemy import create_engine, text
from sqlalchemy.pool import QueuePool

# Connection pool configuration
engine = create_engine(
    f"mysql+pymysql://{user}:{password}@{host}:{port}/{database}",
    poolclass=QueuePool,
    pool_size=5,
    max_overflow=10,
    pool_pre_ping=True,  # Verify connection health
    connect_args={"read_timeout": 10}
)

# Read-only queries
async def get_stock_data(ticker: str, days: int = 30) -> dict:
    """Fetch recent stock data for ticker"""
    query = text("""
        SELECT date, open, high, low, close, volume
        FROM stock_daily_data
        WHERE ticker = :ticker
        ORDER BY date DESC
        LIMIT :days
    """)
    with engine.connect() as conn:
        result = conn.execute(query, {"ticker": ticker, "days": days})
        return result.mappings().all()
```

**Rationale**:
- `pool_pre_ping=True` handles stale connections (MySQL timeout)
- Connection pooling reduces overhead for batch operations
- Read-only queries prevent accidental data modification
- SQLAlchemy provides portable SQL across MySQL versions

**Schema Assumptions** (to be confirmed by user):
```sql
-- Expected table structure
CREATE TABLE stock_daily_data (
    ticker VARCHAR(10),
    date DATE,
    open DECIMAL(10,2),
    high DECIMAL(10,2),
    low DECIMAL(10,2),
    close DECIMAL(10,2),
    volume BIGINT,
    INDEX idx_ticker_date (ticker, date)
);
```

**Alternatives Considered**:
- Direct `pymysql`: No pooling, manual connection management
- `asyncio` + `aiomysql`: Adds complexity, minimal benefit for read workload
- ORM models: Overkill for simple read queries

---

## 4. Document Parsing Libraries

### Decision: Multi-Format Support with Specialized Parsers

**Chosen Libraries**:
- **TXT/MD**: Built-in Python `open()`
- **DOCX**: `python-docx` package
- **PDF**: `pypdf` package (formerly PyPDF2)
- **Fallback**: Extract text, ignore formatting

**Implementation**:
```python
def parse_knowledge_document(filepath: Path) -> str:
    """Extract text from knowledge document"""
    suffix = filepath.suffix.lower()

    if suffix in ['.txt', '.md']:
        return filepath.read_text(encoding='utf-8')

    elif suffix == '.docx':
        from docx import Document
        doc = Document(filepath)
        return '\n'.join([para.text for para in doc.paragraphs])

    elif suffix == '.pdf':
        from pypdf import PdfReader
        reader = PdfReader(filepath)
        return '\n'.join([page.extract_text() for page in reader.pages])

    else:
        raise ValueError(f"Unsupported format: {suffix}")
```

**Rationale**:
- Users likely provide varied formats
- Text extraction sufficient (no need for layout analysis)
- Lightweight dependencies

**Size Limits**:
- Max file size: 50MB
- Max extracted text: 500K characters (warn and truncate)

**Alternatives Considered**:
- `Apache Tika`: Heavy Java dependency
- `textract`: Too many system dependencies
- `pdfplumber`: Overkill for text extraction

---

## 5. Error Handling and Resilience

### Decision: Retry with Exponential Backoff + Graceful Degradation

**LLM API Failures**:
```python
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    reraise=True
)
async def call_llm_with_retry(provider: LLMProvider, prompt: str):
    """Retry LLM calls with exponential backoff"""
    return await provider.score_stock(prompt)
```

**Batch Processing Failures**:
- If one model fails, continue with others (don't fail entire batch)
- Return partial results with clear error indicators
- Log failures for debugging

**MySQL Connection Failures**:
- Pool handles reconnection automatically
- If MySQL unavailable, allow scoring without live data (warn user)
- Cache recent queries (optional optimization)

**Invalid Stock Tickers**:
- Pre-validate against MySQL (does ticker exist?)
- Return clear error: "Ticker XYZ not found in database"

**Rationale**:
- Transient failures (rate limits, network) are common
- Users prefer partial results over complete failure
- Explicit error messages improve UX

**Alternatives Considered**:
- Circuit breaker pattern: Too complex for MVP
- No retries: Poor UX for transient failures
- Fail entire batch on error: Wastes completed work

---

## 6. Configuration Management

### Decision: YAML Files + Environment Variables + Pydantic Validation

**Configuration Hierarchy**:
1. Default values (in code)
2. YAML config files (`data/config/*.yaml`)
3. Environment variables (override YAML)
4. CLI arguments (override env vars)

**Implementation**:
```python
from pydantic_settings import BaseSettings

class LLMConfig(BaseSettings):
    openai_api_key: str
    openai_model: str = "gpt-4-turbo"
    gemini_api_key: str
    qwen_api_key: str
    temperature: float = 0.7

    class Config:
        env_file = ".env"
        yaml_file = "data/config/llm_config.yaml"

class DatabaseConfig(BaseSettings):
    host: str
    port: int = 3306
    database: str
    username: str
    password: str

    class Config:
        env_file = ".env"

# Load and validate
config = LLMConfig()
```

**Security**:
- Never commit `.env` or YAML with secrets
- Provide `.env.example` template
- Validate config on startup (fail fast)

**Rationale**:
- YAML human-readable for non-secret config
- Env vars for secrets (12-factor app pattern)
- Pydantic catches typos/missing values early
- Type safety prevents runtime errors

**Alternatives Considered**:
- JSON config: Less human-friendly comments
- Pure env vars: Too many variables, hard to organize
- Config file only: Secrets in version control risk

---

## 7. CLI Framework Selection

### Decision: Typer for Modern CLI Experience

**Chosen Framework**: `typer` (built on `click`)

**Example CLI Structure**:
```python
import typer
from rich import print  # Better output formatting

app = typer.Typer()

@app.command()
def score(
    ticker: str,
    model: str = typer.Option("all", help="LLM model to use"),
    output: str = typer.Option("table", help="Output format: table|json|csv")
):
    """Score a single stock"""
    print(f"[bold]Scoring {ticker}...[/bold]")
    # ... implementation

@app.command()
def batch(
    input_file: Path,
    output_file: Path = typer.Option(None),
    parallel: int = typer.Option(5, help="Parallel requests")
):
    """Batch score multiple stocks"""
    # ... implementation

if __name__ == "__main__":
    app()
```

**Rationale**:
- Type hints auto-generate help text
- Subcommands organize functionality cleanly
- Rich integration for beautiful terminal output
- Built-in validation (path exists, int ranges, etc.)

**Alternatives Considered**:
- `click`: More verbose, no type hints
- `argparse`: Built-in but primitive UX
- `fire`: Too magical, poor discoverability

---

## 8. Testing Strategy

### Decision: Pytest with Mocking for External Services

**Test Structure**:
- **Unit tests**: Mock all external dependencies (LLMs, MySQL)
- **Integration tests**: Real MySQL (test database), mocked LLMs
- **Contract tests**: Verify LLM provider interface compliance
- **E2E tests** (optional): Real LLM calls (expensive, run sparingly)

**Mocking LLM Responses**:
```python
# tests/fixtures/mock_llm_responses.json
{
  "sample_good_score": {
    "response": "SCORE: 85\nREASONING: Strong fundamentals...",
    "ticker": "AAPL"
  }
}

# Test
@pytest.mark.asyncio
async def test_score_stock(mocker):
    mock_llm = mocker.Mock(spec=LLMProvider)
    mock_llm.score_stock.return_value = "SCORE: 85\nREASONING: ..."

    scorer = StockScorer(llm_provider=mock_llm)
    result = await scorer.score("AAPL")

    assert result.score == 85
    assert "fundamentals" in result.reasoning
```

**Coverage Goals**:
- Core scoring logic: 90%+
- LLM providers: 80%+ (interface compliance)
- Data access: 70%+ (query correctness)
- CLI: 60%+ (command validation)

**Rationale**:
- Mocking prevents test dependency on external APIs
- Fast tests encourage frequent running
- Fixtures document expected LLM response formats

**Alternatives Considered**:
- VCR (record/replay): Brittle, hard to maintain
- Test LLMs: Still have costs and rate limits
- No mocking: Slow, expensive, flaky tests

---

## Summary of Key Decisions

| Area | Decision | Why |
|------|----------|-----|
| LLM Integration | Official SDKs with abstract interface | Reliability + flexibility |
| Prompt Strategy | Structured template + few-shot | Consistency + user alignment |
| Database Access | SQLAlchemy pooling, read-only | Performance + safety |
| Doc Parsing | Format-specific parsers | Support common formats |
| Error Handling | Retry + graceful degradation | Resilience without complexity |
| Configuration | YAML + env vars + Pydantic | Security + validation |
| CLI Framework | Typer | Modern, type-safe |
| Testing | Pytest with mocking | Fast, reliable |

All technical decisions support the feature requirements while maintaining simplicity and avoiding over-engineering.
