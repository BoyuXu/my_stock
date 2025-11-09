"""LLM prompt construction for stock scoring."""

from src.models.knowledge import KnowledgeDocument, PerfectCaseExample
from src.models.stock import StockData
from src.utils.logging import LoggerMixin


class PromptBuilder(LoggerMixin):
    """Builder for constructing LLM prompts for stock scoring."""

    def __init__(self, vector_store=None, use_rag: bool = False, slang_mapper=None):
        """
        Initialize prompt builder.

        Args:
            vector_store: Optional KnowledgeVectorStore for RAG
            use_rag: Enable RAG-based knowledge retrieval
            slang_mapper: Optional SlangMapper for trading terminology
        """
        self.vector_store = vector_store
        self.use_rag = use_rag
        self.slang_mapper = slang_mapper

    def build_scoring_prompt(
        self,
        ticker: str,
        knowledge_docs: list[KnowledgeDocument],
        stock_data: list[StockData],
        perfect_cases: list[PerfectCaseExample] = None,
        max_tokens: int = 8000,
    ) -> str:
        """
        Construct complete LLM prompt for stock scoring.

        Args:
            ticker: Stock ticker symbol
            knowledge_docs: User's investment knowledge documents
            stock_data: Recent daily stock data
            perfect_cases: Optional perfect case examples
            max_tokens: Token budget for prompt (truncate docs if needed)

        Returns:
            Complete prompt ready for LLM
        """
        if perfect_cases is None:
            perfect_cases = []

        prompt_parts = []

        # System role
        prompt_parts.append(self._build_system_role())

        # Investment knowledge
        if self.use_rag and self.vector_store:
            knowledge_section = self._build_knowledge_section_rag(ticker, stock_data, max_tokens)
        else:
            knowledge_section = self._build_knowledge_section(knowledge_docs, max_tokens)
        prompt_parts.append(knowledge_section)

        # Trading slang glossary (if available)
        if self.slang_mapper:
            slang_section = self._build_slang_section(knowledge_section + str(stock_data))
            if slang_section:
                prompt_parts.append(slang_section)

        # Perfect case examples (if provided)
        if perfect_cases:
            examples_section = self._build_examples_section(perfect_cases)
            prompt_parts.append(examples_section)

        # Stock data
        stock_section = self._build_stock_data_section(ticker, stock_data)
        prompt_parts.append(stock_section)

        # Scoring instructions
        prompt_parts.append(self._build_scoring_instructions())

        final_prompt = "\n\n".join(prompt_parts)

        self.logger.debug(
            f"Built prompt for {ticker}: "
            f"{len(final_prompt)} chars, "
            f"{len(knowledge_docs)} docs, "
            f"{len(perfect_cases)} examples"
        )

        return final_prompt

    def _build_system_role(self) -> str:
        """Build system role section."""
        return (
            "# ROLE\n"
            "You are an expert investment analyst evaluating stocks based on "
            "specific investment criteria and principles."
        )

    def _build_knowledge_section_rag(
        self, ticker: str, stock_data: list[StockData], max_tokens: int
    ) -> str:
        """Build investment knowledge section using RAG retrieval."""
        if not self.vector_store:
            self.logger.error("RAG enabled but vector_store not available")
            return "# INVESTMENT KNOWLEDGE\n(RAG not properly configured)"

        # Build query based on ticker and recent price movement
        query_parts = [f"评估 {ticker} 股票的投资价值"]

        if stock_data:
            latest = stock_data[0]
            oldest = stock_data[-1] if len(stock_data) > 1 else latest

            # Add price trend to query
            if len(stock_data) > 1:
                price_change_pct = (
                    (float(latest.close) - float(oldest.close)) / float(oldest.close) * 100
                )
                if price_change_pct > 10:
                    query_parts.append("高增长股票")
                elif price_change_pct < -10:
                    query_parts.append("下跌股票 风险评估")

        query = " ".join(query_parts)

        # Retrieve relevant chunks (more chunks since they're smaller)
        relevant_chunks = self.vector_store.search_relevant(query=query, k=10, score_threshold=0.3)

        if not relevant_chunks:
            self.logger.warning("No relevant knowledge chunks found via RAG")
            return "# INVESTMENT KNOWLEDGE\n(No relevant knowledge found)"

        # Build knowledge section from retrieved chunks
        knowledge_text = "# INVESTMENT KNOWLEDGE (Retrieved via RAG)\n\n"
        knowledge_text += "Below are the most relevant investment principles for this analysis:\n\n"

        # Estimate token budget (1 token ≈ 4 chars)
        max_chars = max_tokens * 4 * 0.5
        total_chars = 0

        chunks_used = 0
        for i, chunk in enumerate(relevant_chunks):
            content = chunk["content"]
            metadata = chunk["metadata"]
            score = chunk["score"]

            chunk_text = f"## Principle {i + 1} (Relevance: {score:.2f})\n"
            chunk_text += f"Source: {metadata.get('filename', 'Unknown')}\n"
            chunk_text += f"{content}\n\n"

            if total_chars + len(chunk_text) > max_chars:
                self.logger.info(
                    f"Stopped adding chunks at {chunks_used}/{len(relevant_chunks)} "
                    f"due to token limit"
                )
                break

            knowledge_text += chunk_text
            total_chars += len(chunk_text)
            chunks_used += 1

        self.logger.info(
            f"RAG: Retrieved {chunks_used} relevant chunks for {ticker} (query: '{query}')"
        )

        return knowledge_text

    def _build_knowledge_section(
        self, knowledge_docs: list[KnowledgeDocument], max_tokens: int
    ) -> str:
        """Build investment knowledge section (traditional way)."""
        if not knowledge_docs:
            self.logger.warning("No knowledge documents provided for prompt")
            return "# INVESTMENT KNOWLEDGE\n(No investment knowledge provided)"

        # Estimate token usage (rough: 1 token ≈ 4 characters)
        max_chars = max_tokens * 4 * 0.5  # Use ~50% of budget for knowledge docs

        knowledge_text = "# INVESTMENT KNOWLEDGE\n\n"
        knowledge_text += (
            "Below are the investment principles and criteria that should guide your analysis:\n\n"
        )

        total_chars = 0
        docs_included = 0

        # Prioritize most recent documents
        for doc in knowledge_docs:
            if total_chars + len(doc.content) > max_chars:
                truncated_content = doc.content[: int(max_chars - total_chars)]
                knowledge_text += f"## {doc.filename}\n{truncated_content}...\n"
                self.logger.warning(f"Truncated document {doc.filename} to fit token budget")
                break
            else:
                knowledge_text += f"## {doc.filename}\n{doc.content}\n\n"
                total_chars += len(doc.content)
                docs_included += 1

        if docs_included < len(knowledge_docs):
            remaining = len(knowledge_docs) - docs_included
            self.logger.warning(f"Omitted {remaining} documents due to token limit")

        return knowledge_text

    def _build_examples_section(self, perfect_cases: list[PerfectCaseExample]) -> str:
        """Build perfect case examples section."""
        examples_text = "# PERFECT CASE EXAMPLES\n\n"
        examples_text += (
            "The following stocks represent ideal investment targets based on the criteria:\n\n"
        )

        for case in perfect_cases:
            examples_text += f"## {case.ticker}"
            if case.company_name:
                examples_text += f" - {case.company_name}"
            examples_text += f"\n\n{case.description}\n\n"

            examples_text += "**Key Characteristics:**\n"
            for char in case.characteristics:
                examples_text += f"- {char}\n"
            examples_text += "\n"

        return examples_text

    def _build_stock_data_section(self, ticker: str, stock_data: list[StockData]) -> str:
        """Build stock data section."""
        if not stock_data:
            return f"# STOCK DATA: {ticker}\n\n(No recent data available)"

        latest = stock_data[0]  # Most recent
        oldest = stock_data[-1] if len(stock_data) > 1 else latest

        stock_text = f"# STOCK DATA: {ticker}\n\n"

        # Latest data
        stock_text += "## Latest Trading Day\n"
        stock_text += f"- Date: {latest.date}\n"
        stock_text += f"- Price: ${float(latest.close):.2f}\n"
        stock_text += f"- Open: ${float(latest.open):.2f}\n"
        stock_text += f"- High: ${float(latest.high):.2f}\n"
        stock_text += f"- Low: ${float(latest.low):.2f}\n"
        stock_text += f"- Volume: {latest.volume:,}\n"

        if latest.ma_20:
            stock_text += f"- 20-day MA: ${float(latest.ma_20):.2f}\n"
        if latest.ma_50:
            stock_text += f"- 50-day MA: ${float(latest.ma_50):.2f}\n"
        if latest.rsi:
            stock_text += f"- RSI: {latest.rsi:.2f}\n"

        # Price trend
        if len(stock_data) > 1:
            price_change = float(latest.close - oldest.close)
            price_change_pct = (price_change / float(oldest.close)) * 100

            stock_text += f"\n## {len(stock_data)}-Day Trend\n"
            stock_text += f"- Starting Price ({oldest.date}): ${float(oldest.close):.2f}\n"
            stock_text += f"- Current Price ({latest.date}): ${float(latest.close):.2f}\n"
            stock_text += f"- Change: ${price_change:+.2f} ({price_change_pct:+.2f}%)\n"

            # Volume trend
            avg_volume = sum(d.volume for d in stock_data) // len(stock_data)
            stock_text += f"- Average Volume: {avg_volume:,}\n"

        return stock_text

    def _build_slang_section(self, context: str) -> str:
        """
        Build trading slang glossary section based on context.

        Args:
            context: Combined context to detect relevant slang terms

        Returns:
            Slang glossary section or empty string if no relevant terms
        """
        if not self.slang_mapper or not self.slang_mapper.mappings:
            return ""

        # Get relevant slang terms from context
        relevant_terms = self.slang_mapper.get_relevant_terms(context, max_terms=15)

        if not relevant_terms:
            return ""

        slang_text = "# 交易术语词汇表\n\n"
        slang_text += "以下是本次分析中可能涉及的交易术语及其含义：\n\n"

        # Group by category
        by_category = {}
        for term_info in relevant_terms:
            category = term_info["category"]
            if category not in by_category:
                by_category[category] = []
            by_category[category].append(term_info)

        for category, terms in by_category.items():
            slang_text += f"### {category}\n"
            for term_info in terms:
                slang_text += f"- **{term_info['term']}**: {term_info['definition']}\n"
            slang_text += "\n"

        self.logger.info(
            f"Injected {len(relevant_terms)} slang terms across {len(by_category)} categories"
        )

        return slang_text

    def _build_scoring_instructions(self) -> str:
        """Build scoring task instructions."""
        return """# SCORING TASK

Based on the investment principles and perfect case examples above, evaluate this stock.

Provide your analysis in the following format:

SCORE: <number from 0-100>

REASONING: <detailed explanation of your score, referencing specific principles from the investment knowledge. Explain how this stock aligns or conflicts with the stated criteria.>

STRENGTHS: <list key positive factors>
- Strength 1
- Strength 2
- ...

CONCERNS: <list key concerns or risks>
- Concern 1
- Concern 2
- ...

Important:
- Score of 100 = perfect match with investment criteria
- Score of 0 = completely fails investment criteria
- Score of 50 = neutral/mixed signals
- Reference specific principles from the investment knowledge in your reasoning
- Compare characteristics to the perfect case examples where relevant
- Consider both quantitative data and qualitative factors
"""
