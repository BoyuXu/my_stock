"""CLI commands for backtesting with no-look-ahead bias controls."""

import asyncio
import json
from datetime import datetime

import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

from src.backtest.backtest_engine import BacktestEngine
from src.data_access.stock_data import StockDataService
from src.data_access.strategy_data import StrategyDataService
from src.ensemble.multi_model_ensemble import MultiModelEnsemble
from src.llm_providers import DeepSeekProvider, OpenAIProvider, QwenProvider
from src.ml_scoring.feature_scorer import MLFeatureScorer
from src.models.config import AppConfig, LLMProviderConfig
from src.similarity.pattern_similarity import PatternSimilarityAnalyzer
from src.scoring.prompt_builder import PromptBuilder
from src.utils.logging import LoggerMixin

console = Console()


class BacktestCommand(LoggerMixin):
    """Backtest command handler with strict temporal controls."""

    def __init__(self):
        """Initialize backtest command."""
        self.app_config = AppConfig()
        self.db_config = self.app_config.get_database_config()

    def _create_services(self):
        """Create all required services."""
        # Create stock data service
        stock_data_service = StockDataService(self.db_config)

        # Create strategy data service
        strategy_data_service = StrategyDataService(stock_data_service.engine)

        # Create LLM providers
        llm_providers = {}

        # OpenAI
        if self.app_config.openai_api_key:
            try:
                openai_config = LLMProviderConfig(
                    provider="openai",
                    api_key=self.app_config.openai_api_key,
                    model_name="gpt-4-turbo",
                )
                llm_providers["openai"] = OpenAIProvider(openai_config)
                console.print("[green]✓[/green] OpenAI provider initialized")
            except Exception as e:
                console.print(f"[yellow]⚠[/yellow] OpenAI provider failed: {e}")

        # DeepSeek
        if self.app_config.deepseek_api_key:
            try:
                deepseek_config = LLMProviderConfig(
                    provider="deepseek",
                    api_key=self.app_config.deepseek_api_key,
                    model_name="deepseek-chat",
                )
                llm_providers["deepseek"] = DeepSeekProvider(deepseek_config)
                console.print("[green]✓[/green] DeepSeek provider initialized")
            except Exception as e:
                console.print(f"[yellow]⚠[/yellow] DeepSeek provider failed: {e}")

        # Qwen
        if self.app_config.qwen_api_key:
            try:
                qwen_config = LLMProviderConfig(
                    provider="qwen",
                    api_key=self.app_config.qwen_api_key,
                    model_name="qwen-plus",
                )
                llm_providers["qwen"] = QwenProvider(qwen_config)
                console.print("[green]✓[/green] Qwen provider initialized")
            except Exception as e:
                console.print(f"[yellow]⚠[/yellow] Qwen provider failed: {e}")

        if not llm_providers:
            raise RuntimeError("No LLM providers available. Please configure API keys in .env")

        # Create ML feature scorer
        ml_scorer = MLFeatureScorer(strategy_data_service, next(iter(llm_providers.values())))

        # Create pattern similarity analyzer
        similarity_analyzer = PatternSimilarityAnalyzer(stock_data_service, strategy_data_service)

        # Create prompt builder
        prompt_builder = PromptBuilder()

        # Create ensemble
        ensemble = MultiModelEnsemble(
            llm_providers=llm_providers,
            stock_data_service=stock_data_service,
            strategy_data_service=strategy_data_service,
            ml_feature_scorer=ml_scorer,
            pattern_similarity_analyzer=similarity_analyzer,
            prompt_builder=prompt_builder,
        )

        # Create backtest engine
        backtest_engine = BacktestEngine(
            ensemble=ensemble,
            stock_data_service=stock_data_service,
            strategy_data_service=strategy_data_service,
        )

        return backtest_engine, stock_data_service

    async def run_backtest(
        self,
        strategy: str,
        scoring_date: str,
        holding_days: int = 30,
        limit: int = 20,
        output_file: str | None = None,
    ):
        """
        Run backtest on strategy selection results.

        Args:
            strategy: Strategy name
            scoring_date: Date to score stocks (YYYY-MM-DD)
            holding_days: Days to track performance after scoring
            limit: Maximum number of stocks to backtest
            output_file: Optional output file path for JSON results
        """
        console.print(
            Panel(
                f"[bold]Backtesting Strategy Selection[/bold]\n\n"
                f"Strategy: {strategy}\n"
                f"Scoring Date: {scoring_date}\n"
                f"Holding Period: {holding_days} days\n"
                f"Max Stocks: {limit}",
                title="Backtest Configuration",
                border_style="blue",
            )
        )

        # Parse date
        scoring_date_obj = datetime.strptime(scoring_date, "%Y-%m-%d").date()

        # Create services
        console.print("\n[bold]Initializing services...[/bold]\n")
        backtest_engine, stock_data_service = self._create_services()

        try:
            # Run backtest with progress indicator
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
            ) as progress:
                task = progress.add_task(
                    f"Running backtest for {strategy}...", total=None
                )

                result = await backtest_engine.backtest_strategy_selection(
                    strategy_name=strategy,
                    scoring_date=scoring_date_obj,
                    holding_period_days=holding_days,
                    limit=limit,
                )

                progress.update(task, completed=True)

            # Display results
            console.print("\n")
            self._display_backtest_results(result)

            # Save to file if requested
            if output_file:
                await backtest_engine.save_backtest_results(result, output_file)
                console.print(f"\n[green]✓[/green] Results saved to {output_file}")

        except Exception as e:
            console.print(f"\n[red]✗[/red] Backtest failed: {e}")
            import traceback
            console.print(traceback.format_exc())
            raise
        finally:
            stock_data_service.close()

    def _display_backtest_results(self, result: dict):
        """Display backtest results in formatted tables."""
        # Overview
        info = result["backtest_info"]
        overall = result["overall_performance"]

        overview_table = Table(title="Backtest Overview", show_header=False)
        overview_table.add_column("Metric", style="cyan")
        overview_table.add_column("Value", style="white")

        overview_table.add_row("Strategy", info["strategy_name"])
        overview_table.add_row("Scoring Date", info["scoring_date"])
        overview_table.add_row("Holding Period", f"{info['holding_period_days']} days")
        overview_table.add_row("Stocks Analyzed", str(info["total_stocks_analyzed"]))

        console.print(overview_table)
        console.print()

        # Performance summary
        perf_table = Table(title="Overall Performance", show_header=False)
        perf_table.add_column("Metric", style="cyan")
        perf_table.add_column("Value", style="yellow")

        perf_table.add_row("Average Return", f"{overall['avg_return_pct']:.2f}%")
        perf_table.add_row("Median Return", f"{overall['median_return_pct']:.2f}%")
        perf_table.add_row("Std Deviation", f"{overall['std_dev_pct']:.2f}%")
        perf_table.add_row("Max Return", f"[green]{overall['max_return_pct']:.2f}%[/green]")
        perf_table.add_row("Min Return", f"[red]{overall['min_return_pct']:.2f}%[/red]")
        perf_table.add_row(
            "Win Rate",
            f"{overall['win_rate_pct']:.1f}% ({overall['winning_stocks']}/{info['total_stocks_analyzed']})",
        )

        console.print(perf_table)
        console.print()

        # Model effectiveness
        effectiveness = result["model_effectiveness"]

        eff_table = Table(title="Model Effectiveness", show_header=False)
        eff_table.add_column("Metric", style="cyan")
        eff_table.add_column("Value", style="magenta")

        eff_table.add_row(
            "Score-Return Correlation",
            f"{effectiveness['score_return_correlation']:.3f}",
        )

        if effectiveness["high_score_avg_return"]:
            eff_table.add_row(
                "High Score Avg Return (≥75)",
                f"{effectiveness['high_score_avg_return']:.2f}%",
            )
            eff_table.add_row(
                "High Score Win Rate",
                f"{effectiveness['high_score_win_rate']:.1f}%",
            )

        if effectiveness["high_agreement_avg_return"]:
            eff_table.add_row(
                "High Agreement Avg Return",
                f"{effectiveness['high_agreement_avg_return']:.2f}%",
            )
            eff_table.add_row(
                "High Agreement Win Rate",
                f"{effectiveness['high_agreement_win_rate']:.1f}%",
            )

        console.print(eff_table)
        console.print()

        # Top performers
        if result["top_performers"]:
            top_table = Table(title="Top 5 Performers")
            top_table.add_column("Ticker", style="cyan")
            top_table.add_column("Score", style="yellow")
            top_table.add_column("Return", style="green")
            top_table.add_column("Recommendation", style="white")

            for stock in result["top_performers"]:
                top_table.add_row(
                    stock["ticker"],
                    f"{stock['ensemble_score']:.1f}",
                    f"{stock['pct_return']:.2f}%",
                    stock["recommendation"][:30],
                )

            console.print(top_table)
            console.print()

        # Worst performers
        if result["worst_performers"]:
            worst_table = Table(title="Bottom 5 Performers")
            worst_table.add_column("Ticker", style="cyan")
            worst_table.add_column("Score", style="yellow")
            worst_table.add_column("Return", style="red")
            worst_table.add_column("Recommendation", style="white")

            for stock in result["worst_performers"]:
                worst_table.add_row(
                    stock["ticker"],
                    f"{stock['ensemble_score']:.1f}",
                    f"{stock['pct_return']:.2f}%",
                    stock["recommendation"][:30],
                )

            console.print(worst_table)

        # Summary insights
        console.print("\n[bold]Key Insights:[/bold]")

        if effectiveness["score_return_correlation"] > 0.3:
            console.print(
                "  [green]✓[/green] Strong positive correlation between model scores and returns"
            )
        elif effectiveness["score_return_correlation"] < -0.3:
            console.print(
                "  [red]✗[/red] Negative correlation - model may need recalibration"
            )
        else:
            console.print(
                "  [yellow]~[/yellow] Weak correlation between model scores and returns"
            )

        if overall["win_rate_pct"] > 60:
            console.print(f"  [green]✓[/green] Good win rate: {overall['win_rate_pct']:.1f}%")
        elif overall["win_rate_pct"] > 50:
            console.print(f"  [yellow]~[/yellow] Moderate win rate: {overall['win_rate_pct']:.1f}%")
        else:
            console.print(f"  [red]✗[/red] Low win rate: {overall['win_rate_pct']:.1f}%")

        if overall["avg_return_pct"] > 5:
            console.print(
                f"  [green]✓[/green] Strong average return: {overall['avg_return_pct']:.2f}%"
            )
        elif overall["avg_return_pct"] > 0:
            console.print(
                f"  [yellow]~[/yellow] Positive average return: {overall['avg_return_pct']:.2f}%"
            )
        else:
            console.print(
                f"  [red]✗[/red] Negative average return: {overall['avg_return_pct']:.2f}%"
            )


# Typer command
def backtest_strategy_command(
    strategy: str = typer.Argument(..., help="Strategy name"),
    scoring_date: str = typer.Argument(..., help="Scoring date (YYYY-MM-DD)"),
    holding_days: int = typer.Option(30, "--days", "-d", help="Holding period in days"),
    limit: int = typer.Option(20, "--limit", "-l", help="Maximum stocks to analyze"),
    output: str = typer.Option(None, "--output", "-o", help="Output JSON file path"),
) -> None:
    """
    Backtest strategy selection with NO look-ahead bias.

    Scores stocks using ONLY data available at the scoring date,
    then tracks their performance for the specified holding period.

    Example:
        stock-scorer backtest "均线多头" 2024-09-01 --days 30 --limit 20
    """
    cmd = BacktestCommand()
    asyncio.run(cmd.run_backtest(strategy, scoring_date, holding_days, limit, output))
