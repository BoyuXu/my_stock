# Stock Scorer - LLM-Based Stock Scoring System

An intelligent stock scoring system that uses Large Language Models (LLM) to evaluate stocks based on your investment principles and knowledge.

## Features

✅ **MVP (v0.1.0) - Available Now:**
- 📄 Upload investment knowledge documents (PDF, DOCX, TXT, MD)
- 🤖 Score stocks using GPT-4 with your investment criteria
- 🧠 **RAG (Retrieval-Augmented Generation)** for efficient knowledge retrieval
- 🏠 **Local LLM support** via Ollama (Llama3, Qwen, etc.)
- 📊 Get detailed scoring with reasoning, strengths, and concerns
- 💾 Local MySQL integration for daily stock data
- 🔧 CLI interface for all operations

🚧 **Coming Soon:**
- Multi-model comparison (Gemini, Qwen)
- Batch processing for multiple stocks
- Perfect case examples for few-shot learning
- Enhanced data visualization

## Quick Start

### Prerequisites

- Python 3.11+
- uv package manager (or pip)
- MySQL database with stock data
- OpenAI API key

### Installation

1. **Install dependencies:**

```bash
# Using uv (recommended)
uv sync

# Or using pip
pip install -e .
```

2. **Configure environment:**

Copy the example environment file and add your credentials:

```bash
cp .env.example .env
```

Edit `.env` and add:

```env
OPENAI_API_KEY=sk-your-openai-api-key
DB_HOST=localhost
DB_PORT=3306
DB_DATABASE=stock_data
DB_USERNAME=readonly_user
DB_PASSWORD=your-mysql-password
```

3. **Configure LLM and Database:**

```bash
cp data/config/llm_config.example.yaml data/config/llm_config.yaml
cp data/config/db_config.example.yaml data/config/db_config.yaml
```

Edit the configuration files as needed.

4. **Validate setup:**

```bash
stock-scorer config-validate
```

### First Steps

#### 1. Add Your Investment Knowledge

Upload your investment philosophy documents:

```bash
# Add a document
stock-scorer docs-add my_investment_strategy.pdf --category fundamental

# Add multiple documents
stock-scorer docs-add principles.txt --category principles
stock-scorer docs-add sector_analysis.docx --category sectors
```

#### 2. List Your Documents

```bash
stock-scorer docs-list
```

#### 3. Score a Stock

Score a single stock using your knowledge:

```bash
# Basic scoring
stock-scorer score AAPL

# With more historical data
stock-scorer score TSLA --days 60

# Output as JSON
stock-scorer score MSFT --output json

# Output as CSV
stock-scorer score GOOGL --output csv
```

## CLI Commands Reference

### Document Management

```bash
# Add a new knowledge document
stock-scorer docs-add <file_path> [--category <name>]

# List all documents
stock-scorer docs-list [--all] [--category <name>]

# Show document details
stock-scorer docs-show <doc_id>

# Activate/deactivate a document
stock-scorer docs-activate <doc_id>
stock-scorer docs-deactivate <doc_id>

# Delete a document
stock-scorer docs-delete <doc_id> [--force]
```

### Stock Scoring

```bash
# Score a single stock
stock-scorer score <ticker> [options]

Options:
  --models, -m      Models to use: gpt,ollama (default: all available)
  --days, -d        Days of historical data (default: 30)
  --output, -o      Output format: table|json|csv (default: table)
  --rag            Use RAG for knowledge retrieval (recommended for many docs)
  --embedding, -e   Embedding type: openai or huggingface (default: huggingface)

Examples:
  # Traditional approach
  stock-scorer score AAPL

  # With RAG (more efficient)
  stock-scorer score AAPL --rag

  # With local model (completely free!)
  stock-scorer score AAPL --rag --models ollama
```

### RAG Management

```bash
# Check RAG status
stock-scorer rag-status

# Rebuild vector index from documents
stock-scorer rag-rebuild [--embedding huggingface|openai]

# Search knowledge base
stock-scorer rag-search "your query" [--top-k 5]
```

### Configuration

```bash
# Validate configuration
stock-scorer config-validate

# Show current configuration
stock-scorer config-show

# Test database connection
stock-scorer config-test-db [--ticker <symbol>]

# Test LLM provider
stock-scorer config-test-llm [--model gpt]
```

## Example Workflow

### Traditional Approach (Simple)

```bash
# 1. Validate setup
stock-scorer config-validate

# 2. Test database
stock-scorer config-test-db --ticker AAPL

# 3. Add investment documents
stock-scorer docs-add ~/Documents/investment_philosophy.pdf
stock-scorer docs-add ~/Documents/valuation_criteria.txt

# 4. Verify documents
stock-scorer docs-list

# 5. Score a stock
stock-scorer score AAPL

# 6. Score with more context
stock-scorer score TSLA --days 90 --output table
```

