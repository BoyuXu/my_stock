# Quick Start Guide: LLM Stock Scoring System

**Last Updated**: 2025-11-06
**For Developers**: Getting started with the stock scoring system

---

## Prerequisites

### Required Software
- Python 3.11+ (`python --version`)
- uv package manager (`uv --version`)
- MySQL 8.0+ (for stock data)
- Git

### Required API Keys
You'll need API keys for at least one LLM provider:
- **OpenAI**: https://platform.openai.com/api-keys
- **Google Gemini**: https://ai.google.dev/
- **Qwen (Alibaba Cloud)**: https://dashscope.console.aliyun.com/

### MySQL Database Access
- Hostname, port, database name
- Username and password with READ access
- Table containing daily stock data (schema TBD)

---

## Installation

### 1. Clone and Setup

```bash
# Clone repository
cd stock_recommendation

# Install dependencies with uv
uv sync

# Activate virtual environment
source .venv/bin/activate  # macOS/Linux
# or
.venv\Scripts\activate  # Windows
```

### 2. Configuration

Create configuration files from templates:

```bash
# Copy environment template
cp .env.example .env

# Copy config templates
cp data/config/llm_config.example.yaml data/config/llm_config.yaml
cp data/config/db_config.example.yaml data/config/db_config.yaml
```

### 3. Configure LLM Providers

Edit `.env` with your API keys:

```bash
# .env
OPENAI_API_KEY=sk-...
GEMINI_API_KEY=...
QWEN_API_KEY=...
```

Edit `data/config/llm_config.yaml`:

```yaml
llm_providers:
  openai:
    model: gpt-4-turbo
    temperature: 0.7
    max_tokens: 2000
    enabled: true

  gemini:
    model: gemini-1.5-pro
    temperature: 0.7
    enabled: true

  qwen:
    model: qwen-max
    temperature: 0.7
    enabled: false  # Enable when you have API key
```

### 4. Configure Database

Edit `data/config/db_config.yaml`:

```yaml
database:
  host: localhost
  port: 3306
  database: stock_data
  username: readonly_user
  password: ${DB_PASSWORD}  # Set in .env
  pool_size: 5
```

Add to `.env`:
```bash
DB_PASSWORD=your_mysql_password
```

### 5. Verify Installation

```bash
# Run configuration check
stock-scorer config validate

# Should output:
# ✓ OpenAI: Connected (gpt-4-turbo)
# ✓ Gemini: Connected (gemini-1.5-pro)
# ✗ Qwen: Disabled
# ✓ Database: Connected (3 tables found)
```

---

## First Steps

### 1. Add Knowledge Documents

Upload your investment philosophy documents:

```bash
# Add a document
stock-scorer docs add my_investment_strategy.pdf --category fundamental

# Add multiple documents
stock-scorer docs add principles/*.txt --category principles

# List uploaded documents
stock-scorer docs list

# Output:
# ID                                   | Filename              | Category    | Active | Words
# ------------------------------------+----------------------+-------------+--------+-------
# abc-123-def                          | strategy.pdf         | fundamental | Yes    | 5,420
# xyz-789-ghi                          | principles.txt       | principles  | Yes    | 2,100
```

### 2. Add Perfect Case Examples

Define example stocks that match your criteria:

```bash
# Add a perfect case
stock-scorer cases add AAPL \
  --description "Strong moat, consistent growth, high ROE" \
  --characteristics "moat,growth,profitability"

# List cases
stock-scorer cases list

# Output:
# ID          | Ticker | Description                          | Added
# -----------+--------+-------------------------------------+------------
# case-001    | AAPL   | Strong moat, consistent growth...    | 2025-11-06
```

### 3. Score Your First Stock

Score a single stock:

```bash
# Score with all available models
stock-scorer score TSLA

# Score with specific model
stock-scorer score TSLA --model gpt

# Score with custom parameters
stock-scorer score TSLA \
  --models gpt,gemini \
  --days 60 \
  --output json
```

**Example Output**:
```
Scoring TSLA with 2 models...

┌─────────┬───────┬──────────────────────────────────────────┐
│ Model   │ Score │ Key Reasoning                            │
├─────────┼───────┼──────────────────────────────────────────┤
│ GPT-4   │ 72    │ Strong growth but valuation concerns...  │
│ Gemini  │ 68    │ Innovative but execution risks remain... │
└─────────┴───────┴──────────────────────────────────────────┘

Consensus: 70/100
Agreement: Medium (variance: 2.8)
```

### 4. Compare Models

Compare how different LLMs score the same stock:

```bash
stock-scorer compare AAPL

# Shows side-by-side comparison
# Highlights agreements and disagreements
```

### 5. Batch Scoring

Score multiple stocks from a file:

```bash
# Create watchlist file
cat > watchlist.txt <<EOF
AAPL
MSFT
GOOGL
TSLA
NVDA
EOF

# Batch score
stock-scorer batch watchlist.txt --output scores.csv

# Monitor progress
# Processing 5 stocks with 3 models (15 total requests)...
# [====================] 100% Complete (45 seconds)
#
# Results saved to scores.csv
```

**Output CSV Format**:
```csv
ticker,model,score,reasoning,timestamp
AAPL,gpt,85,"Strong fundamentals...",2025-11-06T10:30:00
AAPL,gemini,82,"Solid growth trajectory...",2025-11-06T10:30:15
...
```

---

## CLI Command Reference

### Configuration Commands

