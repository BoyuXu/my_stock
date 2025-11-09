# Feature Specification: LLM-Based Stock Scoring System

**Feature Branch**: `1-llm-stock-scoring`
**Created**: 2025-11-06
**Status**: Draft
**Input**: User description: "创建一个用于股票推荐的repo，我希望这个repo可以尝试引入不同的llm model，例如gpt, gemini, qwen等；我会给出一些完美的案例，后期也会将股票daily数据集成在本地；我希望这个系统可以将我的很多对于股票的理解doc注入到大模型中，然后大模型再反向给出我每日提供的List做出打分。"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Single Stock Evaluation with Knowledge Documents (Priority: P1)

As a stock analyst, I want to feed my investment knowledge documents to the system and get a score for a single stock, so that I can validate the system works with my investment philosophy before scaling up.

**Why this priority**: This is the core MVP that validates the entire concept - if the LLM can't score one stock based on injected knowledge, nothing else matters. This provides immediate value and is the foundation for all other features.

**Independent Test**: Can be fully tested by providing 1-2 knowledge documents (e.g., "My investment principles.doc") and requesting a score for one stock (e.g., AAPL). Delivers concrete scoring output that can be manually validated.

**Acceptance Scenarios**:

1. **Given** I have uploaded my investment knowledge documents, **When** I request a score for a single stock ticker, **Then** the system returns a score (0-100) with reasoning based on my knowledge
2. **Given** I have not uploaded any knowledge documents, **When** I request a score, **Then** the system notifies me that knowledge documents are required first
3. **Given** I provide an invalid stock ticker, **When** I request a score, **Then** the system returns a clear error message

---

### User Story 2 - Multiple LLM Model Comparison (Priority: P2)

As a stock analyst, I want to score the same stock using different LLM models (GPT, Gemini, Qwen), so that I can compare which model aligns best with my investment philosophy.

**Why this priority**: This differentiates the system from single-model solutions and provides valuable insights into model performance differences. However, the system must work with at least one model first (P1).

**Independent Test**: Can be tested by scoring the same stock with 2+ different models and displaying side-by-side comparison. Delivers model performance insights.

**Acceptance Scenarios**:

1. **Given** I have configured multiple LLM models, **When** I request scoring for a stock, **Then** the system returns scores from all available models with individual reasoning
2. **Given** I request scoring with a specific model (e.g., GPT-4), **When** the system processes the request, **Then** only that model's score is returned
3. **Given** one model fails to respond, **When** scoring is in progress, **Then** the system continues with other models and marks the failed one clearly

---

### User Story 3 - Daily Stock List Batch Scoring (Priority: P3)

As a stock analyst, I want to upload a daily watchlist of stocks and get scores for all of them, so that I can efficiently evaluate multiple opportunities each day.

**Why this priority**: This provides efficiency gains but requires P1 and P2 to work first. It's an optimization of the core workflow.

**Independent Test**: Can be tested by uploading a CSV/list of 5-10 stock tickers and receiving a scored output file. Delivers batch processing efficiency.

**Acceptance Scenarios**:

1. **Given** I upload a list of stock tickers (CSV or text format), **When** the system processes the list, **Then** all stocks are scored and results are provided in a downloadable format
2. **Given** the list contains some invalid tickers, **When** processing occurs, **Then** valid stocks are scored and invalid ones are flagged with errors
3. **Given** I have provided example "perfect case" stocks, **When** scoring occurs, **Then** the system references these examples in its reasoning

---

### User Story 4 - Local Daily Stock Data Integration (Priority: P4)

As a stock analyst, I want the system to automatically pull daily stock data from my local database, so that the LLM has up-to-date market information when scoring.

**Why this priority**: This enhances scoring quality but is not essential for initial validation. The system can work with manual data input or external APIs first.

**Independent Test**: Can be tested by configuring local data source, requesting a stock score, and verifying that current price/volume data is included in the LLM's context.

**Acceptance Scenarios**:

1. **Given** I have configured a local stock data source, **When** I request scoring, **Then** the system automatically includes latest price, volume, and technical indicators in the LLM prompt
2. **Given** local data is unavailable for a stock, **When** scoring is requested, **Then** the system either falls back to external data or clearly indicates missing data
3. **Given** I update my local data, **When** I request scoring, **Then** the system uses the most recent data available

---

### Edge Cases

