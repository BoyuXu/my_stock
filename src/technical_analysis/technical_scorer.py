"""Technical analysis scoring service."""

from pathlib import Path
from typing import Dict, List

from src.models.stock import StockData
from src.technical_analysis.chart_generator import ChartGenerator
from src.technical_analysis.indicator_calculator import IndicatorCalculator
from src.technical_analysis.visual_analyzer import VisualAnalyzer
from src.utils.logging import LoggerMixin


class TechnicalScorer(LoggerMixin):
    """Comprehensive technical analysis scoring."""

    def __init__(self, llm_provider, enable_visual_analysis: bool = True):
        """
        Initialize technical scorer.

        Args:
            llm_provider: LLM provider for visual analysis
            enable_visual_analysis: Whether to generate charts and analyze visually
        """
        self.llm_provider = llm_provider
        self.enable_visual_analysis = enable_visual_analysis

        self.chart_generator = ChartGenerator()
        self.indicator_calculator = IndicatorCalculator()

        if enable_visual_analysis:
            self.visual_analyzer = VisualAnalyzer(llm_provider)

    async def score_technical(
        self, ticker: str, stock_data: List[StockData]
    ) -> Dict:
        """
        Perform comprehensive technical analysis and scoring.

        Args:
            ticker: Stock ticker symbol
            stock_data: List of StockData objects (at least 30 days recommended)

        Returns:
            {
                'technical_score': int (0-100),
                'indicators': Dict with all technical indicators,
                'visual_analysis': str (if enabled),
                'chart_path': str (if chart generated),
                'signals': {
                    'buy': List[str],
                    'sell': List[str],
                },
                'reasoning': str (detailed explanation),
            }
        """
        self.logger.info(f"Starting technical analysis for {ticker}")

        # Step 1: Calculate technical indicators
        indicators = self.indicator_calculator.calculate_all_indicators(stock_data)
        self.logger.debug(f"Calculated indicators for {ticker}: {indicators['trend']}")

        # Step 2: Generate K-line chart (optional)
        chart_path = None
        if self.enable_visual_analysis:
            try:
                chart_path = self.chart_generator.generate_candlestick_chart(
                    ticker, stock_data, indicators
                )
                self.logger.info(f"Generated chart: {chart_path}")
            except Exception as e:
                self.logger.error(f"Chart generation failed: {e}")
                self.enable_visual_analysis = False

        # Step 3: LLM visual analysis (optional)
        visual_result = None
        if self.enable_visual_analysis and chart_path:
            try:
                visual_result = await self.visual_analyzer.analyze_chart(
                    chart_path, indicators, ticker
                )
                self.logger.info(f"Visual analysis complete for {ticker}")
            except Exception as e:
                self.logger.error(f"Visual analysis failed: {e}")
                visual_result = None

        # Step 4: Calculate rule-based score
        rule_score = self._calculate_rule_based_score(indicators)

        # Step 5: Combine scores
        if visual_result:
            # 60% rule-based + 40% visual analysis
            final_score = int(rule_score * 0.6 + visual_result["technical_score"] * 0.4)
            buy_signals = visual_result["buy_signals"]
            sell_signals = visual_result["sell_signals"]
            visual_analysis = visual_result["visual_analysis"]
        else:
            final_score = rule_score
            buy_signals = self._extract_signals_from_indicators(indicators, "buy")
            sell_signals = self._extract_signals_from_indicators(indicators, "sell")
            visual_analysis = None

        # Step 6: Generate reasoning
        reasoning = self._generate_reasoning(
            indicators, rule_score, visual_result
        )

        return {
            "technical_score": final_score,
            "indicators": indicators,
            "visual_analysis": visual_analysis,
            "chart_path": str(chart_path) if chart_path else None,
            "signals": {
                "buy": buy_signals,
                "sell": sell_signals,
            },
            "reasoning": reasoning,
        }

    def _calculate_rule_based_score(self, indicators: Dict) -> int:
        """
        Calculate technical score based on quantitative rules.

        Scoring factors:
        - Trend direction (40 points)
        - RSI level (20 points)
        - Volume patterns (20 points)
        - MA signals (20 points)
        """
        score = 50  # Base score

        # Trend scoring (±20 points)
        trend = indicators["trend"]
        if trend == "strong_uptrend":
            score += 20
        elif trend == "uptrend":
            score += 15
        elif trend == "downtrend":
            score -= 20
        elif trend == "sideways":
            score += 0

        # RSI scoring (±15 points)
        rsi = indicators["rsi"]
        if 40 <= rsi <= 60:
            score += 15  # Ideal range
        elif 30 <= rsi < 40 or 60 < rsi <= 70:
            score += 10  # Good range
        elif rsi < 30:
            score += 5  # Oversold (potential bounce)
        elif rsi > 80:
            score -= 15  # Extremely overbought

        # Volume analysis (±10 points)
        volume_status = indicators["volume_analysis"]["status"]
        volume_ratio = indicators["volume_analysis"]["ratio"]

        if trend in ["uptrend", "strong_uptrend"] and volume_ratio > 1.2:
            score += 10  # Uptrend with increasing volume
        elif trend == "downtrend" and volume_ratio > 1.5:
            score -= 10  # Downtrend with heavy volume (panic)
        elif trend in ["uptrend", "strong_uptrend"] and volume_ratio < 0.8:
            score -= 5  # Uptrend losing momentum

        # MA signals (±10 points)
        ma_signals = indicators["ma_signals"]
        if ma_signals["golden_cross"]:
            score += 10
        elif ma_signals["death_cross"]:
            score -= 10

        # MA alignment bonus
        if indicators["price_vs_ma20"] == "above" and indicators["price_vs_ma60"] == "above":
            score += 5
        elif indicators["price_vs_ma20"] == "below" and indicators["price_vs_ma60"] == "below":
            score -= 5

        # MACD confirmation
        macd_hist = indicators["macd"]["histogram"]
        if macd_hist > 0 and trend in ["uptrend", "strong_uptrend"]:
            score += 5
        elif macd_hist < 0 and trend == "downtrend":
            score -= 5

        # Clamp to 0-100
        return max(0, min(100, score))

    def _extract_signals_from_indicators(
        self, indicators: Dict, signal_type: str
    ) -> List[str]:
        """Extract buy/sell signals from indicators."""
        signals = []

        if signal_type == "buy":
            # Buy signals
            if indicators["ma_signals"]["golden_cross"]:
                signals.append("均线金叉，短期趋势转强")

            if indicators["trend"] == "strong_uptrend":
                signals.append("多头排列，趋势强劲")

            if indicators["rsi"] < 35:
                signals.append(f"RSI超卖({indicators['rsi']}），可能反弹")

            if (
                indicators["price_vs_ma20"] == "above"
                and indicators["volume_analysis"]["ratio"] < 0.9
            ):
                signals.append("站上MA20且缩量回调，可能是买入机会")

        else:  # sell signals
            if indicators["ma_signals"]["death_cross"]:
                signals.append("均线死叉，短期趋势转弱")

            if indicators["trend"] == "downtrend":
                signals.append("下降趋势，建议观望或止损")

            if indicators["rsi"] > 75:
                signals.append(f"RSI超买({indicators['rsi']}），注意回调风险")

            if (
                indicators["price_vs_ma60"] == "below"
                and indicators["volume_analysis"]["ratio"] > 1.5
            ):
                signals.append("跌破MA60且放量，趋势走坏")

        return signals if signals else ["无明显信号"]

    def _generate_reasoning(
        self, indicators: Dict, rule_score: int, visual_result: Dict = None
    ) -> str:
        """Generate detailed technical analysis reasoning."""
        lines = []

        # Trend analysis
        trend_desc = {
            "strong_uptrend": "强势上升趋势，多头排列",
            "uptrend": "上升趋势，总体向好",
            "downtrend": "下降趋势，技术面偏弱",
            "sideways": "横盘震荡，方向不明",
        }

        lines.append(f"**趋势判断**: {trend_desc[indicators['trend']]}")

        # Price vs MA
        lines.append(
            f"**价格位置**: 当前价¥{indicators['current_price']}, "
            f"MA20(¥{indicators['ma20']}){'之上' if indicators['price_vs_ma20'] == 'above' else '之下'}, "
            f"MA60(¥{indicators['ma60']}){'之上' if indicators['price_vs_ma60'] == 'above' else '之下'}"
        )

        # RSI analysis
        rsi_status = "超买区" if indicators["rsi"] > 70 else "超卖区" if indicators["rsi"] < 30 else "正常区间"
        lines.append(f"**RSI指标**: {indicators['rsi']} ({rsi_status})")

        # Volume
        lines.append(
            f"**成交量**: {indicators['volume_analysis']['status']} "
            f"(近期/平均={indicators['volume_analysis']['ratio']})"
        )

        # MA signals
        if indicators["ma_signals"]["description"]:
            lines.append(f"**均线信号**: {indicators['ma_signals']['description']}")

        # Visual analysis
        if visual_result:
            lines.append(f"\n**图表分析**: {visual_result['visual_analysis']}")

        # Score summary
        lines.append(f"\n**技术评分**: {rule_score}/100")

        return "\n".join(lines)
