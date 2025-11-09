"""Hybrid scoring system: Local models for initial scoring, Online models for top refinement."""

import asyncio
from datetime import date
from typing import Any

from src.data_access.knowledge_docs import KnowledgeDocService
from src.data_access.stock_data import StockDataService
from src.data_access.strategy_data import StrategyDataService
from src.data_access.vector_store import KnowledgeVectorStore
from src.llm_providers.base import LLMProvider
from src.ml_scoring.feature_scorer import MLFeatureScorer
from src.scoring.prompt_builder import PromptBuilder
from src.scoring.result_parser import ResultParser
from src.similarity.pattern_similarity import PatternSimilarityAnalyzer
from src.utils.logging import LoggerMixin


class HybridScorer(LoggerMixin):
    """
    Hybrid scoring system with two-stage analysis.

    Stage 1: Local model + RAG + ML features (fast, all stocks)
    Stage 2: Online models (detailed, top 20 only)
    """

    def __init__(
        self,
        local_llm: LLMProvider,  # Ollama local model
        online_llms: dict[str, LLMProvider],  # OpenAI/DeepSeek/Qwen
        stock_data_service: StockDataService,
        strategy_data_service: StrategyDataService,
        knowledge_doc_service: KnowledgeDocService,
        vector_store: KnowledgeVectorStore | None = None,
        ml_feature_scorer: MLFeatureScorer | None = None,
        pattern_similarity_analyzer: PatternSimilarityAnalyzer | None = None,
    ):
        """
        Initialize hybrid scorer.

        Args:
            local_llm: Local LLM provider (e.g., Ollama)
            online_llms: Online LLM providers for detailed analysis
            stock_data_service: Stock data service
            strategy_data_service: Strategy data service
            knowledge_doc_service: Knowledge document service
            vector_store: Vector store for RAG
            ml_feature_scorer: ML feature scorer
            pattern_similarity_analyzer: Pattern similarity analyzer
        """
        self.local_llm = local_llm
        self.online_llms = online_llms
        self.stock_data_service = stock_data_service
        self.strategy_data_service = strategy_data_service
        self.knowledge_doc_service = knowledge_doc_service
        self.vector_store = vector_store
        self.ml_feature_scorer = ml_feature_scorer
        self.pattern_similarity_analyzer = pattern_similarity_analyzer

        self.prompt_builder = PromptBuilder(
            vector_store=vector_store,
            use_rag=True if vector_store else False,
        )
        self.result_parser = ResultParser()

        self.logger.info(
            f"Initialized HybridScorer: local={local_llm.get_provider_name()}, "
            f"online={list(online_llms.keys())}, RAG={'enabled' if vector_store else 'disabled'}"
        )

    async def score_all_stocks(
        self,
        tickers: list[str],
        scoring_date: date,
        stock_data_days: int = 30,
    ) -> list[dict[str, Any]]:
        """
        Stage 1: Score all stocks using local model + RAG + ML features.

        This is fast and uses internal knowledge.

        Args:
            tickers: List of stock tickers
            scoring_date: Date to score (use only data up to this date)
            stock_data_days: Days of historical data

        Returns:
            List of scoring results sorted by score descending
        """
        self.logger.info(f"Stage 1: Scoring {len(tickers)} stocks with local model + RAG")

        results = []

        for ticker in tickers:
            try:
                result = await self._score_with_local_model(
                    ticker=ticker,
                    scoring_date=scoring_date,
                    stock_data_days=stock_data_days,
                )
                results.append(result)
            except Exception as e:
                self.logger.error(f"Failed to score {ticker} with local model: {e}")
                continue

        # Sort by score descending
        results.sort(key=lambda x: x.get("local_score", 0), reverse=True)

        self.logger.info(
            f"Stage 1 complete: scored {len(results)} stocks, "
            f"avg score={sum(r.get('local_score', 0) for r in results) / len(results):.2f}"
        )

        return results

    async def refine_top_stocks(
        self,
        top_results: list[dict[str, Any]],
        scoring_date: date,
        stock_data_days: int = 30,
    ) -> list[dict[str, Any]]:
        """
        Stage 2: Refine top stocks with online models for market insights.

        This queries external models for:
        - Market sentiment
        - Industry trends
        - External analysis
        - Risk assessment

        Args:
            top_results: Top N results from stage 1
            scoring_date: Scoring date
            stock_data_days: Days of historical data

        Returns:
            Refined results with online model insights
        """
        self.logger.info(
            f"Stage 2: Refining top {len(top_results)} stocks with online models"
        )

        refined_results = []

        for result in top_results:
            ticker = result["ticker"]

            try:
                # Get online model insights
                online_insights = await self._get_online_insights(
                    ticker=ticker,
                    local_result=result,
                    scoring_date=scoring_date,
                    stock_data_days=stock_data_days,
                )

                # Combine local and online results
                refined = {
                    **result,
                    "online_insights": online_insights,
                    "final_score": self._calculate_final_score(result, online_insights),
                    "recommendation": self._generate_recommendation(result, online_insights),
                }

                refined_results.append(refined)

            except Exception as e:
                self.logger.error(f"Failed to refine {ticker} with online models: {e}")
                # Keep original result if online refinement fails
                refined_results.append({
                    **result,
                    "online_insights": None,
                    "final_score": result.get("local_score", 0),
                    "recommendation": result.get("local_recommendation", ""),
                })

        # Sort by final score
        refined_results.sort(key=lambda x: x.get("final_score", 0), reverse=True)

        self.logger.info(
            f"Stage 2 complete: refined {len(refined_results)} stocks"
        )

        return refined_results

    async def _score_with_local_model(
        self,
        ticker: str,
        scoring_date: date,
        stock_data_days: int,
    ) -> dict[str, Any]:
        """Score a stock with local model + RAG + ML features."""
        # Get stock data
        stock_data = await self.stock_data_service.get_stock_data(
            ticker, days=stock_data_days, end_date=scoring_date
        )

        # Get features
        features = None
        if self.strategy_data_service:
            features = await self.strategy_data_service.get_stock_factor_features(
                ticker, scoring_date
            )

        # ML feature score
        ml_score = None
        if self.ml_feature_scorer and features:
            ml_result = await self.ml_feature_scorer.score_by_features(
                ticker, scoring_date
            )
            ml_score = ml_result.get("score", 0)

        # Build prompt with RAG
        if self.vector_store:
            # Get relevant knowledge from RAG
            query = f"分析股票 {ticker} 的投资价值，考虑技术面和基本面"
            rag_context = await self._get_rag_context(query)
        else:
            rag_context = ""

        prompt = self._build_local_prompt(ticker, stock_data, features, rag_context)

        # Query local LLM
        llm_response = await self.local_llm.score_stock(prompt, temperature=0.7)

        # Parse response
        parsed = self.result_parser.parse_llm_response(
            raw_response=llm_response,
            ticker=ticker,
            model_used="local",
            request_id=None,
            response_time_ms=0,
        )

        # Calculate local score (LLM 50% + ML 50%)
        llm_score = parsed.score
        if ml_score:
            local_score = llm_score * 0.5 + ml_score * 0.5
        else:
            local_score = llm_score

        return {
            "ticker": ticker,
            "local_score": local_score,
            "llm_score": llm_score,
            "ml_score": ml_score,
            "local_reasoning": parsed.reasoning,
            "local_recommendation": parsed.reasoning[:100] if parsed.reasoning else "",
            "features": features,
        }

    async def _get_online_insights(
        self,
        ticker: str,
        local_result: dict[str, Any],
        scoring_date: date,
        stock_data_days: int,
    ) -> dict[str, Any]:
        """Get insights from online models about market and industry."""
        # Build prompt for online models (focus on external info)
        prompt = self._build_online_prompt(ticker, local_result)

        # Query all online models in parallel
        tasks = []
        for model_name, provider in self.online_llms.items():
            tasks.append(self._query_online_model(model_name, provider, prompt))

        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Aggregate insights
        insights = {}
        for idx, model_name in enumerate(self.online_llms.keys()):
            result = results[idx]
            if isinstance(result, Exception):
                self.logger.error(f"{model_name} failed: {result}")
                insights[model_name] = {"error": str(result)}
            else:
                insights[model_name] = result

        # Calculate online consensus score
        online_scores = [
            r.get("score", 0) for r in insights.values() if "score" in r
        ]
        online_avg = sum(online_scores) / len(online_scores) if online_scores else 0

        return {
            "model_insights": insights,
            "online_avg_score": online_avg,
            "consensus": self._analyze_consensus(insights),
        }

    async def _query_online_model(
        self,
        model_name: str,
        provider: LLMProvider,
        prompt: str,
    ) -> dict[str, Any]:
        """Query a single online model."""
        try:
            response = await provider.score_stock(prompt, temperature=0.3)

            parsed = self.result_parser.parse_llm_response(
                raw_response=response,
                ticker="",
                model_used=model_name,
                request_id=None,
                response_time_ms=0,
            )

            return {
                "score": parsed.score,
                "reasoning": parsed.reasoning,
            }
        except Exception as e:
            raise

    async def _get_rag_context(self, query: str) -> str:
        """Get relevant context from RAG."""
        if not self.vector_store:
            return ""

        try:
            results = self.vector_store.search(query, top_k=3)
            context = "\n\n".join([r["content"] for r in results])
            return context
        except Exception as e:
            self.logger.error(f"RAG query failed: {e}")
            return ""

    def _build_local_prompt(
        self,
        ticker: str,
        stock_data: list,
        features: dict | None,
        rag_context: str,
    ) -> str:
        """Build prompt for local model with RAG context."""
        prompt = f"""你是一位专业的股票分析师。请基于内部知识和技术分析评估股票 {ticker}。

{'内部知识库参考：' + chr(10) + rag_context + chr(10) if rag_context else ''}

最近价格数据：
"""
        for data in list(reversed(stock_data))[:10]:
            prompt += f"{data.date}: 收盘={data.close}, 成交量={data.volume}\n"

        if features:
            prompt += f"\n技术指标:\n"
            for key, value in list(features.items())[:10]:
                if value is not None:
                    prompt += f"  {key}: {value}\n"

        prompt += """
请从以下角度分析:
1. 技术面分析 (基于价格和指标)
2. 内部知识匹配度 (是否符合成功模式)
3. 风险评估

输出格式:
评分: [0-100]
理由: [简明分析，200字内]
"""
        return prompt

    def _build_online_prompt(self, ticker: str, local_result: dict) -> str:
        """Build prompt for online models (focus on external info)."""
        prompt = f"""你是一位市场分析专家。股票 {ticker} 已通过初步筛选，请提供外部视角的分析。

初步评分: {local_result.get('local_score', 0):.1f}/100

请提供:
1. 市场情绪和趋势分析
2. 行业前景评估
3. 潜在风险提示
4. 是否有重大新闻或事件

注意:
- 不需要重复技术分析
- 重点关注宏观和行业层面
- 提供独特的市场洞察

输出格式:
评分: [0-100]
市场洞察: [简明分析，200字内]
"""
        return prompt

    def _calculate_final_score(
        self,
        local_result: dict,
        online_insights: dict | None,
    ) -> float:
        """Calculate final score combining local and online."""
        local_score = local_result.get("local_score", 0)

        if not online_insights or not online_insights.get("online_avg_score"):
            # No online insights, use local score only
            return local_score

        online_score = online_insights.get("online_avg_score", 0)

        # Weight: 70% local (internal knowledge + tech) + 30% online (market)
        final_score = local_score * 0.7 + online_score * 0.3

        return final_score

    def _generate_recommendation(
        self,
        local_result: dict,
        online_insights: dict | None,
    ) -> str:
        """Generate final recommendation."""
        final_score = self._calculate_final_score(local_result, online_insights)

        # Base recommendation on score
        if final_score >= 75:
            base = "强烈推荐"
        elif final_score >= 60:
            base = "推荐"
        elif final_score >= 50:
            base = "中性"
        elif final_score >= 40:
            base = "谨慎"
        else:
            base = "不推荐"

        # Add context
        if online_insights and online_insights.get("consensus"):
            consensus = online_insights["consensus"]
            if consensus == "bullish":
                base += " - 市场看好"
            elif consensus == "bearish":
                base += " - 市场谨慎"

        return base

    def _analyze_consensus(self, insights: dict) -> str:
        """Analyze consensus from multiple online models."""
        scores = [r.get("score", 0) for r in insights.values() if "score" in r]

        if not scores:
            return "unknown"

        avg = sum(scores) / len(scores)

        if avg >= 65:
            return "bullish"
        elif avg >= 45:
            return "neutral"
        else:
            return "bearish"
