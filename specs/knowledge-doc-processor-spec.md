# Feature Specification: Knowledge Document Processing System

**Created**: 2025-11-07
**Status**: Draft
**Input**: Process and maintain trading knowledge documents from `/knowledge_doc/` folder for RAG usage, with auto-sync and slang mapping support

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Initial Document Import and Cleaning (Priority: P1)

As a stock analyst, I want to import my existing collection of trading knowledge documents (strategies, knowledge, mindset, market trends) into the RAG system so that the LLM can use this expert knowledge when scoring stocks.

**Why this priority**: This is the foundation - without properly processed documents in the RAG system, none of the other features matter. This delivers immediate value by enabling knowledge-enhanced stock scoring.

**Independent Test**: Can be fully tested by running a document import command and verifying that the vector store contains properly chunked, cleaned content from all folders (strategy/, knowledge/, mind/, market_trend/), and that a subsequent stock scoring query uses this knowledge.

**Acceptance Scenarios**:

1. **Given** 36+ .docx files in knowledge_doc/ folder structure, **When** user runs import command, **Then** system parses all documents, removes formatting artifacts, chunks content appropriately (500-1000 tokens), and stores vectors in RAG database with metadata (category, filename, timestamp)

2. **Given** documents with various quality levels (well-structured strategies vs conversational mindset docs), **When** system processes them, **Then** system preserves semantic meaning, maintains numbered lists and key terms, removes redundant whitespace, and flags documents with potential issues (e.g., references to missing images)

3. **Given** processed documents in vector store, **When** user scores a stock with RAG enabled, **Then** LLM retrieves relevant knowledge chunks (e.g., "B1战法" for buy point analysis) and incorporates into scoring reasoning

---

### User Story 2 - Stock Trading Slang/Jargon Mapping (Priority: P2)

As a stock analyst using specialized trading terminology, I want the system to understand trading slang and stock nicknames (e.g., "少妇战法", "白线/黄线", "村委会") so that the LLM can correctly interpret colloquial language in documents and user queries.

**Why this priority**: Trading documents use heavy jargon that standard LLMs don't understand. Without slang mapping, the LLM will misinterpret critical trading concepts, leading to poor scoring quality. This is P2 because the system can function without it, but quality suffers significantly.

**Independent Test**: Can be tested independently by asking the LLM to score a stock while using slang terms like "白线上" or "少妇战法 B1买点", and verifying the LLM correctly interprets these as MA20 trend line and specific buy signal strategy.

**Acceptance Scenarios**:

1. **Given** slang mapping files (黑话映射.docx, 村委会以及其他黑话.docx), **When** system parses them, **Then** system extracts term-definition pairs, organizes by category (trading signals, position management, technical indicators, market participants), and creates a structured mapping dictionary

2. **Given** processed slang mapping, **When** system builds scoring prompts, **Then** system includes a glossary section with relevant slang definitions based on query context (e.g., if user mentions "白线", include "白线 = MA20短期趋势线" in prompt)

3. **Given** documents containing slang terms, **When** system chunks content for RAG, **Then** system enriches chunks with expanded definitions (e.g., append "[B1=最佳买点]" after first occurrence of "B1" in chunk) to improve retrieval relevance

4. **Given** stock nickname in slang mapping (e.g., "宁子" -> stock ticker), **When** user queries using nickname, **Then** system resolves to actual ticker before processing

---

### User Story 3 - Automatic Knowledge Sync on Folder Updates (Priority: P3)

As a stock analyst continuously refining my knowledge base, I want the system to automatically detect when I add/update/delete documents in the knowledge_doc/ folder and re-sync the RAG database so that I don't have to manually trigger imports.

**Why this priority**: This is a quality-of-life improvement that saves time and prevents stale knowledge, but the system can function with manual imports. It's P3 because users can work around it by running manual sync commands.

**Independent Test**: Can be tested independently by adding a new strategy document to knowledge_doc/strategy/ folder, waiting for sync interval, and verifying the new document appears in vector store and is used in subsequent scoring queries.

**Acceptance Scenarios**:

1. **Given** system is running with auto-sync enabled, **When** user adds a new .docx file to any knowledge_doc/ subfolder, **Then** system detects the change within 60 seconds, processes the new document, and updates vector store without disrupting active queries

2. **Given** existing document in RAG system, **When** user modifies the file on disk, **Then** system detects modification timestamp change, re-processes document, removes old vectors, and inserts updated vectors while preserving unmodified documents

3. **Given** document removed from knowledge_doc/ folder, **When** system runs sync check, **Then** system removes corresponding vectors from database and logs the deletion

4. **Given** auto-sync process encounters error (corrupted file, parsing failure), **When** error occurs, **Then** system logs error details, sends notification, skips problematic file, and continues processing remaining files

---

