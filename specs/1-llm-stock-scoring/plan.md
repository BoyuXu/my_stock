# Implementation Plan: LLM-Based Stock Scoring System

**Branch**: `1-llm-stock-scoring` | **Date**: 2025-11-06 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/1-llm-stock-scoring/spec.md`

## Summary

Build a stock scoring system that integrates multiple LLM providers (GPT, Gemini, Qwen) to evaluate stocks based on user-provided investment knowledge documents. The system will accept stock tickers, inject user's investment philosophy into LLM prompts, query local MySQL database for stock data, and return numerical scores (0-100) with reasoning. Supports single stock evaluation, batch processing, model comparison, and integration with "perfect case" examples.

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**:
- LLM SDKs: OpenAI SDK, Google Gemini SDK, Qwen SDK
- Database: MySQL connector (pymysql or mysql-connector-python)
- Configuration: pydantic-settings for config management
- CLI framework: typer or click
- Document processing: python-docx, pypdf for knowledge doc parsing

**Storage**:
- MySQL database for daily stock data (externally managed, read-only access)
- Local filesystem for knowledge documents and perfect case examples
- SQLite for application state (uploaded docs metadata, scoring history - optional)

**Testing**: pytest with pytest-asyncio for async operations, pytest-mock for LLM mocking

**Target Platform**: Cross-platform (Linux/macOS/Windows), command-line first, potential web API later

**Project Type**: Single project (library + CLI)

**Performance Goals**:
- Single stock scoring: <30 seconds (excluding LLM API latency)
- Batch scoring: 50 stocks in <10 minutes (parallel requests)
- Knowledge document loading: <5 seconds for 50MB docs

**Constraints**:
- LLM token limits: ~8K-32K tokens per request (varies by model)
- API rate limits: model-dependent (GPT: 3500 RPM, Gemini: varies)
- Must handle network failures gracefully

**Scale/Scope**:
- Support 100+ knowledge documents per user
- Batch process up to 100 stocks per request
- Handle 10+ perfect case examples

## Constitution Check

*Note: No constitution.md has been defined yet. Skipping formal gate checks. Consider creating constitution if project principles become critical.*

**Suggested Constitution Principles** (for future):
- **Simplicity First**: Start with single model support, add multi-model later
- **Fail Fast**: Validate inputs early (tickers, API keys, docs)
- **Pluggable Architecture**: LLM providers as interchangeable adapters
- **Test Coverage**: Core scoring logic must have >80% coverage

## Project Structure

### Documentation (this feature)

```text
specs/1-llm-stock-scoring/
├── spec.md              # Feature specification (completed)
├── plan.md              # This file
├── research.md          # Phase 0 output (technical decisions)
├── data-model.md        # Phase 1 output (data structures)
├── quickstart.md        # Phase 1 output (getting started guide)
├── contracts/           # Phase 1 output (API/interface contracts)
│   ├── llm_provider.yaml    # LLM provider interface
│   ├── scoring_service.yaml # Scoring service API
│   └── data_access.yaml     # Stock data access interface
├── checklists/
│   └── requirements.md  # Quality checklist (completed)
└── tasks.md             # Phase 2 output (NOT created yet)
```

### Source Code (repository root)

```text
stock_recommendation/
├── src/
│   ├── llm_providers/          # LLM adapter implementations
│   │   ├── __init__.py
│   │   ├── base.py             # Abstract base provider
│   │   ├── openai_provider.py  # GPT implementation
│   │   ├── gemini_provider.py  # Gemini implementation
│   │   └── qwen_provider.py    # Qwen implementation
│   ├── data_access/            # Data retrieval layer
│   │   ├── __init__.py
│   │   ├── stock_data.py       # MySQL stock data queries
│   │   └── knowledge_docs.py   # Knowledge doc management
│   ├── scoring/                # Core scoring logic
│   │   ├── __init__.py
│   │   ├── scorer.py           # Main scoring orchestrator
│   │   ├── prompt_builder.py   # LLM prompt construction
│   │   └── result_parser.py    # Parse LLM responses
│   ├── models/                 # Data models (pydantic)
│   │   ├── __init__.py
│   │   ├── config.py           # Configuration models
│   │   ├── stock.py            # Stock-related models
│   │   ├── knowledge.py        # Knowledge doc models
│   │   └── score.py            # Score result models
│   ├── cli/                    # Command-line interface
│   │   ├── __init__.py
│   │   ├── main.py             # CLI entry point
│   │   ├── score_cmd.py        # Score commands
│   │   └── config_cmd.py       # Configuration commands
│   └── utils/                  # Utilities
│       ├── __init__.py
│       ├── validators.py       # Input validation
│       └── file_parser.py      # Doc file parsing
│
├── tests/
│   ├── unit/
│   │   ├── test_llm_providers.py
│   │   ├── test_scoring.py
│   │   ├── test_prompt_builder.py
│   │   └── test_validators.py
│   ├── integration/
│   │   ├── test_scoring_e2e.py
│   │   ├── test_data_access.py
│   │   └── test_llm_integration.py
│   └── fixtures/
│       ├── sample_knowledge_docs/
│       ├── mock_stock_data.json
│       └── mock_llm_responses.json
│
├── data/                       # Local data storage
│   ├── knowledge_docs/         # User uploaded docs
│   ├── perfect_cases/          # Perfect case examples
│   └── config/                 # Configuration files
│       ├── llm_config.yaml
│       └── db_config.yaml
│
├── pyproject.toml              # Project dependencies (Poetry/uv)
├── README.md                   # Project overview
└── .env.example                # Example environment variables
```

**Structure Decision**: Single project structure chosen because this is a focused tool with clear boundaries. All components (LLM providers, scoring logic, data access, CLI) are tightly coupled to the stock scoring use case. No need for microservices or separate projects at this stage. Future web API can be added as `src/api/` if needed.

## Complexity Tracking

*No constitution violations at this stage. System follows standard single-project architecture.*

## Phase 0: Research & Decisions

See [research.md](./research.md) for detailed technical decisions on:
1. LLM SDK selection and initialization patterns
2. Prompt engineering strategies for stock scoring
3. MySQL connection pooling and query optimization
4. Document parsing libraries comparison
5. Error handling patterns for API failures
6. Configuration management approach

## Phase 1: Design Artifacts

### Deliverables
- [data-model.md](./data-model.md) - Entity definitions and relationships
- [contracts/](./contracts/) - Interface specifications for all major components
- [quickstart.md](./quickstart.md) - Developer getting started guide

### Key Design Decisions

1. **LLM Provider Abstraction**: Abstract base class with `score_stock()` method that all providers implement. Allows easy addition of new models.

2. **Prompt Strategy**: Template-based prompts with sections for:
   - System role (investment analyst)
   - Knowledge documents (injected context)
   - Perfect case examples (few-shot learning)
   - Stock data (current metrics)
   - Scoring instructions (0-100 scale with reasoning)

3. **Database Access**: Read-only connection to MySQL with connection pooling. Query interface abstracts schema details.

4. **Configuration Management**: YAML config files + environment variables for secrets. Pydantic models for type-safe config.

5. **CLI Design**: Subcommands structure:
   - `stock-scorer score <ticker>` - Score single stock
   - `stock-scorer batch <file>` - Batch scoring
   - `stock-scorer compare <ticker>` - Compare across models
   - `stock-scorer config` - Manage configuration
   - `stock-scorer docs add <file>` - Upload knowledge docs

## Next Steps

1. Complete Phase 0 research.md (next task)
2. Generate Phase 1 artifacts (data-model.md, contracts, quickstart.md)
3. Run `/speckit.tasks` to generate implementation task list
4. Execute implementation with `/speckit.implement`
