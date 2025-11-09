"""CLI command for backtesting with detailed top 10 recommendations."""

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


class BacktestTop10Command(LoggerMixin):
    """Backtest command with detailed top 10 recommendations."""

    def __init__(self):
        """Initialize backtest top 10 command."""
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

    async def run_backtest_top10(
        self,
        strategy: str,
        scoring_date: str,
        holding_days: int = 30,
        limit: int = 20,
        output_file: str | None = None,
    ):
        """
        Run backtest and generate detailed top 10 recommendations.

        Args:
            strategy: Strategy name
            scoring_date: Date to score stocks (YYYY-MM-DD)
            holding_days: Days to track performance after scoring
            limit: Maximum number of stocks to backtest
            output_file: Optional output file path for JSON results
        """
        console.print(
            Panel(
                f"[bold]回测并生成Top 10推荐[/bold]\n\n"
                f"战法: {strategy}\n"
                f"评分日期: {scoring_date}\n"
                f"持仓周期: {holding_days} 天\n"
                f"分析股票数: {limit}",
                title="回测配置",
                border_style="blue",
            )
        )

        # Parse date
        scoring_date_obj = datetime.strptime(scoring_date, "%Y-%m-%d").date()

        # Create services
        console.print("\n[bold]初始化服务...[/bold]\n")
        backtest_engine, stock_data_service = self._create_services()

        try:
            # Run backtest with progress indicator
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
            ) as progress:
                task = progress.add_task(
                    f"正在回测 {strategy}...", total=None
                )

                result = await backtest_engine.backtest_strategy_selection(
                    strategy_name=strategy,
                    scoring_date=scoring_date_obj,
                    holding_period_days=holding_days,
                    limit=limit,
                )

                progress.update(task, completed=True)

            # Display overall results
            console.print("\n")
            self._display_overall_results(result)

            # Extract and display top 10
            console.print("\n")
            top10 = self._extract_top10_by_score(result)
            self._display_top10_recommendations(top10, scoring_date)

            # Save to file if requested
            if output_file:
                output_data = {
                    "backtest_summary": {
                        "strategy": strategy,
                        "scoring_date": scoring_date,
                        "holding_days": holding_days,
                        "overall_performance": result["overall_performance"],
                        "model_effectiveness": result["model_effectiveness"],
                    },
                    "top10_recommendations": top10,
                    "full_results": result,
                }

                with open(output_file, "w", encoding="utf-8") as f:
                    json.dump(output_data, f, indent=2, ensure_ascii=False, default=str)

                console.print(f"\n[green]✓[/green] 完整结果已保存到 {output_file}")

        except Exception as e:
            console.print(f"\n[red]✗[/red] 回测失败: {e}")
            import traceback
            console.print(traceback.format_exc())
            raise
        finally:
            stock_data_service.close()

    def _display_overall_results(self, result: dict):
        """Display overall backtest results."""
        info = result["backtest_info"]
        overall = result["overall_performance"]
        effectiveness = result["model_effectiveness"]

        # Overview
        overview_table = Table(title="回测概览", show_header=False)
        overview_table.add_column("指标", style="cyan")
        overview_table.add_column("数值", style="white")

        overview_table.add_row("战法名称", info["strategy_name"])
        overview_table.add_row("评分日期", info["scoring_date"])
        overview_table.add_row("持仓周期", f"{info['holding_period_days']} 天")
        overview_table.add_row("分析股票数", str(info["total_stocks_analyzed"]))

        console.print(overview_table)
        console.print()

        # Performance
        perf_table = Table(title="整体表现", show_header=False)
        perf_table.add_column("指标", style="cyan")
        perf_table.add_column("数值", style="yellow")

        perf_table.add_row("平均收益率", f"{overall['avg_return_pct']:.2f}%")
        perf_table.add_row("中位数收益率", f"{overall['median_return_pct']:.2f}%")
        perf_table.add_row("最大收益", f"[green]{overall['max_return_pct']:.2f}%[/green]")
        perf_table.add_row("最小收益", f"[red]{overall['min_return_pct']:.2f}%[/red]")
        perf_table.add_row(
            "胜率",
            f"{overall['win_rate_pct']:.1f}% ({overall['winning_stocks']}/{info['total_stocks_analyzed']})",
        )

        console.print(perf_table)
        console.print()

        # Model effectiveness
        eff_table = Table(title="模型有效性", show_header=False)
        eff_table.add_column("指标", style="cyan")
        eff_table.add_column("数值", style="magenta")

        eff_table.add_row(
            "评分-收益相关性",
            f"{effectiveness['score_return_correlation']:.3f}",
        )

        if effectiveness["high_score_avg_return"]:
            eff_table.add_row(
                "高分股票平均收益 (≥75)",
                f"{effectiveness['high_score_avg_return']:.2f}%",
            )

        console.print(eff_table)

    def _extract_top10_by_score(self, result: dict) -> list[dict]:
        """Extract top 10 stocks sorted by ensemble score."""
        all_results = result.get("all_results", [])

        # Sort by ensemble score descending
        sorted_stocks = sorted(
            all_results,
            key=lambda x: x.get("ensemble_score", 0),
            reverse=True,
        )

        # Take top 10
        top10 = sorted_stocks[:10]

        return top10

    def _display_top10_recommendations(self, top10: list[dict], scoring_date: str):
        """Display detailed top 10 recommendations."""
        console.print(
            Panel(
                f"[bold green]基于 {scoring_date} 的多模型AI分析\nTop 10 推荐股票[/bold green]",
                border_style="green",
            )
        )
        console.print()

        for idx, stock in enumerate(top10, 1):
            self._display_single_recommendation(idx, stock)
            if idx < len(top10):
                console.print("\n" + "─" * 80 + "\n")

    def _display_single_recommendation(self, rank: int, stock: dict):
        """Display detailed recommendation for a single stock."""
        ticker = stock.get("ticker", "N/A")
        score = stock.get("ensemble_score", 0)
        confidence = stock.get("confidence", 0)
        recommendation = stock.get("recommendation", "")
        model_agreement = stock.get("model_agreement", "unknown")

        # Actual performance
        pct_return = stock.get("pct_return", 0)
        entry_price = stock.get("entry_price", 0)
        exit_price = stock.get("exit_price", 0)
        max_gain = stock.get("max_gain_pct", 0)
        max_drawdown = stock.get("max_drawdown_pct", 0)

        # Header
        console.print(
            f"[bold cyan]#{rank}. {ticker}[/bold cyan] "
            f"[yellow]评分: {score:.1f}/100[/yellow] "
            f"[dim]置信度: {confidence:.0f}%[/dim]"
        )
        console.print()

        # Recommendation
        console.print(f"[bold]💡 推荐评级:[/bold] {recommendation}")
        console.print()

        # Performance metrics
        perf_color = "green" if pct_return > 0 else "red"
        console.print(f"[bold]📊 实际表现 (后30天):[/bold]")
        console.print(f"  • 入场价格: ¥{entry_price:.2f}")
        console.print(f"  • 出场价格: ¥{exit_price:.2f}")
        console.print(f"  • 收益率: [{perf_color}]{pct_return:+.2f}%[/{perf_color}]")
        if max_gain:
            console.print(f"  • 最大涨幅: [green]{max_gain:+.2f}%[/green]")
        if max_drawdown:
            console.print(f"  • 最大回撤: [red]{max_drawdown:+.2f}%[/red]")
        console.print()

        # Model agreement
        agreement_emoji = "✓" if model_agreement == "high" else "~"
        console.print(f"[bold]🤖 模型一致性:[/bold] {agreement_emoji} {model_agreement}")
        console.print()

        # Recommendation reasoning
        console.print(f"[bold]📝 推荐理由:[/bold]")
        reasoning = self._generate_recommendation_reasoning(stock)
        for line in reasoning:
            console.print(f"  {line}")

    def _generate_recommendation_reasoning(self, stock: dict) -> list[str]:
        """Generate detailed recommendation reasoning."""
        reasons = []

        score = stock.get("ensemble_score", 0)
        confidence = stock.get("confidence", 0)
        model_agreement = stock.get("model_agreement", "unknown")
        pct_return = stock.get("pct_return", 0)

        # Score-based reasoning
        if score >= 75:
            reasons.append("✓ 多维度评分优秀 (≥75分)，表明该股票在技术面和基本面均表现出色")
        elif score >= 60:
            reasons.append("✓ 综合评分良好 (60-75分)，具备一定的投资价值")

        # Confidence reasoning
        if confidence >= 80:
            reasons.append(f"✓ 分析置信度高 ({confidence:.0f}%)，数据充分，结论可靠")
        elif confidence >= 60:
            reasons.append(f"~ 分析置信度中等 ({confidence:.0f}%)，建议结合其他因素判断")

        # Model agreement reasoning
        if model_agreement == "high":
            reasons.append("✓ 多个AI模型高度一致，增强了推荐的可靠性")
        elif model_agreement == "medium":
            reasons.append("~ 模型间存在一定分歧，建议谨慎评估")

        # Performance-based reasoning (validation)
        if pct_return > 10:
            reasons.append(f"[green]✓ 回测验证: 实际收益优秀 ({pct_return:+.2f}%)，模型预测准确[/green]")
        elif pct_return > 5:
            reasons.append(f"[green]✓ 回测验证: 实际收益良好 ({pct_return:+.2f}%)，符合预期[/green]")
        elif pct_return > 0:
            reasons.append(f"[yellow]~ 回测验证: 小幅盈利 ({pct_return:+.2f}%)，表现一般[/yellow]")
        else:
            reasons.append(f"[red]✗ 回测验证: 出现亏损 ({pct_return:+.2f}%)，需要警惕[/red]")

        # Max gain/drawdown reasoning
        max_gain = stock.get("max_gain_pct", 0)
        max_drawdown = stock.get("max_drawdown_pct", 0)

        if max_gain and max_gain > 15:
            reasons.append(f"✓ 持仓期内最高涨幅达 {max_gain:+.2f}%，显示较强上涨潜力")

        if max_drawdown and abs(max_drawdown) > 10:
            reasons.append(f"⚠ 最大回撤 {max_drawdown:+.2f}%，注意风险控制和止损")

        # Investment suggestion
        if score >= 75 and pct_return > 5 and model_agreement == "high":
            reasons.append("\n[bold green]💰 投资建议: 强烈推荐，可考虑重点关注[/bold green]")
        elif score >= 60 and pct_return > 0:
            reasons.append("\n[bold yellow]💰 投资建议: 可适量配置，建议设置止损[/bold yellow]")
        elif pct_return <= 0:
            reasons.append("\n[bold red]💰 投资建议: 需谨慎评估，虽然评分较高但实际表现欠佳[/bold red]")

        return reasons


# Typer command
def backtest_top10_command(
    strategy: str = typer.Argument(..., help="战法名称"),
    scoring_date: str = typer.Argument(..., help="评分日期 (YYYY-MM-DD)"),
    holding_days: int = typer.Option(30, "--days", "-d", help="持仓天数"),
    limit: int = typer.Option(20, "--limit", "-l", help="最多分析股票数"),
    output: str = typer.Option(None, "--output", "-o", help="输出JSON文件路径"),
) -> None:
    """
    回测战法并生成Top 10详细推荐。

    对战法选出的股票进行多模型评分，追踪实际表现，
    并为评分最高的Top 10股票生成详细的投资建议和推荐理由。

    示例:
        stock-scorer backtest-top10 "少妇战法" 2024-09-01 --days 30 --limit 20
    """
    cmd = BacktestTop10Command()
    asyncio.run(cmd.run_backtest_top10(strategy, scoring_date, holding_days, limit, output))