### RAG Approach (Recommended for >5 documents)

```bash
# 1. Validate setup
stock-scorer config-validate

# 2. Add multiple investment documents
stock-scorer docs-add fundamental_analysis.pdf --category fundamental
stock-scorer docs-add technical_indicators.docx --category technical
stock-scorer docs-add sector_research.txt --category sectors
stock-scorer docs-add risk_management.md --category risk

# 3. Build RAG index (one-time setup)
stock-scorer rag-rebuild --embedding huggingface

# 4. Check RAG status
stock-scorer rag-status

# 5. Test knowledge search
stock-scorer rag-search "high growth stocks characteristics"

# 6. Score with RAG (70-80% cost savings!)
stock-scorer score AAPL --rag

# 7. Compare with traditional approach
stock-scorer score AAPL  # Without RAG
```

### Local LLM + RAG (Completely Free!)

```bash
# 1. Install Ollama
brew install ollama  # macOS
# Or visit https://ollama.ai

# 2. Download model
ollama pull llama3

# 3. Add documents and build RAG index
stock-scorer docs-add my_strategy.pdf
stock-scorer rag-rebuild --embedding huggingface

# 4. Score with local model + RAG
stock-scorer score AAPL --rag --models ollama

# Cost: $0 forever!
```

## Project Structure

```
stock_recommendation/
├── src/
│   ├── llm_providers/      # LLM adapter implementations
│   ├── data_access/        # Data layer (MySQL, docs)
│   ├── scoring/            # Core scoring logic
│   ├── models/             # Pydantic data models
│   ├── cli/                # Command-line interface
│   └── utils/              # Utilities and helpers
├── data/
│   ├── knowledge_docs/     # Your uploaded documents
│   ├── perfect_cases/      # Perfect case examples (coming soon)
│   └── config/             # Configuration files
├── specs/                  # Design documentation
├── pyproject.toml          # Project dependencies
└── README.md               # This file
```

## How It Works

1. **Knowledge Injection**: Your investment documents are parsed and injected into the LLM prompt
2. **Stock Data Retrieval**: Latest stock data is fetched from your MySQL database
3. **LLM Analysis**: The LLM analyzes the stock based on your criteria
4. **Structured Output**: Results include a score (0-100), reasoning, strengths, and concerns

## MySQL Database Schema

Expected table structure:

```sql
CREATE TABLE stock_daily_data (
    ticker VARCHAR(10),
    date DATE,
    open DECIMAL(12,4),
    high DECIMAL(12,4),
    low DECIMAL(12,4),
    close DECIMAL(12,4),
    volume BIGINT,
    ma_20 DECIMAL(12,4),     -- Optional
    ma_50 DECIMAL(12,4),     -- Optional
    rsi DECIMAL(5,2),        -- Optional
    INDEX idx_ticker_date (ticker, date)
);
```

## Troubleshooting

### "No LLM providers configured"
- Make sure `OPENAI_API_KEY` is set in `.env`
- Run `stock-scorer config-validate` to check

### "Ticker not found in database"
- Verify ticker exists: `stock-scorer config-test-db --ticker AAPL`
- Check MySQL connection in `data/config/db_config.yaml`

### "No knowledge documents available"
- Add at least one document: `stock-scorer docs-add your_doc.pdf`
- Check active documents: `stock-scorer docs-list`

### Database connection failed
- Verify MySQL is running
- Check credentials in `.env`
- Test connection: `stock-scorer config-test-db`

## Development

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test file
pytest tests/unit/test_scoring.py
```

### Code Quality

```bash
# Format code
ruff format .

# Lint code
ruff check .

# Type checking
mypy src/
```

## Roadmap

- [x] **Phase 1**: Project setup and structure
- [x] **Phase 2**: Foundational infrastructure
- [x] **Phase 3**: MVP - Single stock scoring with GPT
- [ ] **Phase 4**: Multi-model support (Gemini, Qwen)
- [ ] **Phase 5**: Batch processing
- [ ] **Phase 6**: Enhanced data integration
- [ ] **Phase 7**: Testing and polish

## Contributing

This is a personal project. For major changes, please open an issue first to discuss proposed changes.

## License

MIT

## Support

For detailed documentation, see:
- [Feature Specification](specs/1-llm-stock-scoring/spec.md)
- [Implementation Plan](specs/1-llm-stock-scoring/plan.md)
- [Quick Start Guide](specs/1-llm-stock-scoring/quickstart.md)

---

**Note**: This system provides investment analysis assistance. It does not constitute financial advice. Always do your own research and consult with financial professionals before making investment decisions.
