"""CLI commands for ensemble analysis and multi-model comparison."""

import asyncio
import json
from datetime import date, datetime

import typer
from rich.console import Console
from rich.table import Table

from src.data_access.stock_data import StockDataService
from src.data_access.strategy_data import StrategyDataService
from src.ensemble.multi_model_ensemble import MultiModelEnsemble
from src.llm_providers import DeepSeekProvider, OpenAIProvider, QwenProvider
from src.ml_scoring.feature_scorer import MLFeatureScorer
from src.models.config import AppConfig, DatabaseConfig, LLMProviderConfig
from src.similarity.pattern_similarity import PatternSimilarityAnalyzer
from src.scoring.prompt_builder import PromptBuilder
from src.utils.logging import LoggerMixin

console = Console()


class EnsembleCommand(LoggerMixin):
    """Ensemble analysis command handler."""

    def __init__(self):
        """Initialize ensemble command."""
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

        return ensemble, stock_data_service

    async def analyze_stock(
        self,
        ticker: str,
        strategy: str | None = None,
        perfect_ticker: str | None = None,
        perfect_date: str | None = None,
        output_format: str = "table",
    ):
        """
        Analyze a stock with all models and methods.

        Args:
            ticker: Stock ticker symbol
            strategy: Strategy name (optional)
            perfect_ticker: Perfect case ticker (optional)
            perfect_date: Perfect case date in YYYY-MM-DD format (optional)
            output_format: Output format (table, json)
        """
        console.print(f"\n[bold]Analyzing stock: {ticker}[/bold]\n")

        # Create services
        ensemble, stock_data_service = self._create_services()

        # Parse perfect case date
        perfect_date_obj = None
        if perfect_date:
            perfect_date_obj = datetime.strptime(perfect_date, "%Y-%m-%d").date()

        # Run analysis
        try:
            result = await ensemble.analyze_with_all_models(
                ticker=ticker,
                strategy_name=strategy,
                perfect_case_ticker=perfect_ticker,
                perfect_case_date=perfect_date_obj,
            )

            # Display results
            if output_format == "json":
                # Convert to JSON-serializable format
                json_result = self._prepare_json_output(result)
                console.print(json.dumps(json_result, indent=2, ensure_ascii=False))
            else:
                self._display_table_output(result)

        except Exception as e:
            console.print(f"[red]✗[/red] Analysis failed: {e}")
            raise
        finally:
            stock_data_service.close()

    async def batch_analyze_strategy(
        self,
        strategy: str,
        limit: int = 10,
        output_format: str = "table",
    ):
        """
        Batch analyze stocks from a strategy.

        Args:
            strategy: Strategy name
            limit: Maximum number of stocks to analyze
            output_format: Output format (table, json)
        """
        console.print(f"\n[bold]Batch analyzing strategy: {strategy}[/bold]\n")
        console.print(f"Analyzing top {limit} stocks...\n")

        # Create services
        ensemble, stock_data_service = self._create_services()

        try:
            results = await ensemble.batch_analyze_strategy_results(
                strategy_name=strategy,
                limit=limit,
            )

            # Display results
            if output_format == "json":
                json_results = [self._prepare_json_output(r) for r in results]
                console.print(json.dumps(json_results, indent=2, ensure_ascii=False))
            else:
                self._display_batch_table(results)

        except Exception as e:
            console.print(f"[red]✗[/red] Batch analysis failed: {e}")
            raise
        finally:
            stock_data_service.close()

    def _display_table_output(self, result: dict):
        """Display analysis result in table format."""
        # Main score table
        score_table = Table(title=f"Analysis Results for {result['ticker']}")
        score_table.add_column("Metric", style="cyan")
        score_table.add_column("Value", style="green")

        ensemble = result["ensemble_score"]
        score_table.add_row("Ensemble Score", f"{ensemble['overall_score']:.2f}/100")
        score_table.add_row("Confidence", f"{ensemble['confidence']:.2f}%")
        score_table.add_row("Recommendation", result["recommendation"])

        console.print(score_table)
        console.print()

        # LLM results table
        if result["llm_results"]:
            llm_table = Table(title="LLM Model Scores")
            llm_table.add_column("Model", style="cyan")
            llm_table.add_column("Score", style="green")
            llm_table.add_column("Reasoning", style="white")

            for model_name, llm_result in result["llm_results"].items():
                if "error" not in llm_result:
                    score = llm_result.get("score", "N/A")
                    reasoning = llm_result.get("reasoning", "")[:100] + "..."
                    llm_table.add_row(model_name, f"{score}/100", reasoning)

            console.print(llm_table)
            console.print()

        # ML Feature score
        if result["ml_feature_score"]:
            ml_score = result["ml_feature_score"]
            console.print(f"[bold]ML Feature Score:[/bold] {ml_score.get('score', 'N/A')}/100")
            console.print(f"[bold]Interpretation:[/bold] {ml_score.get('interpretation', 'N/A')}")
            console.print()

        # Pattern similarity
        if result["pattern_similarity"]:
            sim = result["pattern_similarity"]
            console.print(f"[bold]Pattern Similarity:[/bold] {sim.get('overall_similarity', 'N/A')}%")
            console.print(f"[bold]Interpretation:[/bold] {sim.get('interpretation', 'N/A')}")
            console.print()

        # Model agreement
        agreement = result["model_agreement"]
        console.print(f"[bold]Model Agreement:[/bold] {agreement['agreement_level']}")
        console.print(f"[bold]Interpretation:[/bold] {agreement['interpretation']}")

    def _display_batch_table(self, results: list[dict]):
        """Display batch analysis results in table format."""
        table = Table(title="Batch Analysis Results")
        table.add_column("Rank", style="cyan")
        table.add_column("Ticker", style="cyan")
        table.add_column("Score", style="green")
        table.add_column("Confidence", style="yellow")
        table.add_column("Recommendation", style="white")

        for idx, result in enumerate(results, 1):
            ensemble = result["ensemble_score"]
            table.add_row(
                str(idx),
                result["ticker"],
                f"{ensemble['overall_score']:.2f}",
                f"{ensemble['confidence']:.0f}%",
                result["recommendation"],
            )

        console.print(table)

    def _prepare_json_output(self, result: dict) -> dict:
        """Prepare result for JSON output."""
        # Convert date objects to strings
        json_result = result.copy()

        if isinstance(json_result.get("analysis_date"), date):
            json_result["analysis_date"] = json_result["analysis_date"].isoformat()

        if json_result.get("basic_data") and isinstance(json_result["basic_data"].get("date"), date):
            json_result["basic_data"]["date"] = json_result["basic_data"]["date"].isoformat()

        return json_result