- What happens when a knowledge document contains conflicting investment principles?
- How does the system handle extremely large knowledge document collections (100+ documents)?
- What occurs when an LLM model rate limit is reached during batch processing?
- How does the system behave when stock daily data is stale or missing?
- What happens if a user provides "perfect case" examples that contradict their knowledge documents?
- How does scoring work for newly listed stocks with limited historical data?

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST support multiple LLM providers (GPT, Gemini, Qwen) through a pluggable architecture
- **FR-002**: System MUST allow users to upload and store investment knowledge documents in text format
- **FR-003**: System MUST inject knowledge documents into LLM context when scoring stocks
- **FR-004**: System MUST return a numerical score (0-100 scale) with text-based reasoning for each stock evaluation
- **FR-005**: System MUST accept stock ticker symbols as input for scoring requests
- **FR-006**: System MUST support batch scoring of multiple stocks from a file upload
- **FR-007**: System MUST store user-provided "perfect case" example stocks with their characteristics
- **FR-008**: System MUST provide an interface to query local MySQL database for stock daily data (current and historical)
- **FR-009**: System MUST allow users to select which LLM model(s) to use for scoring
- **FR-010**: System MUST provide comparison views when multiple models score the same stock
- **FR-011**: System MUST handle LLM API failures gracefully with clear error messages
- **FR-012**: System MUST validate stock tickers before processing
- **FR-013**: System MUST export scoring results in downloadable format (CSV or JSON)

### Key Entities

- **Investment Knowledge Document**: Represents user's investment philosophy, strategies, and criteria. Contains text content that defines scoring principles. Can be categorized by topic (e.g., fundamental analysis, technical analysis, sector-specific knowledge).

- **Stock Evaluation Request**: Represents a scoring request for one or more stocks. Contains ticker symbols, selected LLM models, timestamp, and links to knowledge documents used.

- **Stock Score Result**: Represents the output of an LLM evaluation. Contains ticker symbol, numerical score (0-100), text reasoning, model used, timestamp, and reference to knowledge documents that informed the score.

- **Perfect Case Example**: Represents a "model" stock that exemplifies desired characteristics. Contains ticker symbol, historical data snapshot, and explanation of why it's considered perfect.

- **Daily Stock Data**: Represents market data for a specific stock on a specific date. Contains price (open/high/low/close), volume, technical indicators, and other quantitative metrics.

- **LLM Model Configuration**: Represents settings for a specific LLM provider. Contains API credentials, model version, temperature settings, token limits, and availability status.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Users can score a single stock with their knowledge documents in under 30 seconds (excluding LLM API response time)
- **SC-002**: System successfully scores stocks using at least 3 different LLM providers (GPT, Gemini, Qwen) with consistent input/output format
- **SC-003**: Batch scoring completes for lists of up to 50 stocks within 10 minutes (parallel processing assumed)
- **SC-004**: 90% of scoring requests include relevant references to user knowledge documents in the LLM reasoning
- **SC-005**: Users can compare scores from different models side-by-side within 2 clicks
- **SC-006**: System correctly validates and rejects invalid stock tickers with 99% accuracy
- **SC-007**: Knowledge document upload and storage completes for documents up to 50MB in under 5 seconds
- **SC-008**: Users successfully integrate local daily data source and see updated data reflected in scores within 1 minute of data refresh

## Assumptions *(mandatory)*

- Users have basic understanding of stock market terminology and ticker symbols
- Users will provide knowledge documents in plain text or common document formats (txt, doc, pdf)
- LLM API keys and credentials will be provided by the user through configuration
- Stock ticker symbols follow standard US market conventions (can be extended later)
- "Perfect case" examples will be manually curated by users based on historical performance
- Local MySQL database with daily stock data exists and is accessible (schema and data provided externally)
- Data population and updates to the MySQL database are handled outside this system
- Users have internet connectivity for LLM API calls
- Scoring scale of 0-100 is intuitive where higher = better investment opportunity
- Users understand that LLM scores are advisory and not financial advice

## Out of Scope *(mandatory)*

- Automatic execution of stock trades based on scores
- Real-time streaming stock data integration
- Built-in technical analysis calculation (relies on data provided or pre-calculated)
- Multi-user collaboration or sharing of knowledge documents
- Historical backtesting of scoring accuracy
- Integration with brokerage accounts or portfolio management systems
- Mobile application interface (initial version is command-line or web-based)
- Automated knowledge document generation from user trading history
- Natural language query interface ("What are the best tech stocks?")
- Regulatory compliance reporting or audit trails

## Dependencies & Constraints *(optional)*

### External Dependencies

- LLM Provider APIs: GPT (OpenAI), Gemini (Google), Qwen (Alibaba Cloud)
- Stock ticker validation service or reference data
- Local MySQL database containing daily stock data (schema and data provided externally, not managed by this system)

### Technical Constraints

- LLM token limits may restrict the amount of knowledge documents that can be injected per request
- LLM API rate limits may throttle batch processing speed
- API costs scale with number of stocks scored and frequency of use

### Business Constraints

- Users must provide their own LLM API credentials and bear associated costs
- System is intended for individual analyst use, not enterprise-scale deployment initially