### User Story 4 - Knowledge Base Management CLI (Priority: P3)

As a system administrator, I want command-line tools to inspect, manage, and troubleshoot the knowledge base (list documents, view stats, manually trigger sync, rebuild index) so that I can maintain system health and debug issues.

**Why this priority**: These are operational tools that improve maintainability but aren't required for core functionality. Users can manually inspect the database or restart the system instead.

**Independent Test**: Can be tested independently by running CLI commands like `docs-list`, `docs-stats`, `docs-sync`, `docs-rebuild` and verifying they display correct information and perform expected actions without affecting stock scoring functionality.

**Acceptance Scenarios**:

1. **Given** populated knowledge base, **When** user runs `docs-list` command, **Then** system displays table of all documents with metadata (filename, category, chunks, tokens, last_updated, status)

2. **Given** knowledge base, **When** user runs `docs-stats` command, **Then** system shows statistics (total documents, total chunks, average chunk size, storage size, most-retrieved documents, last sync time)

3. **Given** stale knowledge base, **When** user runs `docs-sync --force` command, **Then** system performs full re-scan of knowledge_doc/ folder, processes all documents (even if unchanged), and rebuilds vector store

4. **Given** corrupted vector store, **When** user runs `docs-rebuild` command, **Then** system clears existing vectors, re-processes all documents from source files, and rebuilds index from scratch

---

### Edge Cases

- **What happens when a .docx file is corrupted or password-protected?**
  System should log detailed error (file path, error type), skip the file, continue processing others, and send notification to user. File should be marked as "failed" in status.

- **What happens when slang mapping files contain duplicate or conflicting definitions?**
  System should detect conflicts, log warning with details (term, definition1, definition2), use the most recent definition, and flag for user review.

- **How does system handle documents that reference images but don't contain them?**
  System should detect image references (e.g., "如图1所示"), log warning that content may be incomplete, and include note in chunk metadata. Optionally suggest user provides image descriptions.

- **What happens if knowledge_doc/ folder is moved or deleted while system is running?**
  System should detect folder unavailability, pause auto-sync, log critical error, and send alert. On folder restoration, automatically resume sync.

- **How does system handle very large documents (10,000+ lines)?**
  System should chunk into appropriate sizes (500-1000 tokens), preserve hierarchical structure (chapters/sections), and maintain cross-references between chunks using metadata.

- **What happens when two documents contradict each other (old strategy vs updated strategy)?**
  System should rely on document timestamps and metadata. Optionally, user can mark documents as "deprecated" or assign priority scores. During retrieval, prefer newer or higher-priority documents.

## Requirements *(mandatory)*

### Functional Requirements

#### Document Processing (P1)

- **FR-001**: System MUST support parsing of .docx, .pdf, .txt, and .md file formats with correct encoding (UTF-8, GB2312)
- **FR-002**: System MUST extract text content while preserving semantic structure (headings, numbered lists, bullet points, tables)
- **FR-003**: System MUST remove formatting artifacts (page numbers, headers/footers, redundant whitespace) during cleaning
- **FR-004**: System MUST chunk documents into 500-1000 token segments with 100-token overlap to preserve context across boundaries
- **FR-005**: System MUST store metadata for each chunk (source_file, category, chunk_index, char_count, created_at, last_modified)
- **FR-006**: System MUST organize documents by category based on folder structure (strategy, knowledge, mind, market_trend)
- **FR-007**: System MUST handle document parsing errors gracefully (log error, skip file, continue batch processing)

#### Slang/Jargon Mapping (P2)

- **FR-008**: System MUST parse slang mapping files (黑话映射.docx, 村委会以及其他黑话.docx) and extract term-definition pairs
- **FR-009**: System MUST structure slang mappings by category (交易策略, 持仓管理, 市场主体, 走势形态, etc.)
- **FR-010**: System MUST store slang mappings in queryable data structure (dictionary/database table) with fields (term, definition, category, aliases)
- **FR-011**: System MUST inject relevant slang definitions into LLM prompts based on context (e.g., if document mentions "白线", include definition in prompt)
- **FR-012**: System MUST enrich RAG chunks with inline slang expansions on first occurrence (e.g., "B1[最佳买点]")
- **FR-013**: System MUST resolve stock nicknames to actual tickers before querying (e.g., "宁子" -> resolve to ticker via mapping)
- **FR-014**: System MUST detect and warn about conflicting slang definitions (same term, different meanings)

#### Auto-Sync Mechanism (P3)

- **FR-015**: System MUST monitor knowledge_doc/ folder for changes (new files, modified files, deleted files) using file system watcher
- **FR-016**: System MUST detect changes within 60 seconds of file modification
- **FR-017**: System MUST process new/modified documents incrementally without reprocessing unchanged files
- **FR-018**: System MUST remove vectors for deleted documents from RAG database
- **FR-019**: System MUST handle concurrent file operations (user editing while sync running) safely using file locks or retry logic
- **FR-020**: System MUST log all sync operations (files processed, vectors added/updated/deleted, errors, duration)
- **FR-021**: System MUST allow disabling auto-sync via configuration flag (AUTO_SYNC_ENABLED=false)

