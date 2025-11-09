"""Multi-model ensemble service for comparing and combining LLM predictions."""

import asyncio
from datetime import date
from typing import Any
from uuid import UUID

from src.data_access.stock_data import StockDataService
from src.data_access.strategy_data import StrategyDataService
from src.llm_providers.base import LLMProvider
from src.ml_scoring.feature_scorer import MLFeatureScorer
from src.similarity.pattern_similarity import PatternSimilarityAnalyzer
from src.scoring.prompt_builder import PromptBuilder
from src.scoring.result_parser import ResultParser
from src.utils.logging import LoggerMixin


class MultiModelEnsemble(LoggerMixin):
    """Ensemble service for combining predictions from multiple LLM models."""

    def __init__(
        self,
        llm_providers: dict[str, LLMProvider],
        stock_data_service: StockDataService,
        strategy_data_service: StrategyDataService,
        ml_feature_scorer: MLFeatureScorer,
        pattern_similarity_analyzer: PatternSimilarityAnalyzer,
        prompt_builder: PromptBuilder,
    ):
        """
        Initialize multi-model ensemble.

        Args:
            llm_providers: Dictionary of model_name -> LLMProvider
            stock_data_service: Stock data access service
            strategy_data_service: Strategy data access service
            ml_feature_scorer: ML feature scorer
            pattern_similarity_analyzer: Pattern similarity analyzer
            prompt_builder: Prompt builder for LLM queries
        """
        self.llm_providers = llm_providers
        self.stock_data_service = stock_data_service
        self.strategy_data_service = strategy_data_service
        self.ml_feature_scorer = ml_feature_scorer
        self.pattern_similarity_analyzer = pattern_similarity_analyzer
        self.prompt_builder = prompt_builder
        self.result_parser = ResultParser()

        self.logger.info(
            f"Initialized MultiModelEnsemble with {len(llm_providers)} LLM providers"
        )

    async def analyze_with_all_models(
        self,
        ticker: str,
        strategy_name: str | None = None,
        perfect_case_ticker: str | None = None,
        perfect_case_date: date | None = None,
        target_date: date | None = None,
        stock_data_days: int = 30,
    ) -> dict[str, Any]:
        """
        Analyze a stock with all available models and scoring methods.

        Args:
            ticker: Stock ticker symbol
            strategy_name: Strategy name (if from selection results)
            perfect_case_ticker: Perfect case ticker for similarity analysis
            perfect_case_date: Perfect case date
            target_date: Target date for analysis
            stock_data_days: Days of historical data

        Returns:
            Comprehensive analysis with all model results
        """
        if target_date is None:
            target_date = date.today()

        self.logger.info(f"Starting comprehensive analysis for {ticker}")

        # Fetch stock data
        stock_data = await self.stock_data_service.get_stock_data(
            ticker, days=stock_data_days
        )

        # Fetch basic data and features
        basic_data = await self.strategy_data_service.get_stock_basic_data(
            ticker, target_date
        )
        features = await self.strategy_data_service.get_stock_factor_features(
            ticker, target_date
        )

        # Run all analyses in parallel
        tasks = []

        # 1. LLM-based scoring with all models
        for model_name, provider in self.llm_providers.items():
            tasks.append(
                self._score_with_llm(
                    model_name, provider, ticker, stock_data
                )
            )

        # 2. ML feature-based scoring
        tasks.append(self.ml_feature_scorer.score_by_features(ticker, target_date))

        # 3. Pattern similarity analysis (if perfect case provided)
        if perfect_case_ticker and perfect_case_date:
            tasks.append(
                self.pattern_similarity_analyzer.calculate_similarity_score(
                    ticker, perfect_case_ticker, perfect_case_date, stock_data_days
                )
            )

        # Execute all analyses
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Parse results
        llm_results = {}
        ml_score = None
        similarity_result = None

        idx = 0
        for model_name in self.llm_providers.keys():
            result = results[idx]
            if isinstance(result, Exception):
                self.logger.error(f"{model_name} failed: {result}")
                llm_results[model_name] = {"error": str(result)}
            else:
                llm_results[model_name] = result
            idx += 1

        ml_score = results[idx]
        idx += 1

        if perfect_case_ticker and perfect_case_date:
            similarity_result = results[idx]

        # Calculate ensemble score
        ensemble_score = self._calculate_ensemble_score(
            llm_results, ml_score, similarity_result
        )

        # Generate comprehensive report
        report = {
            "ticker": ticker,
            "analysis_date": target_date,
            "strategy_name": strategy_name,
            "ensemble_score": ensemble_score,
            "llm_results": llm_results,
            "ml_feature_score": ml_score,
            "pattern_similarity": similarity_result,
            "basic_data": basic_data,
            "feature_count": len(features) if features else 0,
            "recommendation": self._generate_recommendation(ensemble_score),
            "model_agreement": self._calculate_model_agreement(llm_results),
        }

        self.logger.info(
            f"Comprehensive analysis complete for {ticker}: "
            f"ensemble_score={ensemble_score['overall_score']:.2f}"
        )

        return report

    async def _score_with_llm(
        self,
        model_name: str,
        provider: LLMProvider,
        ticker: str,
        stock_data: list,
    ) -> dict[str, Any]:
        """Score stock with a single LLM provider."""
        try:
            # Build simple prompt
            prompt = self._build_simple_prompt(ticker, stock_data)

            # Get LLM response
            raw_response = await provider.score_stock(prompt, temperature=0.7)

            # Parse response
            parsed = self.result_parser.parse_llm_response(
                raw_response=raw_response,
                ticker=ticker,
                model_used=model_name,
                request_id=UUID(int=0),  # Dummy UUID
                response_time_ms=0,
            )

            return {
                "score": parsed.score,
                "reasoning": parsed.reasoning,
                "confidence": parsed.confidence if hasattr(parsed, 'confidence') else 0.5,
            }

        except Exception as e:
            self.logger.error(f"LLM scoring failed for {model_name}: {e}")
            raise

    def _build_simple_prompt(self, ticker: str, stock_data: list) -> str:
        """Build a simple prompt for LLM scoring."""
        prompt = f"""请分析股票 {ticker} 的投资价值。

最近{len(stock_data)}天的价格数据:
"""
        for i, data in enumerate(reversed(list(stock_data)[:10])):  # Last 10 days
            prompt += f"{data.date}: 开盘={data.open}, 最高={data.high}, 最低={data.low}, 收盘={data.close}, 成交量={data.volume}\n"

        prompt += """

请提供:
1. 评分 (0-100分)
2. 分析理由 (简明扼要，200字以内)

格式:
评分: XX
理由: ...
"""
        return prompt

    def _calculate_ensemble_score(
        self,
        llm_results: dict[str, dict],
        ml_score: dict,
        similarity_result: dict | None,
    ) -> dict[str, Any]:
        """
        Calculate ensemble score from all model results.

        Uses weighted average with configurable weights.
        """
        scores = []
        weights = []

        # LLM scores (equal weight for each model)
        llm_weight_per_model = 0.4 / len(llm_results) if llm_results else 0
        for model_name, result in llm_results.items():
            if "error" not in result and "score" in result:
                scores.append(result["score"])
                weights.append(llm_weight_per_model)

        # ML feature score
        if ml_score and "score" in ml_score and "error" not in ml_score:
            scores.append(ml_score["score"])
            weights.append(0.4)

        # Similarity score (if available)
        if similarity_result and "overall_similarity" in similarity_result:
            scores.append(similarity_result["overall_similarity"])
            weights.append(0.2)

        # Calculate weighted average
        if not scores:
            overall_score = 50.0
            confidence = 0.0
        else:
            total_weight = sum(weights)
            if total_weight > 0:
                overall_score = sum(s * w for s, w in zip(scores, weights)) / total_weight
            else:
                overall_score = sum(scores) / len(scores)

            # Confidence based on number of successful analyses
            confidence = len(scores) / (len(llm_results) + 2) * 100  # +2 for ML and similarity

        return {
            "overall_score": round(overall_score, 2),
            "confidence": round(confidence, 2),
            "component_scores": {
                "llm_average": round(sum([r["score"] for r in llm_results.values() if "score" in r]) / len([r for r in llm_results.values() if "score" in r]), 2) if any("score" in r for r in llm_results.values()) else None,
                "ml_score": ml_score.get("score") if ml_score else None,
                "similarity_score": similarity_result.get("overall_similarity") if similarity_result else None,
            },
            "weights_used": {
                "llm_models": 0.4,
                "ml_features": 0.4,
                "pattern_similarity": 0.2,
            },
        }

    def _calculate_model_agreement(self, llm_results: dict[str, dict]) -> dict[str, Any]:
        """Calculate agreement level between different LLM models."""
        scores = [r["score"] for r in llm_results.values() if "score" in r]

        if len(scores) < 2:
            return {
                "agreement_level": "insufficient_data",
                "variance": 0,
                "score_range": 0,
            }

        import numpy as np

        variance = float(np.var(scores))
        std_dev = float(np.std(scores))
        score_range = max(scores) - min(scores)

        if std_dev < 5:
            agreement_level = "high"
        elif std_dev < 15:
            agreement_level = "medium"
        else:
            agreement_level = "low"

        return {
            "agreement_level": agreement_level,
            "variance": round(variance, 2),
            "std_dev": round(std_dev, 2),
            "score_range": round(score_range, 2),
            "interpretation": self._interpret_agreement(agreement_level, score_range),
        }

    def _interpret_agreement(self, level: str, score_range: float) -> str:
        """Interpret model agreement."""
        if level == "high":
            return "各模型评分高度一致，结果可靠性高"
        elif level == "medium":
            return f"各模型评分存在一定分歧(分差{score_range:.1f}分)，建议综合参考"
        else:
            return f"各模型评分分歧较大(分差{score_range:.1f}分)，建议谨慎决策"

    def _generate_recommendation(self, ensemble_score: dict) -> str:
        """Generate investment recommendation based on ensemble score."""
        score = ensemble_score["overall_score"]
        confidence = ensemble_score["confidence"]

        if confidence < 40:
            return f"数据不足，暂无明确建议 (置信度: {confidence:.0f}%)"

        if score >= 75:
            return f"强烈推荐 - 多维度分析结果优异 (评分: {score:.1f}, 置信度: {confidence:.0f}%)"
        elif score >= 60:
            return f"推荐 - 综合表现良好 (评分: {score:.1f}, 置信度: {confidence:.0f}%)"
        elif score >= 50:
            return f"中性 - 可持续观察 (评分: {score:.1f}, 置信度: {confidence:.0f}%)"
        elif score >= 40:
            return f"谨慎 - 存在一定风险 (评分: {score:.1f}, 置信度: {confidence:.0f}%)"
        else:
            return f"不推荐 - 综合表现较弱 (评分: {score:.1f}, 置信度: {confidence:.0f}%)"

    async def batch_analyze_strategy_results(
        self,
        strategy_name: str,
        target_date: date | None = None,
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        """
        Batch analyze all stocks from a strategy's selection results.

        Args:
            strategy_name: Strategy name
            target_date: Target date
            limit: Maximum number of stocks to analyze

        Returns:
            List of analysis results, sorted by ensemble score
        """
        if target_date is None:
            target_date = date.today()

        # Get tickers from strategy
        tickers = await self.strategy_data_service.get_tickers_by_strategy(
            strategy_name, target_date, limit
        )

        self.logger.info(
            f"Batch analyzing {len(tickers)} stocks from strategy '{strategy_name}'"
        )

        # Analyze each ticker
        tasks = [
            self.analyze_with_all_models(
                ticker=ticker,
                strategy_name=strategy_name,
                target_date=target_date,
            )
            for ticker in tickers
        ]

        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Filter out errors and sort by score
        valid_results = []
        for result in results:
            if isinstance(result, Exception):
                self.logger.error(f"Analysis failed: {result}")
            else:
                valid_results.append(result)

        # Sort by ensemble score
        valid_results.sort(
            key=lambda x: x["ensemble_score"]["overall_score"], reverse=True
        )

        return valid_results
