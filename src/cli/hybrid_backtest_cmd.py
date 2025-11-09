"""Hybrid backtest command: Local model for screening + Online models for refinement."""

import asyncio
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import typer
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

from src.data_access.knowledge_docs import KnowledgeDocService
from src.data_access.stock_data import StockDataService
from src.data_access.strategy_data import StrategyDataService
from src.data_access.vector_store import KnowledgeVectorStore
from src.llm_providers.deepseek_provider import DeepSeekProvider
from src.llm_providers.ollama_provider import OllamaProvider
from src.llm_providers.qwen_provider import QwenProvider
from src.ml_scoring.feature_scorer import MLFeatureScorer
from src.models.config import AppConfig, LLMProviderConfig
from src.scoring.hybrid_scorer import HybridScorer
from src.utils.logging import setup_logging

console = Console()
app = typer.Typer()


def _format_pct(value: float | None) -> str:
    """Format percentage value."""
    if value is None:
        return "N/A"
    sign = "+" if value > 0 else ""
    return f"{sign}{value:.2f}%"


def _format_score(value: float | None) -> str:
    """Format score value."""
    if value is None:
        return "N/A"
    return f"{value:.1f}/100"


def _format_confidence(value: float | None) -> str:
    """Format confidence value."""
    if value is None:
        return "N/A"
    return f"{value:.0f}%"


async def _calculate_backtest_metrics(
    ticker: str,
    scoring_date: date,
    days: int,
    stock_service: StockDataService,
) -> dict[str, Any]:
    """Calculate backtest performance metrics for a stock."""
    # Entry: next trading day after scoring
    entry_date = scoring_date + timedelta(days=1)
    exit_date = scoring_date + timedelta(days=days)

    # Get price data
    price_data = await stock_service.get_stock_data(
        ticker, days=days + 10, end_date=exit_date
    )

    if not price_data:
        return {}

    # Find entry and exit prices
    entry_price = None
    exit_price = None
    max_price = None
    min_price = None

    for data in price_data:
        if data.date >= entry_date and entry_price is None:
            entry_price = data.close
        if data.date >= entry_date:
            if max_price is None or data.high > max_price:
                max_price = data.high
            if min_price is None or data.low < min_price:
                min_price = data.low
        if data.date >= exit_date and exit_price is None:
            exit_price = data.close
            break

    if not entry_price or not exit_price:
        return {}

    # Calculate metrics
    returns = (exit_price - entry_price) / entry_price * 100
    max_gain = (max_price - entry_price) / entry_price * 100 if max_price else None
    max_drawdown = (min_price - entry_price) / entry_price * 100 if min_price else None

    return {
        "entry_price": entry_price,
        "exit_price": exit_price,
        "returns": returns,
        "max_gain": max_gain,
        "max_drawdown": max_drawdown,
    }


@app.command()
def hybrid_backtest(
    strategy_name: str = typer.Argument(..., help="Strategy name to backtest"),
    scoring_date_str: str = typer.Argument(..., help="Scoring date (YYYY-MM-DD)"),
    days: int = typer.Option(30, help="Holding period in days"),
    limit: int = typer.Option(20, help="Number of stocks to analyze"),
    top_n: int = typer.Option(10, help="Top N to show in results"),
    output_file: str = typer.Option(
        "hybrid_backtest_results.json", help="Output JSON file"
    ),
):
    """
    Hybrid backtest: Local model + RAG for screening, online models for top refinement.

    Stage 1: Local model (Ollama) with RAG scores ALL stocks
    Stage 2: Online models (DeepSeek/Qwen) refine top 20 only

    Example:
        stock-scorer hybrid-backtest "少妇战法" 2024-09-01 --days 30 --limit 20 --top-n 10
    """
    # Parse date
    try:
        scoring_date = datetime.strptime(scoring_date_str, "%Y-%m-%d").date()
    except ValueError:
        console.print("[red]❌ Invalid date format. Use YYYY-MM-DD[/red]")
        raise typer.Exit(1)

    # Display configuration
    config_panel = Panel(
        f"[bold]战法:[/bold] {strategy_name}\n"
        f"[bold]评分日期:[/bold] {scoring_date}\n"
        f"[bold]持仓周期:[/bold] {days} 天\n"
        f"[bold]分析股票数:[/bold] {limit}\n"
        f"[bold]Stage 1:[/bold] 本地模型 + RAG (所有股票)\n"
        f"[bold]Stage 2:[/bold] 在线模型 (Top 20精选)",
        title="混合回测配置",
        border_style="cyan",
    )
    console.print(config_panel)
    console.print()

    # Run backtest
    asyncio.run(
        _run_hybrid_backtest(
            strategy_name=strategy_name,
            scoring_date=scoring_date,
            days=days,
            limit=limit,
            top_n=top_n,
            output_file=output_file,
        )
    )


