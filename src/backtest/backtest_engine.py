"""Backtesting engine with strict no-look-ahead bias controls."""

import asyncio
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

import pandas as pd
from sqlalchemy import text

from src.data_access.stock_data import StockDataService
from src.data_access.strategy_data import StrategyDataService
from src.ensemble.multi_model_ensemble import MultiModelEnsemble
from src.utils.logging import LoggerMixin


class BacktestEngine(LoggerMixin):
    """
    Backtesting engine that ensures no look-ahead bias.

    Strictly enforces that scoring uses ONLY data available at the scoring date,
    and performance evaluation uses ONLY future data after the scoring date.
    """

    def __init__(
        self,
        ensemble: MultiModelEnsemble,
        stock_data_service: StockDataService,
        strategy_data_service: StrategyDataService,
    ):
        """
        Initialize backtest engine.

        Args:
            ensemble: Multi-model ensemble for scoring
            stock_data_service: Stock data service
            strategy_data_service: Strategy data service
        """
        self.ensemble = ensemble
        self.stock_data_service = stock_data_service
        self.strategy_data_service = strategy_data_service
        self.logger.info("Initialized BacktestEngine with no-look-ahead controls")

    async def backtest_strategy_selection(
        self,
        strategy_name: str,
        scoring_date: date,
        holding_period_days: int = 30,
        limit: int = 20,
    ) -> dict[str, Any]:
        """
        Backtest a strategy's selection results with strict temporal controls.

        Args:
            strategy_name: Strategy name
            scoring_date: Date to score stocks (only data UP TO this date will be used)
            holding_period_days: Days to track performance AFTER scoring
            limit: Maximum number of stocks to backtest

        Returns:
            Comprehensive backtest results with performance metrics
        """
        self.logger.info(
            f"Starting backtest: strategy={strategy_name}, "
            f"scoring_date={scoring_date}, holding_period={holding_period_days} days"
        )

        # Validate scoring date is not in the future
        if scoring_date >= date.today():
            raise ValueError(f"Scoring date {scoring_date} cannot be in the future")

        # Calculate performance evaluation period
        eval_start_date = scoring_date + timedelta(days=1)  # Day after scoring
        eval_end_date = scoring_date + timedelta(days=holding_period_days)

        # Check if we have enough historical data
        if eval_end_date > date.today():
            self.logger.warning(
                f"Evaluation period extends to {eval_end_date}, "
                f"which is beyond today. Results will be incomplete."
            )
            eval_end_date = date.today()
            actual_holding_days = (eval_end_date - scoring_date).days
        else:
            actual_holding_days = holding_period_days

        # Step 1: Get stocks from strategy selection (at scoring date)
        tickers = await self.strategy_data_service.get_tickers_by_strategy(
            strategy_name=strategy_name,
            target_date=scoring_date,
            limit=limit,
        )

        if not tickers:
            raise ValueError(
                f"No stocks found for strategy '{strategy_name}' on {scoring_date}"
            )

        self.logger.info(f"Found {len(tickers)} stocks to backtest")

        # Step 2: Score each stock using ONLY data up to scoring_date
        scoring_results = []

        for ticker in tickers:
            try:
                # CRITICAL: Only use data available at scoring_date
                score_result = await self._score_stock_at_date(
                    ticker=ticker,
                    strategy_name=strategy_name,
                    as_of_date=scoring_date,
                )

                scoring_results.append({
                    "ticker": ticker,
                    "score_result": score_result,
                })

            except Exception as e:
                self.logger.error(f"Failed to score {ticker}: {e}")
                continue

        # Step 3: Calculate performance for each stock AFTER scoring_date
        performance_results = []

        for result in scoring_results:
            ticker = result["ticker"]

            try:
                performance = await self._calculate_future_performance(
                    ticker=ticker,
                    entry_date=eval_start_date,
                    exit_date=eval_end_date,
                )

                performance_results.append({
                    "ticker": ticker,
                    "ensemble_score": result["score_result"]["ensemble_score"]["overall_score"],
                    "confidence": result["score_result"]["ensemble_score"]["confidence"],
                    "recommendation": result["score_result"]["recommendation"],
                    "model_agreement": result["score_result"]["model_agreement"]["agreement_level"],
                    **performance,
                })

            except Exception as e:
                self.logger.error(f"Failed to calculate performance for {ticker}: {e}")
                continue

        # Step 4: Analyze results and generate report
        backtest_report = self._generate_backtest_report(
            strategy_name=strategy_name,
            scoring_date=scoring_date,
            holding_period_days=actual_holding_days,
            performance_results=performance_results,
        )

        self.logger.info(
            f"Backtest complete: {len(performance_results)} stocks analyzed"
        )

        return backtest_report

    async def _score_stock_at_date(
        self,
        ticker: str,
        strategy_name: str,
        as_of_date: date,
    ) -> dict[str, Any]:
        """
        Score a stock using ONLY data available as of the specified date.

        This is the critical function that prevents look-ahead bias.
        """
        # Ensure ensemble uses only historical data
        result = await self.ensemble.analyze_with_all_models(
            ticker=ticker,
            strategy_name=strategy_name,
            target_date=as_of_date,  # Only use data up to this date
            stock_data_days=30,
        )

        return result

    async def _calculate_future_performance(
        self,
        ticker: str,
        entry_date: date,
        exit_date: date,
    ) -> dict[str, Any]:
        """
        Calculate stock performance in the FUTURE period after scoring.

        Args:
            ticker: Stock ticker
            entry_date: Entry date (day after scoring)
            exit_date: Exit date (end of holding period)

        Returns:
            Performance metrics
        """
        # Get entry price (use open price of entry_date or close of previous day)
        entry_data = await self._get_price_at_date(ticker, entry_date)
        if not entry_data:
            # Try previous trading day
            prev_date = entry_date - timedelta(days=1)
            entry_data = await self._get_price_at_date(ticker, prev_date)

        if not entry_data:
            raise ValueError(f"No entry price found for {ticker} around {entry_date}")

        entry_price = float(entry_data.get("close", 0))

        # Get exit price
        exit_data = await self._get_price_at_date(ticker, exit_date)
        if not exit_data:
            # Try most recent available data
            recent_data = await self.stock_data_service.get_stock_data(
                ticker, days=1
            )
            if recent_data:
                exit_data = {
                    "close": float(recent_data[0].close),
                    "date": recent_data[0].date,
                }

        if not exit_data:
            raise ValueError(f"No exit price found for {ticker} around {exit_date}")

        exit_price = float(exit_data.get("close", 0))
        actual_exit_date = exit_data.get("date")

        # Calculate returns
        absolute_return = exit_price - entry_price
        pct_return = (absolute_return / entry_price) * 100 if entry_price > 0 else 0

        # Get min/max during holding period
        price_stats = await self._get_price_stats_in_period(
            ticker, entry_date, exit_date
        )

        return {
            "entry_date": entry_date,
            "entry_price": round(entry_price, 2),
            "exit_date": actual_exit_date,
            "exit_price": round(exit_price, 2),
            "absolute_return": round(absolute_return, 2),
            "pct_return": round(pct_return, 2),
            "max_price": price_stats.get("max_price"),
            "min_price": price_stats.get("min_price"),
            "max_gain_pct": price_stats.get("max_gain_pct"),
            "max_drawdown_pct": price_stats.get("max_drawdown_pct"),
        }

    async def _get_price_at_date(
        self, ticker: str, target_date: date
    ) -> dict | None:
        """Get stock price at a specific date."""
        try:
            data = await self.strategy_data_service.get_stock_basic_data(
                ticker, target_date
            )
            return data
        except Exception as e:
            self.logger.warning(f"Failed to get price for {ticker} on {target_date}: {e}")
            return None

    async def _get_price_stats_in_period(
        self, ticker: str, start_date: date, end_date: date
    ) -> dict[str, float]:
        """Get price statistics during a period."""
        query = text("""
            SELECT
                MIN(low) as min_price,
                MAX(high) as max_price,
                (SELECT close FROM stock_basic_d
                 WHERE ticker = :ticker AND date = :start_date LIMIT 1) as entry_price
            FROM stock_basic_d
            WHERE ticker = :ticker
                AND date BETWEEN :start_date AND :end_date
        """)

        try:
            with self.strategy_data_service.engine.connect() as conn:
                result = conn.execute(
                    query,
                    {
                        "ticker": ticker,
                        "start_date": start_date,
                        "end_date": end_date,
                    },
                )
                row = result.fetchone()

                if row:
                    entry_price = float(row[2]) if row[2] else None
                    min_price = float(row[0]) if row[0] else None
                    max_price = float(row[1]) if row[1] else None

                    max_gain_pct = None
                    max_drawdown_pct = None

                    if entry_price and max_price:
                        max_gain_pct = ((max_price - entry_price) / entry_price) * 100

                    if entry_price and min_price:
                        max_drawdown_pct = ((min_price - entry_price) / entry_price) * 100

                    return {
                        "min_price": round(min_price, 2) if min_price else None,
                        "max_price": round(max_price, 2) if max_price else None,
                        "max_gain_pct": round(max_gain_pct, 2) if max_gain_pct else None,
                        "max_drawdown_pct": round(max_drawdown_pct, 2) if max_drawdown_pct else None,
                    }

        except Exception as e:
            self.logger.error(f"Failed to get price stats for {ticker}: {e}")

        return {}

    def _generate_backtest_report(
        self,
        strategy_name: str,
        scoring_date: date,
        holding_period_days: int,
        performance_results: list[dict],
    ) -> dict[str, Any]:
        """Generate comprehensive backtest report."""
        if not performance_results:
            return {
                "error": "No performance results available",
                "strategy_name": strategy_name,
                "scoring_date": scoring_date,
            }

        # Convert to DataFrame for analysis
        df = pd.DataFrame(performance_results)

        # Overall statistics
        total_stocks = len(df)
        winning_stocks = len(df[df["pct_return"] > 0])
        losing_stocks = len(df[df["pct_return"] < 0])
        win_rate = (winning_stocks / total_stocks * 100) if total_stocks > 0 else 0

        # Return statistics
        avg_return = df["pct_return"].mean()
        median_return = df["pct_return"].median()
        std_return = df["pct_return"].std()
        max_return = df["pct_return"].max()
        min_return = df["pct_return"].min()

        # Score correlation
        score_return_corr = df["ensemble_score"].corr(df["pct_return"])

        # Top performers
        top_performers = df.nlargest(5, "pct_return")[
            ["ticker", "ensemble_score", "pct_return", "recommendation"]
        ].to_dict("records")

        # Worst performers
        worst_performers = df.nsmallest(5, "pct_return")[
            ["ticker", "ensemble_score", "pct_return", "recommendation"]
        ].to_dict("records")

        # Score-based analysis
        high_score_stocks = df[df["ensemble_score"] >= 75]
        if len(high_score_stocks) > 0:
            high_score_avg_return = high_score_stocks["pct_return"].mean()
            high_score_win_rate = (
                len(high_score_stocks[high_score_stocks["pct_return"] > 0])
                / len(high_score_stocks)
                * 100
            )
        else:
            high_score_avg_return = None
            high_score_win_rate = None

        # Model agreement analysis
        high_agreement_stocks = df[df["model_agreement"] == "high"]
        if len(high_agreement_stocks) > 0:
            high_agreement_avg_return = high_agreement_stocks["pct_return"].mean()
            high_agreement_win_rate = (
                len(high_agreement_stocks[high_agreement_stocks["pct_return"] > 0])
                / len(high_agreement_stocks)
                * 100
            )
        else:
            high_agreement_avg_return = None
            high_agreement_win_rate = None

        return {
            "backtest_info": {
                "strategy_name": strategy_name,
                "scoring_date": scoring_date.isoformat(),
                "holding_period_days": holding_period_days,
                "total_stocks_analyzed": total_stocks,
            },
            "overall_performance": {
                "avg_return_pct": round(avg_return, 2),
                "median_return_pct": round(median_return, 2),
                "std_dev_pct": round(std_return, 2),
                "max_return_pct": round(max_return, 2),
                "min_return_pct": round(min_return, 2),
                "winning_stocks": winning_stocks,
                "losing_stocks": losing_stocks,
                "win_rate_pct": round(win_rate, 2),
            },
            "model_effectiveness": {
                "score_return_correlation": round(score_return_corr, 3),
                "high_score_avg_return": round(high_score_avg_return, 2)
                if high_score_avg_return
                else None,
                "high_score_win_rate": round(high_score_win_rate, 2)
                if high_score_win_rate
                else None,
                "high_agreement_avg_return": round(high_agreement_avg_return, 2)
                if high_agreement_avg_return
                else None,
                "high_agreement_win_rate": round(high_agreement_win_rate, 2)
                if high_agreement_win_rate
                else None,
            },
            "top_performers": top_performers,
            "worst_performers": worst_performers,
            "all_results": performance_results,
        }

    async def save_backtest_results(
        self, backtest_report: dict, output_path: str
    ) -> None:
        """Save backtest results to file."""
        import json

        # Convert date objects to strings
        report_copy = backtest_report.copy()

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(report_copy, f, indent=2, ensure_ascii=False, default=str)

        self.logger.info(f"Backtest results saved to {output_path}")