#### CLI Management Tools (P3)

- **FR-022**: System MUST provide `docs-import` command to manually import all documents from knowledge_doc/ folder
- **FR-023**: System MUST provide `docs-list` command to display all documents with metadata (name, category, chunks, status)
- **FR-024**: System MUST provide `docs-stats` command to show knowledge base statistics (document count, chunk count, storage size, last sync)
- **FR-025**: System MUST provide `docs-sync --force` command to force full re-sync regardless of modification timestamps
- **FR-026**: System MUST provide `docs-rebuild` command to clear and rebuild entire vector store from source documents
- **FR-027**: System MUST provide `docs-search <query>` command to test RAG retrieval (show top-N relevant chunks for query)
- **FR-028**: System MUST provide `slang-list` command to display all slang mappings with definitions
- **FR-029**: System MUST provide `slang-search <term>` command to search slang mappings

### Key Entities

- **KnowledgeDocument**: Represents a source document file
  - Attributes: id, filename, category (strategy/knowledge/mind/market_trend), file_path, file_size, content_hash, chunk_count, status (active/failed/deprecated), created_at, last_modified, last_synced
  - Relationships: has many DocumentChunks, belongs to DocumentCategory

- **DocumentChunk**: Represents a chunked segment of a document stored in vector DB
  - Attributes: id, document_id, chunk_index, content, token_count, char_count, embedding_vector, metadata_json
  - Relationships: belongs to KnowledgeDocument

- **SlangMapping**: Represents a trading jargon term definition
  - Attributes: id, term, definition, category, aliases, example_usage, source_file, confidence (for conflict resolution)
  - Relationships: may have many StockTickerMappings (for stock nicknames)

- **StockTickerMapping**: Represents stock nickname to ticker resolution
  - Attributes: id, nickname, ticker_symbol, confidence, source
  - Relationships: belongs to SlangMapping (optional)

- **SyncLog**: Tracks document sync operations
  - Attributes: id, sync_time, files_processed, files_added, files_updated, files_deleted, errors, duration_ms
  - Relationships: may have many SyncErrors

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: System can successfully parse and process 100% of supported file formats (.docx, .pdf, .txt, .md) without crashes
- **SC-002**: Document processing completes within 500ms per document on average (excluding very large documents >5000 lines)
- **SC-003**: Document chunking produces chunks with 500-1000 tokens, with <5% of chunks falling outside this range
- **SC-004**: RAG retrieval returns relevant knowledge chunks in top-3 results for 90%+ of test queries (measured by manual review)
- **SC-005**: Slang mapping system correctly resolves 95%+ of slang terms in test documents (measured by spot checking)
- **SC-006**: Auto-sync detects and processes file changes within 60 seconds for 99% of cases
- **SC-007**: Scoring quality (measured by reasoning coherence and term usage) improves by 30%+ when RAG + slang mapping is enabled compared to baseline
- **SC-008**: Zero data loss during sync operations (all document updates reflected in vector store)
- **SC-009**: CLI commands execute successfully and return results within 2 seconds for typical queries

### Quality Metrics