```bash
# Validate configuration
stock-scorer config validate

# Show current configuration
stock-scorer config show

# Test database connection
stock-scorer config test-db

# Test LLM providers
stock-scorer config test-llm --model gpt
```

### Document Management

```bash
# Add document
stock-scorer docs add <file> [--category <name>]

# List documents
stock-scorer docs list [--all]  # Include inactive

# Deactivate document
stock-scorer docs deactivate <id>

# Activate document
stock-scorer docs activate <id>

# Delete document
stock-scorer docs delete <id>

# Show document details
stock-scorer docs show <id>
```

### Perfect Case Management

```bash
# Add perfect case
stock-scorer cases add <ticker> \
  --description "<text>" \
  --characteristics "<comma,separated>"

# List cases
stock-scorer cases list

# Show case details
stock-scorer cases show <id>

# Delete case
stock-scorer cases delete <id>
```

### Scoring Commands

```bash
# Score single stock
stock-scorer score <ticker> \
  [--models <gpt,gemini,qwen>] \
  [--days <num>] \
  [--output <table|json|csv>]

# Compare models
stock-scorer compare <ticker>

# Batch score
stock-scorer batch <file> \
  [--output <file>] \
  [--parallel <num>] \
  [--models <gpt,gemini,qwen>]

# Show scoring history
stock-scorer history [--ticker <symbol>] [--limit <num>]
```

---

## Project Structure

Understanding the codebase layout:

```
stock_recommendation/
├── src/
│   ├── llm_providers/      # LLM adapter implementations
│   ├── data_access/        # MySQL and document management
│   ├── scoring/            # Core scoring logic
│   ├── models/             # Pydantic data models
│   ├── cli/                # Command-line interface
│   └── utils/              # Shared utilities
│
├── tests/
│   ├── unit/               # Fast unit tests (mocked)
│   ├── integration/        # Integration tests
│   └── fixtures/           # Test data
│
├── data/
│   ├── knowledge_docs/     # Uploaded documents
│   ├── perfect_cases/      # Perfect case examples
│   └── config/             # Configuration files
│
├── specs/                  # Design documentation
│   └── 1-llm-stock-scoring/
│       ├── spec.md         # Feature spec
│       ├── plan.md         # Implementation plan
│       ├── research.md     # Technical decisions
│       ├── data-model.md   # Data models
│       ├── quickstart.md   # This file
│       └── contracts/      # API contracts
│
├── pyproject.toml          # Dependencies
├── .env                    # Secrets (not in git)
└── README.md               # Project overview
```

---

## Development Workflow

### Running Tests

```bash
# Run all tests
pytest

# Run unit tests only (fast)
pytest tests/unit/

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test
pytest tests/unit/test_scoring.py::test_score_parsing
```

### Adding a New LLM Provider

1. Create `src/llm_providers/new_provider.py`
2. Inherit from `LLMProvider` base class
3. Implement required methods (see `contracts/llm_provider.yaml`)
4. Add tests in `tests/unit/test_llm_providers.py`
5. Update config template

### Code Style

```bash
# Format code
ruff format .

# Lint code
ruff check .

# Type checking
mypy src/
```

---

## Troubleshooting

### "API Key Invalid"

**Problem**: LLM provider returns authentication error

**Solution**:
1. Verify `.env` has correct API key
2. Check key hasn't expired
3. Test with `stock-scorer config test-llm --model <name>`

### "Ticker Not Found"

**Problem**: Stock ticker doesn't exist in MySQL

**Solution**:
1. Verify ticker spelling (must be uppercase)
2. Check MySQL table has data: `stock-scorer config test-db --ticker AAPL`
3. Confirm database user has read permissions

### "No Knowledge Documents"

**Problem**: Trying to score without uploaded documents

**Solution**:
```bash
# Check if documents exist
stock-scorer docs list

# If empty, add documents
stock-scorer docs add my_strategy.pdf
```

### "Rate Limit Exceeded"

**Problem**: LLM API rate limit hit during batch processing

**Solution**:
```bash
# Reduce parallel requests
stock-scorer batch watchlist.txt --parallel 2

# Use only one model
stock-scorer batch watchlist.txt --models gpt
```

### MySQL Connection Timeout

**Problem**: Database pool connections timing out

**Solution**:
1. Check MySQL server is running
2. Verify firewall allows connection
3. Increase timeout in `db_config.yaml`:
   ```yaml
   connect_timeout: 30  # Increase from 10
   ```

---

## Next Steps

1. **Read the documentation**:
   - [Feature Spec](spec.md) - What the system does
   - [Implementation Plan](plan.md) - Technical architecture
   - [Research Decisions](research.md) - Why we chose certain approaches
   - [Data Model](data-model.md) - Entity definitions
   - [API Contracts](contracts/) - Interface specifications

2. **Customize for your workflow**:
   - Organize knowledge docs by category
   - Define your perfect case examples
   - Adjust LLM temperature for desired consistency

3. **Integrate with your process**:
   - Automate daily batch scoring with cron/scheduler
   - Export results to your portfolio management system
   - Build custom reports from scoring history

4. **Contribute**:
   - Add new LLM providers
   - Improve prompt templates
   - Add technical indicators from MySQL

---

## Getting Help

- **Documentation**: `specs/1-llm-stock-scoring/`
- **Issues**: Check implementation tasks for known issues
- **Configuration**: `stock-scorer config validate` for diagnostics

Happy scoring! 📈
