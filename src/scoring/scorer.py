"""Core stock scoring orchestration service."""

import time
from uuid import UUID

from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from src.data_access.knowledge_docs import KnowledgeDocService
from src.data_access.stock_data import StockDataService
from src.llm_providers.base import LLMProvider
from src.models.knowledge import KnowledgeDocument
from src.models.score import ModelComparisonResult, ScoreResult, ScoringRequest
from src.scoring.prompt_builder import PromptBuilder
from src.scoring.result_parser import ResultParser
from src.utils.exceptions import (
    LLMAPIError,
    LLMTimeoutError,
    NoKnowledgeDocsError,
    TickerNotFoundError,
)
from src.utils.logging import LoggerMixin


class ScoringService(LoggerMixin):
    """Core service for scoring stocks using LLM providers."""

    def __init__(
        self,
        llm_providers: dict[str, LLMProvider],
        stock_data_service: StockDataService,
        knowledge_doc_service: KnowledgeDocService,
        vector_store=None,
        use_rag: bool = False,
        enable_technical_analysis: bool = False,
        technical_weight: float = 0.3,
        slang_mapper=None,
    ):
        """
        Initialize scoring service.

        Args:
            llm_providers: Map of model name -> LLM provider instance
            stock_data_service: Stock data access service
            knowledge_doc_service: Knowledge document service
            vector_store: Optional KnowledgeVectorStore for RAG
            use_rag: Enable RAG-based knowledge retrieval
            enable_technical_analysis: Enable technical analysis scoring
            technical_weight: Weight for technical analysis (0.0-1.0), e.g., 0.3 = 30%
            slang_mapper: Optional SlangMapper for trading terminology
        """
        self.llm_providers = llm_providers
        self.stock_data_service = stock_data_service
        self.knowledge_doc_service = knowledge_doc_service
        self.vector_store = vector_store
        self.use_rag = use_rag
        self.enable_technical_analysis = enable_technical_analysis
        self.technical_weight = technical_weight
        self.slang_mapper = slang_mapper
        self.prompt_builder = PromptBuilder(
            vector_store=vector_store, use_rag=use_rag, slang_mapper=slang_mapper
        )
        self.result_parser = ResultParser()

        # Initialize technical scorer if enabled
        self.technical_scorer = None
        if enable_technical_analysis:
            from src.technical_analysis.technical_scorer import TechnicalScorer

            # Use first available LLM with vision support
            vision_llm = llm_providers.get("gpt") or next(iter(llm_providers.values()))
            self.technical_scorer = TechnicalScorer(
                vision_llm, enable_visual_analysis=True
            )

        self.logger.info(
            f"Initialized ScoringService with {len(llm_providers)} LLM providers "
            f"(RAG: {'enabled' if use_rag else 'disabled'}, "
            f"Technical: {'enabled' if enable_technical_analysis else 'disabled'})"
        )

    async def score_single_stock(
        self,
        ticker: str,
        models: list[str] = None,
        knowledge_doc_ids: list[UUID] = None,
        perfect_case_ids: list[UUID] = None,
        stock_data_days: int = 30,
    ) -> list[ScoreResult]:
        """
        Score a single stock with one or more LLM models.

        Args:
            ticker: Stock ticker symbol
            models: Which LLM models to use (default: all available)
            knowledge_doc_ids: Which knowledge documents to include
            perfect_case_ids: Which perfect case examples to include
            stock_data_days: Days of historical data to fetch

        Returns:
            List of ScoreResults (one per model), sorted by score descending

        Raises:
            TickerNotFoundError: Ticker doesn't exist in database
            NoKnowledgeDocsError: No knowledge documents available
        """
        # Default to all available models
        if models is None:
            models = list(self.llm_providers.keys())

        # Filter to only available models
        available_models = [m for m in models if m in self.llm_providers]
        if not available_models:
            raise ValueError(f"No available models from requested: {models}")

        self.logger.info(f"Scoring {ticker} with models: {available_models}")

        # Validate ticker exists
        ticker_exists = await self.stock_data_service.validate_ticker(ticker)
        if not ticker_exists:
            raise TickerNotFoundError(ticker)

        # Load knowledge documents
        knowledge_docs = await self._load_knowledge_docs(knowledge_doc_ids)
        if not knowledge_docs:
            raise NoKnowledgeDocsError(
                "At least one active knowledge document is required for scoring"
            )

        # Load stock data
        stock_data = await self.stock_data_service.get_stock_data(ticker, days=stock_data_days)

        # Load perfect cases (optional)
        perfect_cases = []  # TODO: Implement in Phase 5

        # Create request
        request = ScoringRequest(
            tickers=[ticker],
            selected_models=available_models,
            knowledge_doc_ids=[doc.id for doc in knowledge_docs],
            perfect_case_ids=perfect_case_ids or [],
            stock_data_days=stock_data_days,
            batch_mode=False,
        )

        # Build prompt
        prompt = self.prompt_builder.build_scoring_prompt(
            ticker=ticker,
            knowledge_docs=knowledge_docs,
            stock_data=stock_data,
            perfect_cases=perfect_cases,
        )

        # Perform technical analysis if enabled
        technical_result = None
        if self.enable_technical_analysis and self.technical_scorer:
            try:
                self.logger.info(f"Performing technical analysis for {ticker}")
                technical_result = await self.technical_scorer.score_technical(
                    ticker, stock_data
                )
                self.logger.info(
                    f"Technical analysis complete: {technical_result['technical_score']}/100"
                )
            except Exception as e:
                self.logger.error(f"Technical analysis failed: {e}")
                technical_result = None

        # Score with each model (fundamental analysis)
        results = []
        for model_name in available_models:
            try:
                fundamental_result = await self._score_with_model(
                    model_name=model_name,
                    prompt=prompt,
                    ticker=ticker,
                    request_id=request.id,
                )

                # Combine fundamental and technical scores if available
                if technical_result:
                    combined_score = int(
                        fundamental_result.score * (1 - self.technical_weight)
                        + technical_result["technical_score"] * self.technical_weight
                    )

                    # Add technical analysis to reasoning
                    fundamental_result.reasoning += (
                        f"\n\n--- 技术面分析 (权重{self.technical_weight*100:.0f}%) ---\n"
                        f"{technical_result['reasoning']}"
                    )

                    # Update score
                    original_score = fundamental_result.score
                    fundamental_result.score = combined_score

                    # Store technical details
                    fundamental_result.metadata["technical_analysis"] = {
                        "enabled": True,
                        "technical_score": technical_result["technical_score"],
                        "fundamental_score": original_score,
                        "combined_score": combined_score,
                        "indicators": technical_result["indicators"],
                        "signals": technical_result["signals"],
                        "chart_path": technical_result.get("chart_path"),
                    }

                    self.logger.info(
                        f"{model_name} scored {ticker}: "
                        f"Fundamental={original_score}, Technical={technical_result['technical_score']}, "
                        f"Combined={combined_score}/100"
                    )
                else:
                    self.logger.info(
                        f"{model_name} scored {ticker}: {fundamental_result.score}/100"
                    )

                results.append(fundamental_result)

            except Exception as e:
                self.logger.error(f"Failed to score with {model_name}: {e}")
                # Continue with other models

        if not results:
            raise Exception("All models failed to score the stock")

        # Sort by score descending
        results.sort(key=lambda r: r.score, reverse=True)

        return results

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=2, min=2, max=10),
        retry=retry_if_exception_type((LLMAPIError, LLMTimeoutError)),
        reraise=True,
    )
    async def _score_with_model(
        self,
        model_name: str,
        prompt: str,
        ticker: str,
        request_id: UUID,
    ) -> ScoreResult:
        """
        Score with a single model (with retry logic).

        Args:
            model_name: Name of LLM model
            prompt: Complete prompt
            ticker: Stock ticker
            request_id: Parent request ID

        Returns:
            ScoreResult

        Raises:
            LLMAPIError: If API call fails after retries
            LLMTimeoutError: If request times out after retries
        """
        provider = self.llm_providers[model_name]

        start_time = time.time()

        # Call LLM (this function has retry decorator)
        raw_response = await provider.score_stock(prompt)

        response_time_ms = int((time.time() - start_time) * 1000)

        # Parse response
        result = self.result_parser.parse_llm_response(
            raw_response=raw_response,
            ticker=ticker,
            model_used=model_name,
            request_id=request_id,
            response_time_ms=response_time_ms,
        )

        return result

    async def compare_models(
        self,
        ticker: str,
        knowledge_doc_ids: list[UUID] = None,
        perfect_case_ids: list[UUID] = None,
    ) -> ModelComparisonResult:
        """
        Score same stock with all models and format comparison.

        Args:
            ticker: Stock ticker symbol
            knowledge_doc_ids: Which knowledge documents to include
            perfect_case_ids: Which perfect case examples to include

        Returns:
            ModelComparisonResult with consensus and variance
        """
        # Score with all available models
        results = await self.score_single_stock(
            ticker=ticker,
            models=None,  # Use all models
            knowledge_doc_ids=knowledge_doc_ids,
            perfect_case_ids=perfect_case_ids,
        )

        # Calculate statistics
        scores = [r.score for r in results]
        consensus_score = sum(scores) / len(scores)

        # Calculate variance
        variance = sum((s - consensus_score) ** 2 for s in scores) / len(scores)
        std_dev = variance**0.5

        # Determine agreement level
        if std_dev < 5:
            agreement_level = "high"
        elif std_dev < 15:
            agreement_level = "medium"
        else:
            agreement_level = "low"

        comparison = ModelComparisonResult(
            ticker=ticker,
            results=results,
            score_variance=std_dev,
            consensus_score=consensus_score,
            agreement_level=agreement_level,
        )

        self.logger.info(
            f"Model comparison for {ticker}: "
            f"consensus={consensus_score:.1f}, "
            f"variance={std_dev:.2f}, "
            f"agreement={agreement_level}"
        )

        return comparison

    async def _load_knowledge_docs(self, doc_ids: list[UUID] = None) -> list[KnowledgeDocument]:
        """
        Load knowledge documents.

        Args:
            doc_ids: Specific document IDs to load (None = all active)

        Returns:
            List of KnowledgeDocuments
        """
        if doc_ids:
            docs = []
            for doc_id in doc_ids:
                try:
                    doc = await self.knowledge_doc_service.get_knowledge_document(doc_id)
                    if doc.is_active:
                        docs.append(doc)
                except Exception as e:
                    self.logger.warning(f"Could not load document {doc_id}: {e}")
            return docs
        else:
            # Load all active documents
            return await self.knowledge_doc_service.list_knowledge_documents(active_only=True)
