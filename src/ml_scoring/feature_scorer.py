"""Machine learning-based feature scoring for stocks."""

import numpy as np
from datetime import date
from typing import Any

from src.data_access.strategy_data import StrategyDataService
from src.llm_providers.base import LLMProvider
from src.utils.logging import LoggerMixin


class MLFeatureScorer(LoggerMixin):
    """ML-based scoring using stock factor features and LLM capabilities."""

    def __init__(
        self,
        strategy_data_service: StrategyDataService,
        llm_provider: LLMProvider | None = None,
    ):
        """
        Initialize ML feature scorer.

        Args:
            strategy_data_service: Strategy data access service
            llm_provider: Optional LLM provider for advanced analysis
        """
        self.strategy_data_service = strategy_data_service
        self.llm_provider = llm_provider
        self.logger.info("Initialized MLFeatureScorer")

        # Define feature importance weights (can be learned from data)
        self.feature_weights = self._initialize_feature_weights()

    def _initialize_feature_weights(self) -> dict[str, float]:
        """
        Initialize feature importance weights.

        These weights represent the relative importance of different features
        in stock analysis. In a production system, these could be learned
        from historical data using machine learning.
        """
        return {
            # Price momentum features
            "momentum_5d": 0.08,
            "momentum_10d": 0.10,
            "momentum_20d": 0.10,

            # Volatility features
            "volatility_20d": 0.06,
            "atr": 0.05,

            # Volume features
            "volume_ratio": 0.08,
            "turnover_rate": 0.07,

            # Technical indicators
            "rsi": 0.08,
            "macd": 0.08,
            "kdj_k": 0.05,
            "kdj_d": 0.05,

            # Moving average features
            "ma5_ma10_cross": 0.06,
            "ma10_ma20_cross": 0.06,
            "price_ma20_ratio": 0.08,
        }

    async def score_by_features(
        self,
        ticker: str,
        target_date: date | None = None,
    ) -> dict[str, Any]:
        """
        Score a stock based on its factor features.

        Args:
            ticker: Stock ticker symbol
            target_date: Target date (default: today)

        Returns:
            Dictionary with feature-based score and analysis
        """
        if target_date is None:
            target_date = date.today()

        # Fetch factor features
        features = await self.strategy_data_service.get_stock_factor_features(
            ticker, target_date
        )

        if not features:
            return {
                "score": 50.0,
                "confidence": 0.0,
                "error": "No factor features available",
            }

        # Calculate individual feature scores
        feature_scores = self._calculate_feature_scores(features)

        # Calculate weighted overall score
        overall_score = self._calculate_weighted_score(feature_scores)

        # Calculate confidence based on feature availability
        confidence = self._calculate_confidence(features, feature_scores)

        # Generate interpretation
        interpretation = self._interpret_score(overall_score, feature_scores)

        result = {
            "score": round(overall_score, 2),
            "confidence": round(confidence, 2),
            "feature_scores": feature_scores,
            "interpretation": interpretation,
            "top_positive_features": self._get_top_features(feature_scores, n=5, positive=True),
            "top_negative_features": self._get_top_features(feature_scores, n=5, positive=False),
        }

        self.logger.info(
            f"Feature-based score for {ticker}: {overall_score:.2f} "
            f"(confidence: {confidence:.2f})"
        )

        return result

    def _calculate_feature_scores(self, features: dict) -> dict[str, float]:
        """
        Calculate individual feature scores.

        Each feature is scored on a 0-100 scale based on its value
        and its implications for stock performance.
        """
        scores = {}

        # Momentum scores (higher is better)
        for period in [5, 10, 20]:
            key = f"momentum_{period}d"
            if key in features and features[key] is not None:
                momentum = features[key]
                # Score based on momentum strength
                if momentum > 10:
                    scores[key] = 90
                elif momentum > 5:
                    scores[key] = 75
                elif momentum > 2:
                    scores[key] = 60
                elif momentum > 0:
                    scores[key] = 50
                elif momentum > -2:
                    scores[key] = 40
                elif momentum > -5:
                    scores[key] = 25
                else:
                    scores[key] = 10

        # RSI score (30-70 is ideal, extremes are risky)
        if "rsi" in features and features["rsi"] is not None:
            rsi = features["rsi"]
            if 40 <= rsi <= 60:
                scores["rsi"] = 90
            elif 30 <= rsi <= 70:
                scores["rsi"] = 75
            elif rsi < 30:
                scores["rsi"] = 50  # Oversold - could bounce
            else:  # rsi > 70
                scores["rsi"] = 40  # Overbought - risky

        # Volume ratio (higher is better, shows interest)
        if "volume_ratio" in features and features["volume_ratio"] is not None:
            volume_ratio = features["volume_ratio"]
            if volume_ratio > 3:
                scores["volume_ratio"] = 90
            elif volume_ratio > 2:
                scores["volume_ratio"] = 75
            elif volume_ratio > 1.5:
                scores["volume_ratio"] = 60
            elif volume_ratio > 1:
                scores["volume_ratio"] = 50
            else:
                scores["volume_ratio"] = 30

        # Turnover rate
        if "turnover_rate" in features and features["turnover_rate"] is not None:
            turnover = features["turnover_rate"]
            if 3 <= turnover <= 10:
                scores["turnover_rate"] = 80
            elif 1 <= turnover <= 15:
                scores["turnover_rate"] = 65
            elif turnover < 1:
                scores["turnover_rate"] = 40  # Too low liquidity
            else:
                scores["turnover_rate"] = 50  # Too high - risky

        # Volatility (moderate is better)
        if "volatility_20d" in features and features["volatility_20d"] is not None:
            volatility = features["volatility_20d"]
            if 0.5 <= volatility <= 2:
                scores["volatility_20d"] = 80
            elif 2 <= volatility <= 3:
                scores["volatility_20d"] = 60
            elif volatility < 0.5:
                scores["volatility_20d"] = 50  # Too stable
            else:
                scores["volatility_20d"] = 30  # Too volatile

        # MACD
        if "macd" in features and features["macd"] is not None:
            macd = features["macd"]
            if macd > 0:
                scores["macd"] = 70 + min(30, abs(macd) * 10)
            else:
                scores["macd"] = 50 - min(40, abs(macd) * 10)

        # KDJ indicators
        if "kdj_k" in features and features["kdj_k"] is not None:
            kdj_k = features["kdj_k"]
            if 20 <= kdj_k <= 80:
                scores["kdj_k"] = 70
            elif kdj_k < 20:
                scores["kdj_k"] = 60  # Oversold
            else:
                scores["kdj_k"] = 40  # Overbought

        # MA crosses (boolean features)
        if "ma5_ma10_cross" in features and features["ma5_ma10_cross"]:
            scores["ma5_ma10_cross"] = 85 if features["ma5_ma10_cross"] > 0 else 30

        if "ma10_ma20_cross" in features and features["ma10_ma20_cross"]:
            scores["ma10_ma20_cross"] = 85 if features["ma10_ma20_cross"] > 0 else 30

        # Price to MA20 ratio
        if "price_ma20_ratio" in features and features["price_ma20_ratio"] is not None:
            ratio = features["price_ma20_ratio"]
            if 1.0 <= ratio <= 1.1:
                scores["price_ma20_ratio"] = 85
            elif 0.95 <= ratio <= 1.15:
                scores["price_ma20_ratio"] = 70
            elif ratio < 0.9:
                scores["price_ma20_ratio"] = 40
            else:
                scores["price_ma20_ratio"] = 50

        return scores

    def _calculate_weighted_score(self, feature_scores: dict[str, float]) -> float:
        """Calculate weighted average score based on feature importance."""
        if not feature_scores:
            return 50.0

        weighted_sum = 0.0
        total_weight = 0.0

        for feature, score in feature_scores.items():
            weight = self.feature_weights.get(feature, 0.05)  # Default weight
            weighted_sum += score * weight
            total_weight += weight

        if total_weight == 0:
            return 50.0

        return weighted_sum / total_weight

    def _calculate_confidence(
        self, features: dict, feature_scores: dict[str, float]
    ) -> float:
        """
        Calculate confidence level based on feature availability and consistency.

        Higher confidence when:
        - More features are available
        - Feature scores are consistent (not contradictory)
        """
        # Feature availability score (0-50)
        total_expected_features = len(self.feature_weights)
        available_features = len(feature_scores)
        availability_score = (available_features / total_expected_features) * 50

        # Feature consistency score (0-50)
        if len(feature_scores) > 1:
            scores_array = np.array(list(feature_scores.values()))
            std_dev = np.std(scores_array)
            # Lower std_dev means more consistent -> higher confidence
            consistency_score = max(0, 50 - std_dev * 0.5)
        else:
            consistency_score = 25  # Neutral

        confidence = availability_score + consistency_score
        return min(100, confidence)

    def _interpret_score(self, overall_score: float, feature_scores: dict) -> str:
        """Generate interpretation of the score."""
        if overall_score >= 75:
            return "强烈推荐 - 多项技术指标表现优异"
        elif overall_score >= 60:
            return "推荐 - 技术面整体向好"
        elif overall_score >= 50:
            return "中性 - 技术指标表现平平"
        elif overall_score >= 40:
            return "谨慎 - 部分技术指标偏弱"
        else:
            return "不推荐 - 技术面整体较弱"

    def _get_top_features(
        self, feature_scores: dict[str, float], n: int, positive: bool
    ) -> list[tuple[str, float]]:
        """Get top N positive or negative features."""
        sorted_features = sorted(
            feature_scores.items(), key=lambda x: x[1], reverse=positive
        )
        return sorted_features[:n]

    async def score_with_llm_enhancement(
        self,
        ticker: str,
        target_date: date | None = None,
    ) -> dict[str, Any]:
        """
        Score with LLM enhancement for deeper feature interpretation.

        The LLM can identify complex patterns and relationships between features
        that simple weighted scoring might miss.
        """
        # Get basic feature score
        basic_result = await self.score_by_features(ticker, target_date)

        if not self.llm_provider:
            basic_result["llm_enhancement"] = False
            return basic_result

        # Get features for LLM analysis
        features = await self.strategy_data_service.get_stock_factor_features(
            ticker, target_date or date.today()
        )

        if not features:
            basic_result["llm_enhancement"] = False
            return basic_result

        # Build prompt for LLM
        prompt = self._build_llm_feature_prompt(ticker, features, basic_result)

        try:
            # Get LLM analysis
            llm_response = await self.llm_provider.score_stock(prompt, temperature=0.3)

            # Parse LLM insights
            basic_result["llm_insights"] = llm_response
            basic_result["llm_enhancement"] = True

            self.logger.info(f"LLM-enhanced scoring completed for {ticker}")

        except Exception as e:
            self.logger.error(f"LLM enhancement failed: {e}")
            basic_result["llm_enhancement"] = False

        return basic_result

    def _build_llm_feature_prompt(
        self, ticker: str, features: dict, basic_result: dict
    ) -> str:
        """Build prompt for LLM feature analysis."""
        prompt = f"""你是一位专业的量化分析师。请分析以下股票的技术特征：

股票代码: {ticker}
基础评分: {basic_result['score']:.2f}/100

技术特征数据:
"""
        # Add key features
        for key, value in features.items():
            if value is not None and not key.startswith('_'):
                prompt += f"- {key}: {value}\n"

        prompt += f"""

基于特征的评分结果:
{basic_result['interpretation']}

请分析:
1. 这些技术特征之间是否存在重要的相互关系或模式?
2. 是否有被基础评分忽略的重要信号?
3. 综合考虑所有特征,你是否同意基础评分?如果不同意,原因是什么?

请提供简明的分析(200字以内)。
"""
        return prompt