# Typer commands
def ensemble_analyze_command(
    ticker: str = typer.Argument(..., help="Stock ticker symbol"),
    strategy: str = typer.Option(None, "--strategy", "-s", help="Strategy name"),
    perfect_ticker: str = typer.Option(None, "--perfect-ticker", "-p", help="Perfect case ticker"),
    perfect_date: str = typer.Option(None, "--perfect-date", "-d", help="Perfect case date (YYYY-MM-DD)"),
    output: str = typer.Option("table", "--output", "-o", help="Output format (table/json)"),
) -> None:
    """
    Analyze a stock with all models and methods.

    Example:
        stock-scorer ensemble-analyze 000001 --strategy "均线多头"
    """
    cmd = EnsembleCommand()
    asyncio.run(cmd.analyze_stock(ticker, strategy, perfect_ticker, perfect_date, output))


def ensemble_batch_command(
    strategy: str = typer.Argument(..., help="Strategy name"),
    limit: int = typer.Option(10, "--limit", "-l", help="Maximum number of stocks"),
    output: str = typer.Option("table", "--output", "-o", help="Output format (table/json)"),
) -> None:
    """
    Batch analyze stocks from a strategy.

    Example:
        stock-scorer ensemble-batch "均线多头" --limit 10
    """
    cmd = EnsembleCommand()
    asyncio.run(cmd.batch_analyze_strategy(strategy, limit, output))
