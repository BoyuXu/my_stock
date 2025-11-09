"""Pattern similarity analyzer for comparing stock patterns with perfect cases."""

import numpy as np
from datetime import date
from typing import Any

from src.data_access.stock_data import StockDataService
from src.data_access.strategy_data import StrategyDataService
from src.models.stock import StockData
from src.utils.logging import LoggerMixin


class PatternSimilarityAnalyzer(LoggerMixin):
    """Analyze similarity between current stock pattern and perfect historical cases."""

    def __init__(
        self,
        stock_data_service: StockDataService,
        strategy_data_service: StrategyDataService,
    ):
        """
        Initialize pattern similarity analyzer.

        Args:
            stock_data_service: Stock data access service
            strategy_data_service: Strategy data access service
        """
        self.stock_data_service = stock_data_service
        self.strategy_data_service = strategy_data_service
        self.logger.info("Initialized PatternSimilarityAnalyzer")

    async def calculate_similarity_score(
        self,
        ticker: str,
        perfect_case_ticker: str,
        perfect_case_date: date,
        days: int = 30,
    ) -> dict[str, Any]:
        """
        Calculate similarity score between current stock and a perfect case.

        Args:
            ticker: Current stock ticker
            perfect_case_ticker: Perfect case stock ticker
            perfect_case_date: Date of the perfect case
            days: Number of days to compare

        Returns:
            Dictionary with similarity score and detailed metrics
        """
        # Fetch current stock data
        current_data = await self.stock_data_service.get_stock_data(ticker, days=days)

        # Fetch perfect case data
        perfect_case_data = await self.stock_data_service.get_stock_data(
            perfect_case_ticker,
            days=days,
            end_date=perfect_case_date,
        )

        if len(current_data) < days or len(perfect_case_data) < days:
            self.logger.warning(
                f"Insufficient data: current={len(current_data)}, perfect={len(perfect_case_data)}"
            )
            return {
                "overall_similarity": 0.0,
                "error": "Insufficient historical data",
            }

        # Calculate various similarity metrics
        price_similarity = self._calculate_price_pattern_similarity(current_data, perfect_case_data)
        volume_similarity = self._calculate_volume_pattern_similarity(current_data, perfect_case_data)
        trend_similarity = self._calculate_trend_similarity(current_data, perfect_case_data)
        volatility_similarity = self._calculate_volatility_similarity(current_data, perfect_case_data)
        technical_similarity = self._calculate_technical_indicator_similarity(
            current_data, perfect_case_data
        )

        # Weighted overall similarity (adjustable weights)
        weights = {
            "price": 0.30,
            "volume": 0.15,
            "trend": 0.25,
            "volatility": 0.15,
            "technical": 0.15,
        }

        overall_similarity = (
            price_similarity * weights["price"]
            + volume_similarity * weights["volume"]
            + trend_similarity * weights["trend"]
            + volatility_similarity * weights["volatility"]
            + technical_similarity * weights["technical"]
        )

        result = {
            "overall_similarity": round(overall_similarity, 2),
            "price_pattern_similarity": round(price_similarity, 2),
            "volume_pattern_similarity": round(volume_similarity, 2),
            "trend_similarity": round(trend_similarity, 2),
            "volatility_similarity": round(volatility_similarity, 2),
            "technical_indicator_similarity": round(technical_similarity, 2),
            "comparison_days": days,
            "interpretation": self._interpret_similarity(overall_similarity),
        }

        self.logger.info(
            f"Similarity analysis: {ticker} vs {perfect_case_ticker} = {overall_similarity:.2f}%"
        )

        return result

    def _calculate_price_pattern_similarity(
        self, current: list[StockData], perfect: list[StockData]
    ) -> float:
        """
        Calculate price pattern similarity using normalized price sequences.

        Uses Dynamic Time Warping (DTW) distance to compare price patterns.
        """
        # Normalize prices to percentage changes from first day
        current_prices = np.array([float(d.close) for d in reversed(current)])
        perfect_prices = np.array([float(d.close) for d in reversed(perfect)])

        # Normalize to 0-100 scale
        current_normalized = self._normalize_sequence(current_prices)
        perfect_normalized = self._normalize_sequence(perfect_prices)

        # Calculate similarity using correlation
        correlation = np.corrcoef(current_normalized, perfect_normalized)[0, 1]

        # Convert correlation to similarity percentage (0-100)
        similarity = max(0, correlation * 100)

        return similarity

    def _calculate_volume_pattern_similarity(
        self, current: list[StockData], perfect: list[StockData]
    ) -> float:
        """Calculate volume pattern similarity."""
        current_volumes = np.array([float(d.volume) for d in reversed(current)])
        perfect_volumes = np.array([float(d.volume) for d in reversed(perfect)])

        # Normalize volumes
        current_normalized = self._normalize_sequence(current_volumes)
        perfect_normalized = self._normalize_sequence(perfect_volumes)

        # Calculate correlation
        if np.std(current_normalized) == 0 or np.std(perfect_normalized) == 0:
            return 50.0  # Neutral score if no variation

        correlation = np.corrcoef(current_normalized, perfect_normalized)[0, 1]
        similarity = max(0, correlation * 100)

        return similarity

    def _calculate_trend_similarity(
        self, current: list[StockData], perfect: list[StockData]
    ) -> float:
        """Calculate trend direction similarity."""
        # Calculate linear regression slopes
        current_prices = np.array([float(d.close) for d in reversed(current)])
        perfect_prices = np.array([float(d.close) for d in reversed(perfect)])

        x = np.arange(len(current_prices))

        # Current trend
        current_slope = np.polyfit(x, current_prices, 1)[0]
        current_trend_pct = (current_slope / current_prices[0]) * 100

        # Perfect case trend
        perfect_slope = np.polyfit(x, perfect_prices, 1)[0]
        perfect_trend_pct = (perfect_slope / perfect_prices[0]) * 100

        # Calculate similarity based on trend direction and magnitude
        if (current_trend_pct > 0 and perfect_trend_pct > 0) or \
           (current_trend_pct < 0 and perfect_trend_pct < 0):
            # Same direction - compare magnitude
            ratio = min(abs(current_trend_pct), abs(perfect_trend_pct)) / \
                    max(abs(current_trend_pct), abs(perfect_trend_pct))
            similarity = 50 + (ratio * 50)  # 50-100 range
        else:
            # Opposite direction
            similarity = 50 - min(50, abs(current_trend_pct - perfect_trend_pct) * 2)

        return max(0, similarity)

    def _calculate_volatility_similarity(
        self, current: list[StockData], perfect: list[StockData]
    ) -> float:
        """Calculate volatility similarity."""
        # Calculate daily returns
        current_prices = np.array([float(d.close) for d in reversed(current)])
        perfect_prices = np.array([float(d.close) for d in reversed(perfect)])

        current_returns = np.diff(current_prices) / current_prices[:-1]
        perfect_returns = np.diff(perfect_prices) / perfect_prices[:-1]

        # Calculate volatility (standard deviation of returns)
        current_volatility = np.std(current_returns)
        perfect_volatility = np.std(perfect_returns)

        # Similarity based on volatility ratio
        if perfect_volatility == 0:
            return 50.0

        ratio = min(current_volatility, perfect_volatility) / \
                max(current_volatility, perfect_volatility)

        similarity = ratio * 100

        return similarity

    def _calculate_technical_indicator_similarity(
        self, current: list[StockData], perfect: list[StockData]
    ) -> float:
        """Calculate technical indicator similarity (MA, RSI)."""
        scores = []

        # MA 20 similarity
        if current[0].ma_20 and perfect[0].ma_20:
            current_ma20_ratio = float(current[0].close) / float(current[0].ma_20)
            perfect_ma20_ratio = float(perfect[0].close) / float(perfect[0].ma_20)

            ma20_similarity = 100 - min(100, abs(current_ma20_ratio - perfect_ma20_ratio) * 100)
            scores.append(ma20_similarity)

        # RSI similarity
        if current[0].rsi and perfect[0].rsi:
            rsi_diff = abs(current[0].rsi - perfect[0].rsi)
            rsi_similarity = 100 - rsi_diff  # RSI is 0-100
            scores.append(rsi_similarity)

        if not scores:
            return 50.0  # Neutral if no indicators available

        return sum(scores) / len(scores)

    def _normalize_sequence(self, seq: np.ndarray) -> np.ndarray:
        """Normalize sequence to 0-100 scale."""
        min_val = np.min(seq)
        max_val = np.max(seq)

        if max_val == min_val:
            return np.ones_like(seq) * 50

        normalized = ((seq - min_val) / (max_val - min_val)) * 100
        return normalized

    def _interpret_similarity(self, score: float) -> str:
        """Interpret similarity score."""
        if score >= 85:
            return "极高相似度 - 图形几乎完全匹配"
        elif score >= 70:
            return "高相似度 - 图形模式高度相似"
        elif score >= 55:
            return "中等相似度 - 图形有一定相似性"
        elif score >= 40:
            return "低相似度 - 图形差异较大"
        else:
            return "极低相似度 - 图形完全不同"

    async def compare_with_multiple_perfect_cases(
        self,
        ticker: str,
        perfect_cases: list[tuple[str, date]],
        days: int = 30,
    ) -> list[dict[str, Any]]:
        """
        Compare current stock with multiple perfect cases.

        Args:
            ticker: Current stock ticker
            perfect_cases: List of (ticker, date) tuples for perfect cases
            days: Number of days to compare

        Returns:
            List of similarity results, sorted by similarity score
        """
        results = []

        for perfect_ticker, perfect_date in perfect_cases:
            try:
                similarity = await self.calculate_similarity_score(
                    ticker=ticker,
                    perfect_case_ticker=perfect_ticker,
                    perfect_case_date=perfect_date,
                    days=days,
                )
                similarity["perfect_case_ticker"] = perfect_ticker
                similarity["perfect_case_date"] = perfect_date
                results.append(similarity)
            except Exception as e:
                self.logger.error(
                    f"Failed to compare with {perfect_ticker} on {perfect_date}: {e}"
                )

        # Sort by overall similarity descending
        results.sort(key=lambda x: x.get("overall_similarity", 0), reverse=True)

        return results
