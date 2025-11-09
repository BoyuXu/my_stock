"""Generate candlestick charts for technical analysis."""

from pathlib import Path
from typing import Dict, List

import mplfinance as mpf
import pandas as pd

from src.models.stock import StockData
from src.utils.logging import LoggerMixin


class ChartGenerator(LoggerMixin):
    """Generate professional K-line charts."""

    def __init__(self, output_dir: Path = Path("data/charts")):
        """
        Initialize chart generator.

        Args:
            output_dir: Directory to save generated charts
        """
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def generate_candlestick_chart(
        self,
        ticker: str,
        stock_data: List[StockData],
        indicators: Dict = None,
    ) -> Path:
        """
        Generate K-line candlestick chart with technical indicators.

        Args:
            ticker: Stock ticker symbol
            stock_data: List of StockData objects
            indicators: Dictionary containing indicator data (optional)
                       Should include 'ma_series' with MA values

        Returns:
            Path to the generated chart image
        """
        # Convert to DataFrame
        df = pd.DataFrame(
            [
                {
                    "Date": d.date,
                    "Open": float(d.open),
                    "High": float(d.high),
                    "Low": float(d.low),
                    "Close": float(d.close),
                    "Volume": int(d.volume),
                }
                for d in stock_data
            ]
        )

        df.set_index("Date", inplace=True)
        df.sort_index(inplace=True)

        # Add moving averages if provided
        add_plots = []

        if indicators and "ma_series" in indicators:
            ma_series = indicators["ma_series"]

            # MA5 (green line)
            if "ma5" in ma_series and len(ma_series["ma5"]) == len(df):
                df["MA5"] = ma_series["ma5"]
                add_plots.append(
                    mpf.make_addplot(
                        df["MA5"],
                        color="limegreen",
                        width=1.0,
                        alpha=0.8,
                        label="MA5",
                    )
                )

            # MA20 (blue line - "白线/持股线")
            if "ma20" in ma_series and len(ma_series["ma20"]) == len(df):
                df["MA20"] = ma_series["ma20"]
                add_plots.append(
                    mpf.make_addplot(
                        df["MA20"],
                        color="royalblue",
                        width=1.5,
                        alpha=0.9,
                        label="MA20",
                    )
                )

            # MA60 (orange line - "黄线/大哥线")
            if "ma60" in ma_series and len(ma_series["ma60"]) == len(df):
                df["MA60"] = ma_series["ma60"]
                add_plots.append(
                    mpf.make_addplot(
                        df["MA60"],
                        color="darkorange",
                        width=2.0,
                        alpha=1.0,
                        label="MA60",
                    )
                )

        # Custom style (Chinese market convention)
        mc = mpf.make_marketcolors(
            up="red",  # 阳线红色 (Chinese convention)
            down="green",  # 阴线绿色
            edge="inherit",
            wick="inherit",
            volume="in",
            alpha=0.9,
        )

        style = mpf.make_mpf_style(
            marketcolors=mc,
            gridstyle=":",
            gridcolor="#e0e0e0",
            facecolor="white",
            figcolor="white",
            y_on_right=True,
        )

        # Generate filename
        output_path = self.output_dir / f"{ticker}_chart.png"

        # Plot configuration
        kwargs = {
            "type": "candle",
            "style": style,
            "volume": True,
            "title": f"{ticker} K线图 (近{len(df)}个交易日)",
            "ylabel": "价格 (¥)",
            "ylabel_lower": "成交量",
            "figsize": (14, 9),
            "savefig": dict(
                fname=output_path,
                dpi=100,
                bbox_inches="tight",
            ),
            "datetime_format": "%Y-%m-%d",
            "xrotation": 45,
        }

        if add_plots:
            kwargs["addplot"] = add_plots

        # Generate chart
        try:
            mpf.plot(df, **kwargs)
            self.logger.info(f"Generated chart for {ticker}: {output_path}")
            return output_path

        except Exception as e:
            self.logger.error(f"Failed to generate chart for {ticker}: {e}")
            raise

    def generate_chart_with_annotations(
        self,
        ticker: str,
        stock_data: List[StockData],
        indicators: Dict,
        buy_signals: List[Dict] = None,
        sell_signals: List[Dict] = None,
    ) -> Path:
        """
        Generate chart with buy/sell signal annotations.

        Args:
            ticker: Stock ticker
            stock_data: Stock data
            indicators: Technical indicators
            buy_signals: List of buy signal dicts with 'date' and 'price'
            sell_signals: List of sell signal dicts with 'date' and 'price'

        Returns:
            Path to generated chart
        """
        # For now, use basic chart generation
        # Future enhancement: Add arrow annotations for signals
        return self.generate_candlestick_chart(ticker, stock_data, indicators)
