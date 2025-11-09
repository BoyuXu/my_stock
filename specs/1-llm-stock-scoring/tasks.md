# Tasks: LLM-Based Stock Scoring System

**Input**: Design documents from `/specs/1-llm-stock-scoring/`
**Prerequisites**: plan.md (completed), spec.md (completed), research.md (completed), data-model.md (completed), contracts/ (completed)

**Tests**: Based on the feature specification, tests are NOT explicitly requested. Therefore, this task list focuses on implementation tasks only.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `- [ ] [ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3, US4)
- Include exact file paths in descriptions

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [x] T001 Create project structure directories (src/llm_providers/, src/data_access/, src/scoring/, src/models/, src/cli/, src/utils/, tests/unit/, tests/integration/, tests/fixtures/, data/knowledge_docs/, data/perfect_cases/, data/config/)
- [x] T002 Initialize Python project with pyproject.toml using uv and Python 3.11+
- [x] T003 [P] Add core dependencies to pyproject.toml (openai, google-generativeai, dashscope, pymysql, sqlalchemy, pydantic, pydantic-settings, typer, rich, python-docx, pypdf, tenacity, pytest, pytest-asyncio, pytest-mock, ruff, mypy)
- [x] T004 [P] Create .env.example file with template for API keys and database credentials
- [x] T005 [P] Create configuration templates (data/config/llm_config.example.yaml, data/config/db_config.example.yaml)
- [x] T006 [P] Configure ruff for code formatting and linting
- [x] T007 [P] Setup mypy for type checking with pyproject.toml configuration
- [x] T008 [P] Create .gitignore file (exclude .env, data/knowledge_docs/*, data/perfect_cases/*, .venv/, __pycache__/, *.pyc)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [x] T009 [P] Create base Pydantic models in src/models/config.py (LLMProviderConfig, DatabaseConfig)
- [x] T010 [P] Create enumerations in src/models/__init__.py (ScoringRequestStatus, LLMProvider, DocumentFormat)
- [x] T011 [P] Create StockData model in src/models/stock.py
- [x] T012 [P] Create KnowledgeDocument model in src/models/knowledge.py
- [x] T013 [P] Create PerfectCaseExample model in src/models/knowledge.py
- [x] T014 [P] Create ScoringRequest model in src/models/score.py
- [x] T015 [P] Create ScoreResult model in src/models/score.py
- [x] T016 [P] Create ModelComparisonResult model in src/models/score.py
- [x] T017 Create abstract LLMProvider base class in src/llm_providers/base.py with interface methods (score_stock, get_token_limit, get_provider_name, validate_config)
- [x] T018 [P] Implement input validators in src/utils/validators.py (validate_ticker, validate_score_range, validate_file_size, validate_checksum)
- [x] T019 [P] Implement document file parser in src/utils/file_parser.py (parse_knowledge_document for txt, pdf, docx, md)
- [x] T020 Setup MySQL connection pool with SQLAlchemy in src/data_access/stock_data.py (create_engine with QueuePool, pool_size=5, pool_pre_ping=True)
- [x] T021 Implement configuration loading in src/models/config.py (load from YAML + environment variables using pydantic-settings)
- [x] T022 [P] Create custom exceptions in src/utils/exceptions.py (LLMAPIError, LLMTimeoutError, TickerNotFoundError, NoKnowledgeDocsError, ParseError, ValidationError)
- [x] T023 [P] Setup logging infrastructure in src/utils/logging.py (structured logging with context)

**Checkpoint**: Foundation ready - user story implementation can now begin in parallel

---

## Phase 3: User Story 1 - Single Stock Evaluation with Knowledge Documents (Priority: P1) 🎯 MVP

**Goal**: Enable users to upload investment knowledge documents and score a single stock, validating that the LLM can score based on injected knowledge.

**Independent Test**: Provide 1-2 knowledge documents (e.g., "My investment principles.doc") and request a score for one stock (e.g., AAPL). System should return a score (0-100) with reasoning.

### Implementation for User Story 1

- [x] T024 [P] [US1] Implement knowledge document storage service in src/data_access/knowledge_docs.py (add_knowledge_document, get_knowledge_document, list_knowledge_documents, update_knowledge_document, delete_knowledge_document)
- [x] T025 [P] [US1] Implement stock data retrieval in src/data_access/stock_data.py (get_stock_data, validate_ticker, get_latest_data_date)
- [x] T026 [P] [US1] Implement OpenAI provider in src/llm_providers/openai_provider.py (inherits from LLMProvider, implements all interface methods)
- [x] T027 [US1] Implement prompt builder in src/scoring/prompt_builder.py (build_scoring_prompt with knowledge docs injection, stock data, and scoring instructions)
- [x] T028 [US1] Implement LLM response parser in src/scoring/result_parser.py (parse_llm_response to extract score, reasoning, strengths, concerns, knowledge_refs)
- [x] T029 [US1] Implement core scoring orchestrator in src/scoring/scorer.py (ScoringService class with score_single_stock method)
- [x] T030 [US1] Add retry logic with exponential backoff in src/scoring/scorer.py (use tenacity for LLM API calls with 3 attempts, 2-10 second backoff)
- [x] T031 [US1] Implement CLI main entry point in src/cli/main.py (setup Typer app with Rich output)
- [x] T032 [US1] Implement document management CLI commands in src/cli/main.py (docs add, docs list, docs show, docs activate, docs deactivate, docs delete)
- [x] T033 [US1] Implement single stock scoring CLI command in src/cli/score_cmd.py (score <ticker> with --output table/json/csv, --days parameter)
- [x] T034 [US1] Implement configuration validation CLI command in src/cli/config_cmd.py (config validate, config show, config test-db, config test-llm)
- [x] T035 [US1] Add validation for missing knowledge documents in src/scoring/scorer.py (raise NoKnowledgeDocsError if none available)
- [x] T036 [US1] Add error handling for invalid stock tickers in src/scoring/scorer.py (use validate_ticker before processing)
- [x] T037 [US1] Add token management in src/scoring/prompt_builder.py (truncate knowledge docs if >50% of context window, prioritize recent docs, log warnings)

**Checkpoint**: At this point, User Story 1 should be fully functional - users can upload documents, score a single stock with GPT, and receive results

---

## Phase 4: User Story 2 - Multiple LLM Model Comparison (Priority: P2)

**Goal**: Enable users to score the same stock using different LLM models (GPT, Gemini, Qwen) and compare results side-by-side.

**Independent Test**: Score the same stock with 2+ different models and display side-by-side comparison showing model performance differences.

### Implementation for User Story 2

- [ ] T038 [P] [US2] Implement Gemini provider in src/llm_providers/gemini_provider.py (inherits from LLMProvider, implements all interface methods)
- [ ] T039 [P] [US2] Implement Qwen provider in src/llm_providers/qwen_provider.py (inherits from LLMProvider, implements all interface methods)
- [ ] T040 [US2] Update ScoringService in src/scoring/scorer.py to support multiple models (score_single_stock with models parameter, iterate through selected providers)
- [ ] T041 [US2] Implement compare_models method in src/scoring/scorer.py (score with all available models, calculate variance, consensus, agreement level)
- [ ] T042 [US2] Add graceful degradation in src/scoring/scorer.py (continue with other models if one fails, mark failed ones clearly in results)
- [ ] T043 [US2] Implement model comparison CLI command in src/cli/score_cmd.py (compare <ticker> with side-by-side output)
- [ ] T044 [US2] Update single stock scoring CLI in src/cli/score_cmd.py (add --models parameter to select specific models: gpt, gemini, qwen, or all)
- [ ] T045 [US2] Add comparison output formatting in src/cli/score_cmd.py (Rich table with model, score, key reasoning columns, consensus score, agreement level)
- [ ] T046 [US2] Update configuration validation in src/cli/config_cmd.py (test connectivity for all enabled LLM providers)

**Checkpoint**: At this point, User Stories 1 AND 2 should both work - users can score with multiple models and compare results

---

## Phase 5: User Story 3 - Daily Stock List Batch Scoring (Priority: P3)

**Goal**: Enable users to upload a daily watchlist of stocks and get scores for all of them efficiently through batch processing.

**Independent Test**: Upload a CSV/list of 5-10 stock tickers and receive a scored output file showing batch processing efficiency.

### Implementation for User Story 3

- [ ] T047 [P] [US3] Create PerfectCaseExample storage service in src/data_access/perfect_cases.py (add_perfect_case, list_perfect_cases, get_perfect_case, delete_perfect_case)
- [ ] T048 [US3] Update prompt_builder.py to include perfect case examples in src/scoring/prompt_builder.py (inject perfect cases as few-shot learning examples)
- [ ] T049 [US3] Implement batch scoring in src/scoring/scorer.py (score_batch method with parallel processing using asyncio, parallel_requests parameter with default 5)
- [ ] T050 [US3] Add batch file parser in src/utils/file_parser.py (parse_ticker_list from CSV or text format, handle various formats)
- [ ] T051 [US3] Implement perfect case management CLI commands in src/cli/main.py (cases add, cases list, cases show, cases delete)
- [ ] T052 [US3] Implement batch scoring CLI command in src/cli/score_cmd.py (batch <file> with --output, --parallel, --models parameters)
- [ ] T053 [US3] Add progress tracking for batch scoring in src/cli/score_cmd.py (Rich progress bar showing completion percentage and elapsed time)
- [ ] T054 [US3] Add batch result export in src/scoring/scorer.py (export to CSV/JSON format with ticker, model, score, reasoning, timestamp)
- [ ] T055 [US3] Handle partial batch failures in src/scoring/scorer.py (continue scoring valid tickers, flag invalid ones with errors, return partial results)
- [ ] T056 [US3] Add perfect case examples to scoring prompts in src/scoring/prompt_builder.py (reference examples in reasoning section of prompt)

**Checkpoint**: All three user stories should now be independently functional - single stock scoring, model comparison, and batch processing

---

## Phase 6: User Story 4 - Local Daily Stock Data Integration (Priority: P4)

**Goal**: Enable the system to automatically pull daily stock data from local MySQL database so the LLM has up-to-date market information when scoring.

**Independent Test**: Configure local data source, request a stock score, and verify that current price/volume data is included in the LLM's context.

### Implementation for User Story 4

- [ ] T057 [US4] Enhance get_stock_data in src/data_access/stock_data.py to fetch technical indicators (ma_20, ma_50, rsi) if available in MySQL schema
- [ ] T058 [US4] Implement stock data formatting in src/scoring/prompt_builder.py (format stock data into readable context for LLM: current price, volume, price trends, technical indicators)
- [ ] T059 [US4] Add stock data validation in src/data_access/stock_data.py (check data freshness, warn if data is stale or missing)
- [ ] T060 [US4] Implement fallback handling in src/scoring/scorer.py (gracefully handle missing stock data, provide clear warning to user)
- [ ] T061 [US4] Add data freshness indicator in CLI output for src/cli/score_cmd.py (show last data update date in scoring results)
- [ ] T062 [US4] Add database connectivity test in src/cli/config_cmd.py (config test-db with --ticker option to verify specific stock data availability)
- [ ] T063 [US4] Update scoring prompt in src/scoring/prompt_builder.py to emphasize recent data (highlight latest price movements and volume trends)
- [ ] T064 [US4] Add historical data context in src/scoring/prompt_builder.py (include 30-day price range, volume trends for better LLM context)

**Checkpoint**: All four user stories are now complete - system has full data integration capabilities

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories

- [ ] T065 [P] Create comprehensive README.md at repository root with project overview, features, installation instructions
- [ ] T066 [P] Create example knowledge document in tests/fixtures/sample_knowledge_docs/ for testing
- [ ] T067 [P] Create mock LLM responses fixture in tests/fixtures/mock_llm_responses.json for unit testing
- [ ] T068 [P] Create mock stock data fixture in tests/fixtures/mock_stock_data.json for unit testing
- [ ] T069 [P] Add unit tests for LLM providers in tests/unit/test_llm_providers.py (mock all API calls)
- [ ] T070 [P] Add unit tests for prompt builder in tests/unit/test_prompt_builder.py (verify template structure, token management)
- [ ] T071 [P] Add unit tests for result parser in tests/unit/test_result_parser.py (test parsing various LLM response formats)
- [ ] T072 [P] Add unit tests for validators in tests/unit/test_validators.py (test ticker validation, file size limits, etc.)
- [ ] T073 [P] Add integration test for end-to-end scoring in tests/integration/test_scoring_e2e.py (with mocked LLMs)
- [ ] T074 [P] Add integration test for data access in tests/integration/test_data_access.py (with test database)
- [ ] T075 Code cleanup and refactoring (remove dead code, improve naming, add docstrings)
- [ ] T076 Performance optimization (optimize database queries, improve prompt caching if applicable)
- [ ] T077 Security hardening (sanitize inputs, secure API key storage, validate file uploads)
- [ ] T078 Run through quickstart.md validation scenarios (verify all examples work as documented)
- [ ] T079 Add CLI command reference documentation to README.md (list all commands with examples)
- [ ] T080 [P] Add error message improvements (ensure all error messages are clear and actionable)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup (Phase 1) completion - BLOCKS all user stories
- **User Stories (Phase 3-6)**: All depend on Foundational phase (Phase 2) completion
  - User Story 1 (Phase 3): Can start after Foundational - MVP baseline
  - User Story 2 (Phase 4): Can start after Foundational - Independent of US1 but extends scoring capability
  - User Story 3 (Phase 5): Can start after Foundational - Builds on US1 and US2 capabilities
  - User Story 4 (Phase 6): Can start after Foundational - Independent data integration
- **Polish (Phase 7)**: Depends on desired user stories being complete

### User Story Dependencies

- **User Story 1 (P1)**: Depends only on Foundational phase - No dependencies on other stories ✅ MVP
- **User Story 2 (P2)**: Depends on Foundational phase - Extends US1 but independently testable (can score without US1)
- **User Story 3 (P3)**: Depends on Foundational phase - Leverages US1 scoring logic and US2 model support for batch operations
- **User Story 4 (P4)**: Depends on Foundational phase - Enhances data context but independently testable

### Within Each User Story

**User Story 1**:
1. Data access layer (T024, T025) - can be parallel
2. LLM provider (T026) - parallel with data layer
3. Prompt builder (T027) and parser (T028) - depend on understanding of LLM format
4. Core scorer (T029, T030) - depends on all above
5. CLI commands (T031-T034) - depend on scorer
6. Validation and error handling (T035-T037) - final touches

**User Story 2**:
1. Additional LLM providers (T038, T039) - parallel
2. Multi-model scoring logic (T040-T042) - depends on providers
3. CLI comparison commands (T043-T045) - depends on scoring logic
4. Config validation updates (T046) - parallel with CLI

**User Story 3**:
1. Perfect case storage (T047) - parallel with other prep
2. Prompt updates for examples (T048, T056) - depends on T047
3. Batch scoring logic (T049) - depends on US1 scorer
4. Batch file parser (T050) - parallel
5. CLI commands (T051-T053) - depends on batch logic
6. Export and error handling (T054, T055) - final touches

**User Story 4**:
1. Enhanced stock data fetching (T057) - can start immediately
2. Data formatting (T058, T063, T064) - depends on T057
3. Validation and fallback (T059, T060) - parallel with formatting
4. CLI updates (T061, T062) - depends on data layer

### Parallel Opportunities

**Phase 1 (Setup)**: All tasks T003-T008 marked [P] can run in parallel

**Phase 2 (Foundational)**: Tasks marked [P] can run in parallel:
- All model definitions (T009-T016) can be parallel
- Validators and parsers (T018, T019) can be parallel with models
- Custom exceptions (T022) and logging (T023) can be parallel

**Within User Stories**:
- US1: T024, T025, T026 can run in parallel (different subsystems)
- US2: T038, T039 can run in parallel (different providers)
- US3: T047, T050 can run in parallel (different components)

**Different user stories can be worked on by different team members in parallel after Phase 2**

---

## Parallel Example: User Story 1

```bash
# Launch data access and LLM provider together:
Task T024: "Implement knowledge document storage service in src/data_access/knowledge_docs.py"
Task T025: "Implement stock data retrieval in src/data_access/stock_data.py"
Task T026: "Implement OpenAI provider in src/llm_providers/openai_provider.py"