async def _run_hybrid_backtest(
    strategy_name: str,
    scoring_date: date,
    days: int,
    limit: int,
    top_n: int,
    output_file: str,
):
    """Run hybrid backtest with progress tracking."""
    setup_logging()

    # Initialize services
    console.print("[cyan]初始化服务...[/cyan]")
    app_config = AppConfig()
    db_config = app_config.get_database_config()

    stock_service = StockDataService(db_config)
    strategy_service = StrategyDataService(stock_service.engine)
    knowledge_service = KnowledgeDocService(stock_service.engine)

    # Initialize local model (Ollama)
    console.print("[cyan]初始化本地模型 (Ollama)...[/cyan]")
    try:
        local_config = LLMProviderConfig(
            provider="ollama",
            api_key="ollama",  # Dummy key
            model_name="qwen2.5:latest",
            temperature=0.7,
        )
        local_llm = OllamaProvider(local_config)
        console.print("✓ 本地模型已就绪")
    except Exception as e:
        console.print(f"[red]❌ 本地模型初始化失败: {e}[/red]")
        console.print("\n请确保 Ollama 已安装并运行:")
        console.print("  1. 下载: https://ollama.com/download")
        console.print("  2. 安装模型: ollama pull qwen2.5")
        console.print("  3. 启动服务: ollama serve")
        raise typer.Exit(1)

    # Initialize online models
    console.print("[cyan]初始化在线模型...[/cyan]")
    online_llms = {}

    if app_config.deepseek_api_key:
        try:
            deepseek_config = LLMProviderConfig(
                provider="deepseek",
                api_key=app_config.deepseek_api_key,
                model_name="deepseek-chat",
                temperature=0.3,
            )
            online_llms["deepseek"] = DeepSeekProvider(deepseek_config)
            console.print("✓ DeepSeek 已就绪")
        except Exception as e:
            console.print(f"[yellow]⚠ DeepSeek 初始化失败: {e}[/yellow]")

    if app_config.qwen_api_key:
        try:
            qwen_config = LLMProviderConfig(
                provider="qwen",
                api_key=app_config.qwen_api_key,
                model_name="qwen-plus",
                temperature=0.3,
            )
            online_llms["qwen"] = QwenProvider(qwen_config)
            console.print("✓ Qwen 已就绪")
        except Exception as e:
            console.print(f"[yellow]⚠ Qwen 初始化失败: {e}[/yellow]")

    if not online_llms:
        console.print("[yellow]⚠ 未配置在线模型，将仅使用本地模型评分[/yellow]")

    # Initialize RAG (optional)
    vector_store = None
    try:
        vector_store = KnowledgeVectorStore()
        console.print("✓ RAG 向量存储已启用")
    except Exception as e:
        console.print(f"[yellow]⚠ RAG 未启用: {e}[/yellow]")

    # Initialize ML scorer
    ml_scorer = MLFeatureScorer(strategy_service)
    console.print("✓ ML特征评分器已就绪")
    console.print()

    # Get stocks from strategy
    console.print(f"[cyan]获取 '{strategy_name}' 在 {scoring_date} 的选股结果...[/cyan]")
    tickers = await strategy_service.get_tickers_by_strategy(
        strategy_name, scoring_date, limit=limit
    )

    if not tickers:
        console.print(
            f"[red]❌ 未找到数据。请检查战法名称和日期是否正确。[/red]"
        )
        raise typer.Exit(1)

    console.print(f"✓ 找到 {len(tickers)} 只股票")
    console.print()

    # Initialize hybrid scorer
    hybrid_scorer = HybridScorer(
        local_llm=local_llm,
        online_llms=online_llms,
        stock_data_service=stock_service,
        strategy_data_service=strategy_service,
        knowledge_doc_service=knowledge_service,
        vector_store=vector_store,
        ml_feature_scorer=ml_scorer,
    )

    # Stage 1: Score all stocks with local model
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task(
            f"[cyan]Stage 1: 本地模型评分 ({len(tickers)} 只股票)...", total=None
        )
        stage1_results = await hybrid_scorer.score_all_stocks(
            tickers=tickers,
            scoring_date=scoring_date,
            stock_data_days=30,
        )
        progress.update(task, completed=True)

    console.print(f"✓ Stage 1 完成，平均本地评分: {sum(r.get('local_score', 0) for r in stage1_results) / len(stage1_results):.1f}")
    console.print()

    # Stage 2: Refine top 20 with online models
    top_20 = stage1_results[:20]

    if online_llms and top_20:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task(
                f"[cyan]Stage 2: 在线模型精炼 (Top 20)...", total=None
            )
            refined_results = await hybrid_scorer.refine_top_stocks(
                top_results=top_20,
                scoring_date=scoring_date,
                stock_data_days=30,
            )
            progress.update(task, completed=True)
    else:
        # No online models, use local scores as final
        refined_results = [
            {
                **r,
                "final_score": r.get("local_score", 0),
                "online_insights": None,
                "recommendation": r.get("local_recommendation", ""),
            }
            for r in top_20
        ]

    console.print(f"✓ Stage 2 完成")
    console.print()

    # Calculate backtest metrics
    console.print("[cyan]计算回测指标...[/cyan]")
    for result in refined_results:
        ticker = result["ticker"]
        metrics = await _calculate_backtest_metrics(
            ticker, scoring_date, days, stock_service
        )
        result["backtest"] = metrics

    # Display results
    _display_hybrid_results(
        results=refined_results[:top_n],
        strategy_name=strategy_name,
        scoring_date=scoring_date,
        days=days,
    )

    # Save to file
    import json

    output_path = Path(output_file)
    with output_path.open("w", encoding="utf-8") as f:
        json.dump(
            {
                "config": {
                    "strategy": strategy_name,
                    "scoring_date": str(scoring_date),
                    "holding_days": days,
                    "total_analyzed": len(tickers),
                    "stage1_model": "ollama/qwen2.5",
                    "stage2_models": list(online_llms.keys()) if online_llms else [],
                },
                "top_results": refined_results[:top_n],
                "all_results": refined_results,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    console.print(f"\n✓ 结果已保存到 [cyan]{output_file}[/cyan]")

    # Cleanup
    stock_service.close()


def _display_hybrid_results(
    results: list[dict[str, Any]],
    strategy_name: str,
    scoring_date: date,
    days: int,
):
    """Display hybrid backtest results."""
    console.print("\n" + "=" * 80)
    console.print(
        f"[bold cyan]混合模型分析结果 - {strategy_name} @ {scoring_date}[/bold cyan]"
    )
    console.print("=" * 80 + "\n")

    # Overall statistics
    avg_local = sum(r.get("local_score", 0) for r in results) / len(results)
    avg_final = sum(r.get("final_score", 0) for r in results) / len(results)

    backtest_returns = [
        r["backtest"]["returns"]
        for r in results
        if r.get("backtest") and "returns" in r["backtest"]
    ]

    if backtest_returns:
        avg_returns = sum(backtest_returns) / len(backtest_returns)
        win_rate = sum(1 for r in backtest_returns if r > 0) / len(backtest_returns) * 100

        stats_table = Table(title="整体表现", show_header=False, box=None)
        stats_table.add_column("指标", style="cyan")
        stats_table.add_column("值", style="green")
        stats_table.add_row("平均本地评分", f"{avg_local:.1f}/100")
        stats_table.add_row("平均最终评分", f"{avg_final:.1f}/100")
        stats_table.add_row("平均收益率", _format_pct(avg_returns))
        stats_table.add_row("胜率", f"{win_rate:.1f}%")
        console.print(stats_table)
        console.print()

    # Top N details
    console.print(f"[bold]━━━━━━━━━━━━━━━ Top {len(results)} 详细分析 ━━━━━━━━━━━━━━━[/bold]\n")

    for idx, result in enumerate(results, 1):
        ticker = result["ticker"]
        local_score = result.get("local_score", 0)
        final_score = result.get("final_score", 0)
        recommendation = result.get("recommendation", "")

        backtest = result.get("backtest", {})
        returns = backtest.get("returns")
        max_gain = backtest.get("max_gain")
        max_drawdown = backtest.get("max_drawdown")

        console.print(f"[bold cyan]#{idx}. {ticker}[/bold cyan]")
        console.print(f"  📊 本地评分: {_format_score(local_score)}")
        console.print(f"  🎯 最终评分: {_format_score(final_score)}")
        console.print(f"  💡 推荐: {recommendation}")

        if backtest:
            console.print(f"\n  📈 实际表现 (后{days}天):")
            console.print(f"     • 收益率: {_format_pct(returns)}")
            console.print(f"     • 最大涨幅: {_format_pct(max_gain)}")
            console.print(f"     • 最大回撤: {_format_pct(max_drawdown)}")

        # Show online insights if available
        online_insights = result.get("online_insights")
        if online_insights and online_insights.get("model_insights"):
            console.print(f"\n  🤖 在线模型洞察:")
            for model_name, insight in online_insights["model_insights"].items():
                if "score" in insight:
                    console.print(f"     • {model_name}: {_format_score(insight['score'])}")

            consensus = online_insights.get("consensus", "unknown")
            console.print(f"     • 市场共识: {consensus}")

        console.print("\n" + "─" * 80 + "\n")


if __name__ == "__main__":
    app()
