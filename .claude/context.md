# Project Context: LLM Stock Scoring System

**Last Updated**: 2025-11-06
**For**: Claude Code AI Assistant

---

## Project Overview

This is a stock recommendation system that uses multiple Large Language Models (GPT, Gemini, Qwen) to evaluate and score stocks based on user-provided investment knowledge documents. The system integrates with a local MySQL database for daily stock data and provides both CLI and potential API interfaces.

---

## Technology Stack

### Core Technologies
- **Language**: Python 3.11+
- **Package Manager**: uv
- **CLI Framework**: Typer
- **Data Validation**: Pydantic
- **Database**: MySQL (read-only) + SQLAlchemy
- **Testing**: pytest, pytest-asyncio, pytest-mock

### LLM Integrations
- **OpenAI**: `openai` SDK (GPT-4 Turbo)
- **Google Gemini**: `google-generativeai` SDK
- **Qwen**: `dashscope` SDK

### Document Processing
- **Text/Markdown**: Built-in Python
- **PDF**: `pypdf` package
- **DOCX**: `python-docx` package

### Configuration
- **Config Files**: YAML (pydantic-settings)
- **Secrets**: Environment variables (.env)

---

## Architecture

### Design Pattern
- **Single Project Structure**: Library + CLI
- **Pluggable LLM Providers**: Abstract base class with concrete implementations
- **Service Layer**: Separation of concerns (data access, scoring, CLI)
- **Type Safety**: Pydantic models throughout

### Key Components

1. **LLM Providers** (`src/llm_providers/`)
   - Abstract base class: `LLMProvider`
   - Implementations: `OpenAIProvider`, `GeminiProvider`, `QwenProvider`
   - Retry logic with exponential backoff
   - Token limit management

2. **Scoring Service** (`src/scoring/`)
   - `StockScorer`: Main orchestrator
   - `PromptBuilder`: Constructs LLM prompts
   - `ResultParser`: Parses LLM responses
   - Supports single stock, batch, and model comparison

3. **Data Access** (`src/data_access/`)
   - `StockDataService`: MySQL queries for stock data
   - `KnowledgeDocService`: Document management
   - `PerfectCaseService`: Perfect case examples
   - Connection pooling for MySQL

4. **CLI** (`src/cli/`)
   - Subcommands: `score`, `batch`, `compare`, `docs`, `cases`, `config`
   - Rich terminal output
   - JSON/CSV/table output formats

---

## Data Models

### Core Entities (Pydantic)

**KnowledgeDocument**
- User's investment philosophy documents
- Supports TXT, PDF, DOCX, MD
- Max 50MB, 500K characters
- Categorization and activation flags

**PerfectCaseExample**
- Model stocks exemplifying ideal characteristics
- Used for few-shot learning in prompts
- Includes snapshot data

**StockData**
- Daily stock market data from MySQL
- OHLCV + optional technical indicators
- Read-only from external database

**ScoringRequest**
- Request to score stocks
- Links tickers, models, knowledge docs
- Status tracking: pending → processing → completed/failed

**ScoreResult**
- LLM evaluation output
- Score (0-100), reasoning, strengths, concerns
- Tracks which knowledge docs influenced score
- Includes API latency and token usage

**LLMProviderConfig**
- API keys, model names, temperature
- Timeout and token limits

**DatabaseConfig**
- MySQL connection parameters
- Connection pooling settings

---

## Key Design Decisions