- **Parsing Accuracy**: 99%+ of text content extracted correctly (no truncation, encoding errors)
- **Chunk Quality**: Manual review shows 95%+ of chunks maintain semantic coherence (don't cut mid-sentence)
- **Slang Coverage**: 90%+ of slang terms in user documents have definitions in mapping
- **Sync Reliability**: 99.9% uptime for file watcher, <0.1% missed file changes

### Performance Targets

- **Import Speed**: Process entire knowledge base (36 documents, ~150,000 chars) in <30 seconds
- **Query Speed**: RAG retrieval adds <200ms latency to stock scoring queries
- **Storage Efficiency**: Vector store size remains <100MB for typical knowledge base (50 documents)

## Technical Constraints

- **Embedding Model**: Use existing HuggingFace embeddings (free, local) or OpenAI embeddings (paid, cloud) - must be compatible with current vector store implementation
- **File Watcher**: Use cross-platform library (watchdog for Python) that works on macOS, Linux, Windows
- **Database**: Reuse existing Chroma vector store - no additional database dependencies
- **Concurrency**: Ensure thread-safe operations for auto-sync background process
- **Python Version**: Must work with Python 3.11+ (current project requirement)

## Implementation Notes

### Document Cleaning Pipeline

Recommended cleaning steps:
1. Parse document to extract raw text
2. Remove page headers/footers (common patterns: "页码 X", "Page X of Y")
3. Normalize whitespace (collapse multiple spaces/newlines)
4. Detect and preserve structure (headings marked by numbering, indentation)
5. Remove formatting artifacts (e.g., "______" dividers)
6. Detect image references and add warnings if images missing
7. Split into semantic chunks using RecursiveCharacterTextSplitter

### Slang Mapping Parser

黑话映射.docx structure:
- Organized by chapters (第一章, 第二章, etc.)
- Each term follows pattern: `术语名称定义文字。补充说明：详细解释`
- Extract: term, definition (before "补充说明"), supplementary explanation (after "补充说明"), chapter/category

村委会以及其他黑话.docx likely contains stock-specific nicknames - parse as:
- Term -> Stock ticker mappings
- May require manual curation for accuracy

### Auto-Sync Implementation

Use file system watcher (watchdog library):
- Watch knowledge_doc/ folder recursively
- On file event (created, modified, deleted):
  - Debounce events (wait 5 seconds for batch of changes)
  - For created/modified: re-process document, update vectors
  - For deleted: remove vectors by document_id
- Run sync as background thread/process
- Use SQLite or JSON file to track last-processed timestamps per file

### CLI Commands Structure

Add to existing CLI in `src/cli/main.py`:
```
.venv/bin/python -m src.cli.main docs-import [--force] [--category <cat>]
.venv/bin/python -m src.cli.main docs-list [--category <cat>] [--status <status>]
.venv/bin/python -m src.cli.main docs-stats
.venv/bin/python -m src.cli.main docs-sync [--force]
.venv/bin/python -m src.cli.main docs-rebuild [--confirm]
.venv/bin/python -m src.cli.main docs-search <query> [--top-k 5]
.venv/bin/python -m src.cli.main slang-list [--category <cat>]
.venv/bin/python -m src.cli.main slang-search <term>
```

## Open Questions

1. **Storage**: Should slang mappings be stored in vector database or separate SQLite table? (Recommendation: separate table for fast lookups)
2. **Versioning**: Should system maintain version history of documents? (Recommendation: P4 future enhancement)
3. **Conflict Resolution**: When slang mapping files have conflicting definitions, should system prompt user for resolution or auto-resolve? (Recommendation: auto-resolve with newest, log warning)
4. **Image Handling**: Should system support extracting images from .docx files for future vision analysis? (Recommendation: P4 future enhancement)
5. **Multi-language**: Should system support English trading documents alongside Chinese? (Recommendation: yes if needed, use language detection in metadata)

## Dependencies

- **python-docx**: Already installed (parsing .docx files)
- **PyPDF2 or pdfplumber**: Already available via unstructured (parsing .pdf files)
- **watchdog**: NEW - cross-platform file system watcher for auto-sync
- **langchain_text_splitters**: Already installed (chunking)
- **chromadb**: Already installed (vector storage)

New dependency to add:
```toml
[project]
dependencies = [
    # ... existing
    "watchdog>=3.0.0",  # File system monitoring for auto-sync
]
```

## Testing Strategy

### Unit Tests
- Document parser: test each file format with sample files
- Slang mapper: test term extraction, conflict detection
- Chunker: test chunk size distribution, overlap correctness

### Integration Tests
- End-to-end import: add documents -> query RAG -> verify retrieval
- Auto-sync: modify file -> wait -> verify vector update
- CLI commands: run each command -> verify output format

### Manual Tests
- Import full knowledge base (36 documents)
- Score stock with RAG enabled, verify slang terms used correctly
- Add new document, verify auto-sync picks it up
- Delete document, verify vectors removed

## Rollout Plan

**Phase 1 (P1 - MVP)**: Document Import & Cleaning
- Implement document parser for all formats
- Implement cleaning pipeline
- Implement chunking and vector storage
- CLI command: `docs-import`
- Test with full knowledge base

**Phase 2 (P2 - Enhanced)**: Slang Mapping
- Parse slang mapping files
- Implement term-definition extraction
- Integrate slang glossary into prompts
- Enrich chunks with inline definitions
- CLI commands: `slang-list`, `slang-search`
- Test stock scoring quality improvement

**Phase 3 (P3 - Automated)**: Auto-Sync
- Implement file watcher
- Implement incremental sync logic
- Test concurrent operations
- CLI command: `docs-sync --force`

**Phase 4 (P3 - Operational)**: Management Tools
- Implement remaining CLI commands (`docs-list`, `docs-stats`, `docs-rebuild`, `docs-search`)
- Add error notifications
- Add logging and monitoring

## Related Documents

- `RAG_GUIDE.md` - Current RAG system documentation
- `QUICKSTART_RAG.md` - RAG setup guide
- `TECHNICAL_ANALYSIS_GUIDE.md` - Technical analysis documentation
- `.claude/context.md` - Project context and architecture