# These three tasks work on different files with no dependencies between them
```

## Parallel Example: User Story 2

```bash
# Launch both additional LLM providers together:
Task T038: "Implement Gemini provider in src/llm_providers/gemini_provider.py"
Task T039: "Implement Qwen provider in src/llm_providers/qwen_provider.py"

# Both providers implement the same interface independently
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001-T008)
2. Complete Phase 2: Foundational (T009-T023) - CRITICAL - blocks all stories
3. Complete Phase 3: User Story 1 (T024-T037)
4. **STOP and VALIDATE**: Test User Story 1 independently
   - Upload 1-2 knowledge documents
   - Score a stock (e.g., AAPL)
   - Verify score and reasoning are returned
5. Deploy/demo if ready

### Incremental Delivery

1. **Foundation (Phases 1-2)** → T001-T023 → Foundation ready
2. **MVP (Phase 3)** → T024-T037 → User Story 1 → Test independently → Deploy/Demo (MVP!)
   - ✅ Single stock scoring with GPT
   - ✅ Knowledge document management
   - ✅ Basic CLI interface
3. **Multi-Model Support (Phase 4)** → T038-T046 → User Story 2 → Test independently → Deploy/Demo
   - ✅ Gemini and Qwen providers
   - ✅ Model comparison
   - ✅ Graceful degradation