### Prompt Engineering
- Structured template with sections:
  - System role (investment analyst)
  - Knowledge documents (user's principles)
  - Perfect case examples (few-shot)
  - Stock data (current metrics)
  - Scoring instructions
- Temperature: 0.7 (balance consistency and creativity)
- Token management: Truncate docs if >50% context window

### Error Handling
- Retry with exponential backoff (3 attempts)
- Graceful degradation (partial results on failures)
- Clear error messages for users
- MySQL pool handles reconnection

### Configuration Hierarchy
1. Default values (in code)
2. YAML config files
3. Environment variables (override YAML)
4. CLI arguments (override env vars)

### Testing Strategy
- Unit tests: Mock all external dependencies
- Integration tests: Real MySQL, mocked LLMs
- Contract tests: Verify provider interface compliance
- Target coverage: Core 90%+, Overall 70%+

---

## Important Constraints

### MySQL Database
- **Read-only access** to external table
- Schema provided by user (TBD)
- Expected table: `stock_daily_data`
- Connection pooling with health checks

### LLM Limitations
- Token limits: 8K-32K depending on model
- Rate limits: Model-dependent (handle gracefully)
- Costs scale with usage
- Users provide own API keys

### Performance Goals
- Single stock: <30 seconds (excluding LLM)
- Batch 50 stocks: <10 minutes (parallel)
- Knowledge doc upload: <5 seconds for 50MB

---

## File Organization

```
stock_recommendation/
├── src/                    # Source code
│   ├── llm_providers/      # LLM adapters
│   ├── data_access/        # Data services
│   ├── scoring/            # Core logic
│   ├── models/             # Pydantic models
│   ├── cli/                # CLI commands
│   └── utils/              # Shared utilities
├── tests/                  # Test suite
├── data/                   # Local storage
│   ├── knowledge_docs/     # Uploaded docs
│   ├── perfect_cases/      # Examples
│   └── config/             # YAML configs
├── specs/                  # Documentation
│   └── 1-llm-stock-scoring/
│       ├── spec.md         # Requirements
│       ├── plan.md         # Architecture
│       ├── research.md     # Technical decisions
│       ├── data-model.md   # Entities
│       ├── quickstart.md   # Getting started
│       └── contracts/      # API specs
├── pyproject.toml          # Dependencies
└── .env                    # Secrets (not in git)
```

---

## Development Guidelines

### When Adding Features
1. Update data models in `src/models/`
2. Add service layer in appropriate module
3. Add CLI command if user-facing
4. Write tests (unit + integration)
5. Update contracts documentation

### When Debugging
- Check `.env` for missing/invalid API keys
- Verify MySQL connection with `config test-db`
- Test LLM providers with `config test-llm`
- Review logs for API errors and rate limits

### Code Style
- Follow PEP 8
- Use type hints everywhere
- Pydantic for validation
- Async/await for I/O operations
- Rich for terminal output

---

## External Dependencies

### Required by User
- MySQL database with stock data (schema TBD)
- At least one LLM API key
- Investment knowledge documents

### Not Managed by System
- Stock data updates to MySQL
- MySQL schema and data quality
- LLM API costs and rate limits

---

## Current Status

**Phase**: Implementation Planning Complete

**Completed**:
- ✅ Feature specification
- ✅ Implementation plan
- ✅ Technical research
- ✅ Data model design
- ✅ API contract definitions
- ✅ Quickstart guide

**Next Steps**:
- Run `/speckit.tasks` to generate task list
- Begin implementation with `/speckit.implement`

---

## Quick Reference

### Spec Documents
- [Feature Spec](../specs/1-llm-stock-scoring/spec.md)
- [Implementation Plan](../specs/1-llm-stock-scoring/plan.md)
- [Research Decisions](../specs/1-llm-stock-scoring/research.md)
- [Data Model](../specs/1-llm-stock-scoring/data-model.md)
- [Quickstart Guide](../specs/1-llm-stock-scoring/quickstart.md)

### API Contracts
- [LLM Provider Interface](../specs/1-llm-stock-scoring/contracts/llm_provider.yaml)
- [Scoring Service](../specs/1-llm-stock-scoring/contracts/scoring_service.yaml)
- [Data Access Service](../specs/1-llm-stock-scoring/contracts/data_access.yaml)

### Key Configuration Files
- `.env` - API keys and secrets
- `data/config/llm_config.yaml` - LLM provider settings
- `data/config/db_config.yaml` - MySQL connection

---

**Note**: This context is automatically generated from planning artifacts. Keep it updated as the project evolves.
