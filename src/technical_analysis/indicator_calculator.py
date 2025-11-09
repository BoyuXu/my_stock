"""Calculate technical indicators from stock data."""

from typing import Dict, List

import numpy as np
import pandas as pd

from src.models.stock import StockData
from src.utils.logging import LoggerMixin


class IndicatorCalculator(LoggerMixin):
    """Calculate common technical indicators."""

    @staticmethod
    def calculate_all_indicators(stock_data: List[StockData]) -> Dict:
        """
        Calculate all technical indicators.

        Args:
            stock_data: List of StockData objects (sorted by date ascending)

        Returns:
            Dictionary containing:
            - ma20, ma60: Moving averages
            - current_price: Latest close price
            - price_vs_ma20, price_vs_ma60: Position relative to MAs
            - rsi: Relative Strength Index
            - macd: MACD indicators
            - trend: Overall trend direction
            - volume_analysis: Volume analysis
            - ma_series: Complete MA series for charting
        """
        # Convert to DataFrame
        df = pd.DataFrame(
            [
                {
                    "date": d.date,
                    "close": float(d.close),
                    "open": float(d.open),
                    "high": float(d.high),
                    "low": float(d.low),
                    "volume": int(d.volume),
                }
                for d in stock_data
            ]
        )

        # Sort by date
        df = df.sort_values("date")

        # Calculate Moving Averages
        df["ma5"] = df["close"].rolling(window=5, min_periods=1).mean()
        df["ma20"] = df["close"].rolling(window=20, min_periods=1).mean()
        df["ma60"] = df["close"].rolling(window=60, min_periods=1).mean()

        # Calculate RSI
        df["rsi"] = IndicatorCalculator._calculate_rsi(df["close"], period=14)

        # Calculate MACD
        macd_data = IndicatorCalculator._calculate_macd(df["close"])
        df["macd_dif"] = macd_data["dif"]
        df["macd_dea"] = macd_data["dea"]
        df["macd_hist"] = macd_data["histogram"]

        # Get latest values
        latest = df.iloc[-1]
        current_price = float(latest["close"])
        ma20 = float(latest["ma20"]) if not pd.isna(latest["ma20"]) else current_price
        ma60 = float(latest["ma60"]) if not pd.isna(latest["ma60"]) else current_price
        rsi = float(latest["rsi"]) if not pd.isna(latest["rsi"]) else 50.0

        # Determine trend
        trend = IndicatorCalculator._determine_trend(
            current_price, ma20, ma60, df["ma5"].iloc[-1], df["ma20"].iloc[-1]
        )

        # Volume analysis
        volume_analysis = IndicatorCalculator._analyze_volume(df)

        # MACD values
        macd_result = {
            "dif": round(float(latest["macd_dif"]), 4)
            if not pd.isna(latest["macd_dif"])
            else 0.0,
            "dea": round(float(latest["macd_dea"]), 4)
            if not pd.isna(latest["macd_dea"])
            else 0.0,
            "histogram": round(float(latest["macd_hist"]), 4)
            if not pd.isna(latest["macd_hist"])
            else 0.0,
        }

        # Golden Cross / Death Cross signals
        ma_signals = IndicatorCalculator._detect_ma_crosses(df)

        return {
            "current_price": round(current_price, 2),
            "ma5": round(float(df["ma5"].iloc[-1]), 2),
            "ma20": round(ma20, 2),
            "ma60": round(ma60, 2),
            "price_vs_ma20": "above" if current_price > ma20 else "below",
            "price_vs_ma60": "above" if current_price > ma60 else "below",
            "rsi": round(rsi, 2),
            "macd": macd_result,
            "trend": trend,
            "volume_analysis": volume_analysis,
            "ma_signals": ma_signals,
            "ma_series": {
                "ma5": df["ma5"].round(2).tolist(),
                "ma20": df["ma20"].round(2).tolist(),
                "ma60": df["ma60"].round(2).tolist(),
            },
        }

    @staticmethod
    def _calculate_rsi(prices: pd.Series, period: int = 14) -> pd.Series:
        """Calculate RSI indicator."""
        delta = prices.diff()

        gain = (delta.where(delta > 0, 0)).rolling(window=period, min_periods=1).mean()
        loss = (
            (-delta.where(delta < 0, 0)).rolling(window=period, min_periods=1).mean()
        )

        rs = gain / loss.replace(0, np.inf)
        rsi = 100 - (100 / (1 + rs))

        return rsi

    @staticmethod
    def _calculate_macd(
        prices: pd.Series, fast=12, slow=26, signal=9
    ) -> Dict[str, pd.Series]:
        """Calculate MACD indicator."""
        ema_fast = prices.ewm(span=fast, adjust=False).mean()
        ema_slow = prices.ewm(span=slow, adjust=False).mean()

        dif = ema_fast - ema_slow
        dea = dif.ewm(span=signal, adjust=False).mean()
        histogram = dif - dea

        return {"dif": dif, "dea": dea, "histogram": histogram}

    @staticmethod
    def _determine_trend(
        price: float, ma20: float, ma60: float, ma5: float, ma20_prev: float
    ) -> str:
        """
        Determine overall trend.

        Returns:
            'strong_uptrend': MA5 > MA20 > MA60, price > MA20
            'uptrend': price > MA20 > MA60
            'downtrend': price < MA20 or MA20 < MA60
            'sideways': Otherwise
        """
        if price > ma20 > ma60:
            if ma5 > ma20:
                return "strong_uptrend"
            return "uptrend"
        elif price < ma20 or ma20 < ma60:
            return "downtrend"
        else:
            return "sideways"

    @staticmethod
    def _analyze_volume(df: pd.DataFrame) -> Dict:
        """Analyze volume patterns."""
        recent_volume = df["volume"].tail(5).mean()
        avg_volume = df["volume"].mean()
        volume_ratio = recent_volume / avg_volume if avg_volume > 0 else 1.0

        # Volume status
        if volume_ratio > 1.5:
            status = "大幅放量"
        elif volume_ratio > 1.2:
            status = "放量"
        elif volume_ratio < 0.7:
            status = "明显缩量"
        elif volume_ratio < 0.8:
            status = "缩量"
        else:
            status = "正常"

        return {
            "recent_avg": int(recent_volume),
            "overall_avg": int(avg_volume),
            "ratio": round(volume_ratio, 2),
            "status": status,
        }

    @staticmethod
    def _detect_ma_crosses(df: pd.DataFrame) -> Dict:
        """Detect golden cross and death cross signals."""
        signals = {"golden_cross": False, "death_cross": False, "description": ""}

        if len(df) < 2:
            return signals

        # Check last 2 days for crosses
        ma5_curr = df["ma5"].iloc[-1]
        ma20_curr = df["ma20"].iloc[-1]
        ma5_prev = df["ma5"].iloc[-2]
        ma20_prev = df["ma20"].iloc[-2]

        # Golden Cross: MA5 crosses above MA20
        if ma5_prev <= ma20_prev and ma5_curr > ma20_curr:
            signals["golden_cross"] = True
            signals["description"] = "MA5上穿MA20，金叉信号"

        # Death Cross: MA5 crosses below MA20
        elif ma5_prev >= ma20_prev and ma5_curr < ma20_curr:
            signals["death_cross"] = True
            signals["description"] = "MA5下穿MA20，死叉信号"

        # Check for longer-term crosses (MA20 vs MA60)
        ma60_curr = df["ma60"].iloc[-1]
        ma60_prev = df["ma60"].iloc[-2]

        if ma20_prev <= ma60_prev and ma20_curr > ma60_curr:
            signals["description"] += " (MA20上穿MA60，中期金叉)"
        elif ma20_prev >= ma60_prev and ma20_curr < ma60_curr:
            signals["description"] += " (MA20下穿MA60，中期死叉)"

        return signals