4. **Batch Processing (Phase 5)** → T047-T056 → User Story 3 → Test independently → Deploy/Demo
   - ✅ Batch file upload
   - ✅ Parallel processing
   - ✅ Perfect case examples
5. **Data Integration (Phase 6)** → T057-T064 → User Story 4 → Test independently → Deploy/Demo
   - ✅ MySQL integration
   - ✅ Technical indicators
   - ✅ Data validation
6. **Polish (Phase 7)** → T065-T080 → Production ready
   - ✅ Documentation
   - ✅ Tests
   - ✅ Security hardening

Each story adds value without breaking previous stories!

### Parallel Team Strategy

With multiple developers after Phase 2 completion:

**Scenario 1: Sequential Priority Focus (Recommended)**
- All developers work on User Story 1 together → MVP delivered quickly
- Then move to User Story 2 together → Multi-model support
- Continue in priority order

**Scenario 2: Parallel Development (If Team ≥ 3)**
- After Phase 2, developers can split:
  - Developer A: User Story 1 (T024-T037)
  - Developer B: User Story 2 (T038-T046) - but wait for US1 scorer to exist
  - Developer C: User Story 4 (T057-T064) - data layer independent
- User Story 3 should wait for US1 and US2 since it builds on both

---

## Task Summary

- **Total Tasks**: 80
- **Setup Phase**: 8 tasks
- **Foundational Phase**: 15 tasks (BLOCKING)
- **User Story 1 (P1 - MVP)**: 14 tasks
- **User Story 2 (P2)**: 9 tasks
- **User Story 3 (P3)**: 10 tasks
- **User Story 4 (P4)**: 8 tasks
- **Polish Phase**: 16 tasks

### Task Count by User Story

- **US1**: 14 tasks (MVP - Single stock scoring with knowledge docs)
- **US2**: 9 tasks (Multi-model comparison)
- **US3**: 10 tasks (Batch processing with perfect cases)
- **US4**: 8 tasks (Data integration with MySQL)

### Parallel Opportunities

- **Setup**: 6 tasks can run in parallel
- **Foundational**: 10 tasks can run in parallel
- **User Stories**: After Phase 2, stories can be developed in parallel (with some coordination)
- **Polish**: Most tasks can run in parallel

### MVP Scope (Recommended First Delivery)

**Complete these phases for a working MVP**:
- Phase 1: Setup (8 tasks)
- Phase 2: Foundational (15 tasks)
- Phase 3: User Story 1 (14 tasks)

**Total MVP: 37 tasks** → Delivers core value: score stocks using investment knowledge and GPT

---

## Notes

- [P] tasks = different files, no dependencies, can run in parallel
- [Story] label (US1, US2, US3, US4) maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Tests were NOT included as they are optional and not explicitly requested in spec
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- Focus on MVP first (User Story 1) to validate core concept before expanding
- User Story dependencies are minimal - most can proceed after Foundational phase
