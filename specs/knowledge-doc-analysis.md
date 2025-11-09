# Knowledge Document Analysis Summary

**Analysis Date**: 2025-11-07
**Source**: `/Users/boyu.xu/Documents/self_repo/stock_recommendation/knowledge_doc/`

## Document Inventory

### Overview Statistics

| Category | Files | Description |
|----------|-------|-------------|
| **strategy/** | 13 files | Stock selection strategies (B1/B2/B3 buy points, trading disciplines) |
| **knowledge/** | 11 files | Basic stock knowledge and unique judgment methods |
| **mind/** | 3 files | Trading psychology and mindset guidance |
| **market_trend/** | 3 files | Real-time market trend strategies (Q4, 十五五规划, etc.) |
| **Root - Slang Mappings** | 2 files | 黑话映射.docx (4,721 chars), 村委会以及其他黑话.docx (877KB) |
| **TOTAL** | 32 files | Complete trading knowledge system |

### File Format
- **All files**: .docx (Microsoft Word) format
- **Encoding**: UTF-8 (Chinese content)
- **Average size**: Varies from 10KB to 4.6MB (战法案例考试.docx is largest)

## Content Quality Assessment

### ✅ High-Quality Documents (Ready for RAG)

**Strategy Documents** (e.g., b1交易纪律.docx):
- **Structure**: Well-organized with numbered sections (1. 策略, 2. 止损原则, etc.)
- **Content**: Practical trading rules with concrete examples
- **Example**: "B1策略：3-4天时限，不涨就'拍掉'" (B1 strategy: 3-4 day time limit, sell if no rise)
- **Quality Score**: 9/10 - Directly usable for RAG
- **Cleaning Needed**: Minimal - just whitespace normalization

**Mind Documents** (e.g., 心法.docx):
- **Structure**: Chapter-based organization (第一章, 第二章, etc.)
- **Content**: Trading psychology using analogies (e.g., Nobel Prize immune system analogy)
- **Style**: Conversational but structured, maintains coherent narrative
- **Quality Score**: 8/10 - Good for RAG after minor cleaning
- **Cleaning Needed**: Remove casual interjections, preserve core concepts

### 🔍 Special Processing Required

**黑话映射.docx** (Slang Mapping):
- **Structure**: Highly structured glossary with 4 chapters:
  1. 第一章: 交易策略与买卖点体系 (Trading strategies)
  2. 第二章: 持仓管理与仓位操作 (Position management)
  3. 第三章: 市场主体与资金行为 (Market participants)
  4. 第四章: 走势形态与技术信号 (Technical patterns)
- **Format**: `术语名称定义。补充说明：详细解释`
- **Examples**:
  - "少妇战法 - Z哥核心短线交易策略总纲" (Core short-term trading strategy)
  - "白线 - 短期趋势线/MA20/持股线" (Short-term trend line / MA20)
  - "黄线 - 知行多空线/大哥线/MA60" (Long-term trend line / MA60)
  - "B1 - 最佳买点" (Best buy point)
  - "B2 - 次级买点/追加买点" (Secondary buy point)
  - "村委会 - A股核心资产代称" (Core A-share assets nickname)
- **Parsing Strategy**:
  1. Split by chapters
  2. Extract term-definition pairs using pattern matching
  3. Separate main definition from supplementary explanation
  4. Store in queryable dictionary structure
- **Processing Priority**: P2 - Critical for LLM understanding

**村委会以及其他黑话.docx** (Stock Nickname Mapping):
- **Size**: 877KB - large file, likely contains extensive mappings
- **Purpose**: Maps stock nicknames to actual tickers
- **Example potential content**: "宁子 -> [ticker]", "茅台 -> [ticker]"
- **Parsing Strategy**:
  1. Extract nickname -> ticker pairs
  2. May contain tables or structured lists
  3. Requires validation against actual stock database
- **Processing Priority**: P2 - Enables natural language queries

### 📊 Document Characteristics

**Common Patterns Observed**:
1. **Numbered Lists**: Most strategy docs use 1. 2. 3. format
2. **Chinese Punctuation**: Uses "。" "，" "：" instead of ". , :"
3. **Emphasis Markers**: Uses quotation marks "某票" or brackets (如某票)
4. **Examples**: Inline examples with concrete numbers (如13.14元止损)
5. **Analogies**: Mind docs use extensive analogies and storytelling

**Potential Cleaning Issues**:
1. **Whitespace**: Inconsistent spacing between sections
2. **Formatting**: May contain Word formatting artifacts
3. **References**: Some docs may reference external images (not present in text)
4. **Tone Variations**: Strategy docs are formal, mind docs are conversational
5. **Duplicates**: Terms may be defined differently across documents

## Slang/Jargon Analysis

### Critical Terms for LLM Understanding

**Trading Strategy Terms** (Must understand for scoring):
- **少妇战法**: Core short-term trading strategy framework
- **B1/B2/B3**: Hierarchical buy points (最佳买点, 次级买点, etc.)
- **S1/S2/S3**: Hierarchical sell signals (卖出信号分级)
- **特扑**: "Breakthrough" (突破的谐音)

**Technical Indicator Terms** (Custom Z哥 indicators):
- **白线**: 知行短期趋势线，EMA(EMA(CLOSE,10),10) - 双重EMA平滑
- **黄线**: 知行多空线，(MA(14)+MA(28)+MA(57)+MA(114))/4 - 4条MA平均
- **BBI**: 多空指标，(MA(3)+MA(6)+MA(12)+MA(24))/4 - 短周期MA平均

**Position Management Terms**:
- **拍/拍掉**: Sell decisively (execute discipline)
- **卤煮/放飞**: Take profit partially, let rest run
- **抡/反复抡**: Wave trading (buy on dip, sell on bounce)
- **曼城阵容**: Core long-term position portfolio
- **试训仓**: Observation position (small test position)

**Market Participant Terms**:
- **村委会**: Core A-share assets (government-backed quality stocks)
- **百岁山**: Western-leaning institutions (skeptical of Chinese assets)
- **麒麟会**: Smart long-term main capital (not pump-and-dump)
- **气氛组**: Hype stocks (small contribution, high volatility)

**Risk Terms**:
- **漏了**: Broke support level (止损信号)
- **一泡稀**: Stock trend deteriorated significantly
- **SB1**: Failed B1 (should have worked but didn't, stop loss needed)

### Mapping Strategy

**Three-Tier Approach**:

1. **Tier 1 - Direct Mapping** (for standard indicators):
   ```
   白线 -> MA20 (20-day moving average)
   黄线 -> MA60 (60-day moving average)
   RSI -> RSI (no translation needed)
   ```

2. **Tier 2 - Contextual Expansion** (for strategies):
   ```
   B1 -> "B1[最佳买点：回调后首次符合少妇战法的买入机会]"
   少妇战法 -> "少妇战法[选择图形完美的股票，在特定买点介入]"
   ```

3. **Tier 3 - Stock Nickname Resolution** (requires validation):
   ```
   宁子 -> Resolve to ticker (e.g., "688981")
   茅台 -> Resolve to ticker (e.g., "600519")
   ```

## Processing Recommendations

### Phase 1: Document Import (P1)

**Action Items**:
1. Parse all 32 .docx files using python-docx
2. Extract text content, preserve structure (numbered lists, chapters)
3. Remove Word formatting artifacts (page breaks, headers/footers)
4. Normalize whitespace and punctuation
5. Chunk into 500-1000 token segments with 100-token overlap
6. Store in Chroma vector DB with metadata:
   - Category (strategy/knowledge/mind/market_trend)
   - Filename
   - Chunk index
   - Timestamp

**Expected Output**: ~200-300 chunks covering all trading knowledge

### Phase 2: Slang Mapping (P2)

**Action Items**:
1. Parse 黑话映射.docx:
   - Extract 4 chapters
   - Parse each term-definition pair
   - Structure: `{term: str, definition: str, category: str, supplementary: str}`
2. Parse 村委会以及其他黑话.docx:
   - Extract stock nickname mappings
   - Validate against stock database
   - Structure: `{nickname: str, ticker: str, confidence: float}`
3. Build slang dictionary for prompt injection
4. Create inline expansion rules for RAG chunks

**Expected Output**:
- ~50-100 trading term definitions
- ~20-50 stock nickname mappings

### Phase 3: Auto-Sync (P3)

**Action Items**:
1. Install watchdog library for file monitoring
2. Watch knowledge_doc/ folder recursively
3. On file change event:
   - Debounce (wait 5s for batch)
   - Re-process changed files only
   - Update vector store incrementally
4. Log all sync operations to database
5. Handle errors gracefully (skip bad files, continue)

**Expected Behavior**: Changes propagate to RAG within 60 seconds

## Potential Issues & Mitigations

### Issue 1: Document References Missing Images
**Example**: "如图1所示" (as shown in figure 1) but no image present
**Impact**: Context loss, incomplete understanding
**Mitigation**:
- Flag chunks with image references in metadata
- Ask user to provide image descriptions or use visual analysis
- Mark document as "incomplete" in status

### Issue 2: Conflicting Definitions Across Documents
**Example**: Same term defined differently in old vs new docs
**Impact**: Confusion in RAG retrieval, inconsistent scoring
**Mitigation**:
- Use document timestamps to prefer newer definitions
- Log conflicts for user review
- Allow user to mark documents as "deprecated"

### Issue 3: Conversational Style in Mind Docs
**Example**: "听我慢慢唠" (let me slowly explain), casual interjections
**Impact**: Noise in RAG, less professional output
**Mitigation**:
- Light cleaning to remove filler words
- Preserve core concepts and analogies (they're pedagogically valuable)
- Don't over-sanitize - conversational tone aids understanding

### Issue 4: Large Slang Mapping File (877KB)
**Example**: 村委会以及其他黑话.docx is very large
**Impact**: May contain many mappings, parsing could be slow
**Mitigation**:
- Stream processing instead of loading entire file
- Cache parsed mappings in database
- Implement pagination for CLI display

### Issue 5: Real-time Market Trend Docs
**Example**: market_trend/1015.docx, q4.docx (time-sensitive)
**Impact**: Content may become stale quickly
**Mitigation**:
- Add "validity_period" metadata field
- Flag old trend docs as "expired" after threshold (e.g., 90 days)
- Allow user to manually mark as "active" if still relevant

## Testing Checklist

### Document Processing Tests
- [ ] Parse all 32 documents without errors
- [ ] Verify chunk count is reasonable (200-300 total)
- [ ] Check chunk size distribution (95%+ in 500-1000 token range)
- [ ] Verify no encoding errors (Chinese characters display correctly)
- [ ] Confirm structure preservation (numbered lists, headings intact)

### Slang Mapping Tests
- [ ] Extract all term-definition pairs from 黑话映射.docx
- [ ] Verify 4 categories correctly parsed
- [ ] Test inline expansion: "B1" -> "B1[最佳买点]"
- [ ] Test prompt injection: prompt includes relevant slang glossary
- [ ] Verify stock nickname resolution works (if ticker mapping available)

### RAG Retrieval Tests
- [ ] Query "B1买点" -> retrieves B1 strategy chunks
- [ ] Query "止损" -> retrieves stop-loss discipline chunks
- [ ] Query "白线" -> retrieves MA20 technical indicator info
- [ ] Query "村委会" -> retrieves core asset selection knowledge
- [ ] Query using slang -> LLM response shows understanding

### Auto-Sync Tests
- [ ] Add new document -> system detects within 60s
- [ ] Modify existing document -> vectors updated correctly
- [ ] Delete document -> vectors removed from DB
- [ ] Batch changes (add 5 files) -> all processed correctly
- [ ] Error case (corrupted file) -> system continues, logs error

## Next Steps

1. **Review Specification**: Check `specs/knowledge-doc-processor-spec.md` for detailed requirements
2. **Approve Priority**: Confirm P1 (document import) as first implementation phase
3. **Start Implementation**: Begin with document parser and cleaning pipeline
4. **Incremental Testing**: Test with small subset (e.g., 5 strategy docs) before full import
5. **Iterate**: Refine cleaning rules based on test results

## Appendix: Sample Document Excerpts

### Strategy Doc Sample (b1交易纪律.docx)
```
1. B1策略：3-4天时限，不涨就"拍掉"
首先明确"B1"的定义：不是随便找个低点就叫B1，得是有量价支撑、图形符合预期的买点...
B1买入后，最多等3-4天，必须拉起来；要是3-4天不涨，还出两个上影线，就别抱幻想了，直接止损。
```

### Mind Doc Sample (心法.docx)
```
第一章 先搞懂：股市里的"免疫紊乱"，其实都是心态乱了
诺贝尔生理学或医学奖里说，免疫系统的核心难题是"区分自我与非我"...
放到股市里，咱们很多兄弟的"交易免疫系统"，恰恰就栽在这一步...
```

### Slang Mapping Sample (黑话映射.docx)
```
第一章 交易策略与买卖点体系
少妇战法：Z哥核心短线交易策略总纲，核心逻辑是"选择图形完美的股票，在特定买点介入"。
补充说明：其他短线买卖信号均围绕此战法展开，是短线操作的"顶层框架"。

B1：最佳买点，指股价经调整后，首次符合"少妇战法"标准的买入机会。
补充说明：安全性与胜率最高，是短线首选买点。
```

---

**Analysis Complete** - Ready for implementation based on specification document.
