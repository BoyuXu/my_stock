"""Stock scoring CLI commands."""

import asyncio

import typer
from rich import print as rprint
from rich.console import Console
from rich.table import Table

from src.data_access.knowledge_docs import KnowledgeDocService
from src.data_access.stock_data import StockDataService
from src.llm_providers.ollama_provider import OllamaProvider
from src.llm_providers.openai_provider import OpenAIProvider
from src.models.config import LLMProviderConfig
from src.scoring.scorer import ScoringService
from src.utils.config_loader import load_app_config, load_database_config
from src.utils.exceptions import (
    NoKnowledgeDocsError,
    TickerNotFoundError,
)

console = Console()


def score_command(
    ticker: str = typer.Argument(..., help="Stock ticker symbol (e.g., AAPL)"),
    models: str | None = typer.Option(
        None, "--models", "-m", help="Comma-separated models to use (gpt,gemini,qwen,ollama)"
    ),
    days: int = typer.Option(30, "--days", "-d", help="Days of historical data"),
    output: str = typer.Option("table", "--output", "-o", help="Output format (table, json, csv)"),
    use_rag: bool = typer.Option(
        False, "--rag", help="Use RAG for knowledge retrieval (recommended for many docs)"
    ),
    embedding_type: str = typer.Option(
        "huggingface",
        "--embedding",
        "-e",
        help="Embedding type: openai or huggingface (default: huggingface, free)",
    ),
    enable_technical: bool = typer.Option(
        False,
        "--technical",
        "-t",
        help="Enable technical analysis (K-line charts + indicators)",
    ),
    technical_weight: float = typer.Option(
        0.3,
        "--tech-weight",
        help="Weight for technical analysis (0.0-1.0), e.g., 0.3 = 30%",
    ),
) -> None:
    """Score a single stock with optional technical analysis."""
    try:
        # Load configuration
        app_config = load_app_config()
        db_config = load_database_config()

        # Initialize vector store if RAG is enabled
        vector_store = None
        slang_mapper = None
        if use_rag:
            try:
                from src.data_access.vector_store import KnowledgeVectorStore

                rprint("🔍 [cyan]Initializing RAG vector store...[/cyan]")

                vector_store = KnowledgeVectorStore(
                    embedding_type=embedding_type,
                    openai_api_key=app_config.openai_api_key
                    if embedding_type == "openai"
                    else None,
                )

                # Show vector store stats
                stats = vector_store.get_stats()
                rprint(
                    f"   Vector store loaded: {stats['total_chunks']} chunks "
                    f"from {stats['unique_documents']} documents"
                )

                # Load slang mapper if available
                try:
                    from pathlib import Path
                    from src.knowledge_processor.slang_mapper import SlangMapper

                    knowledge_doc_path = Path.cwd() / "knowledge_doc"
                    slang_file = knowledge_doc_path / "黑话映射.docx"

                    if slang_file.exists():
                        rprint("📖 [cyan]Loading trading slang dictionary...[/cyan]")
                        slang_mapper = SlangMapper()
                        slang_mapper.parse_mapping_file(slang_file)
                        rprint(f"   Loaded {len(slang_mapper.mappings)} trading terms")
                    else:
                        rprint(
                            "⚠️  [yellow]Slang mapping file not found (optional)[/yellow]"
                        )
                except Exception as e:
                    rprint(f"⚠️  [yellow]Failed to load slang mapper: {e}[/yellow]")

            except Exception as e:
                rprint(f"⚠️  [yellow]Failed to initialize RAG: {e}[/yellow]")
                rprint("   Falling back to traditional knowledge injection")
                use_rag = False
                vector_store = None

        # Initialize services
        stock_service = StockDataService(db_config)
        doc_service = KnowledgeDocService(vector_store=vector_store, enable_rag=use_rag)

        # Initialize LLM providers
        llm_providers = {}

        # OpenAI GPT
        if app_config.openai_api_key:
            openai_config = LLMProviderConfig(
                provider="openai",
                api_key=app_config.openai_api_key,
                model_name="gpt-4-turbo",
            )
            llm_providers["gpt"] = OpenAIProvider(openai_config)

        # Ollama (local models)
        # Try to connect to Ollama if available
        try:
            ollama_config = LLMProviderConfig(
                provider="ollama",
                api_key="ollama",
                model_name="llama3",  # Default model
            )
            llm_providers["ollama"] = OllamaProvider(ollama_config)
            rprint("ℹ️  [cyan]Ollama detected - local model available[/cyan]")
        except Exception:
            # Ollama not available, skip silently
            pass

        if not llm_providers:
            rprint("❌ [red]Error:[/red] No LLM providers configured")
            rprint("   Please either:")
            rprint("   1. Set OPENAI_API_KEY in .env file")
            rprint("   2. Install and run Ollama: brew install ollama && ollama pull llama3")
            raise typer.Exit(1)

        # Parse models
        selected_models = None
        if models:
            selected_models = [m.strip() for m in models.split(",")]

        # Validate technical_weight
        if not 0.0 <= technical_weight <= 1.0:
            rprint(f"❌ [red]Error:[/red] technical_weight must be between 0.0 and 1.0")
            raise typer.Exit(1)

        # Initialize scoring service
        scoring_service = ScoringService(
            llm_providers=llm_providers,
            stock_data_service=stock_service,
            knowledge_doc_service=doc_service,
            vector_store=vector_store,
            use_rag=use_rag,
            enable_technical_analysis=enable_technical,
            technical_weight=technical_weight,
            slang_mapper=slang_mapper,
        )

        # Score stock
        rprint(f"📊 Scoring {ticker.upper()}...")

        results = asyncio.run(
            scoring_service.score_single_stock(
                ticker=ticker.upper(),
                models=selected_models,
                stock_data_days=days,
            )
        )

        # Display results
        if output == "table":
            _display_results_table(results)
        elif output == "json":
            import json

            output_data = [
                {
                    "ticker": r.ticker,
                    "model": r.model_used,
                    "score": r.score,
                    "reasoning": r.reasoning,
                    "strengths": r.strengths,
                    "concerns": r.concerns,
                }
                for r in results
            ]
            print(json.dumps(output_data, indent=2))
        elif output == "csv":
            import csv
            import sys

            writer = csv.writer(sys.stdout)
            writer.writerow(["ticker", "model", "score", "reasoning", "response_time_ms"])
            for r in results:
                writer.writerow(
                    [
                        r.ticker,
                        r.model_used,
                        r.score,
                        r.reasoning[:100] + "...",
                        r.llm_response_time_ms,
                    ]
                )

    except TickerNotFoundError as e:
        rprint(f"❌ [red]Error:[/red] {e}")
        rprint("   Please check the ticker symbol is correct")
        raise typer.Exit(1)
    except NoKnowledgeDocsError as e:
        rprint(f"❌ [red]Error:[/red] {e}")
        rprint("   Please add knowledge documents first using: docs-add")
        raise typer.Exit(1)
    except Exception as e:
        rprint(f"❌ [red]Unexpected error:[/red] {e}")
        import traceback

        traceback.print_exc()
        raise typer.Exit(1)


def _display_results_table(results: list) -> None:
    """Display scoring results in a table."""
    # Summary table
    table = Table(title="Stock Scoring Results")
    table.add_column("Model", style="cyan")
    table.add_column("Score", justify="right", style="yellow")
    table.add_column("Time (ms)", justify="right")

    for result in results:
        score_color = "green" if result.score >= 70 else "yellow" if result.score >= 50 else "red"
        table.add_row(
            result.model_used,
            f"[{score_color}]{result.score}/100[/{score_color}]",
            str(result.llm_response_time_ms),
        )

    console.print(table)

    # Detailed analysis for best score
    if results:
        best = results[0]
        rprint(f"\n[bold]Best Score: {best.score}/100 ({best.model_used})[/bold]")
        rprint("\n[bold]Reasoning:[/bold]")
        rprint(f"{best.reasoning}\n")

        if best.strengths:
            rprint("[bold green]Strengths:[/bold green]")
            for strength in best.strengths:
                rprint(f"  ✓ {strength}")

        if best.concerns:
            rprint("\n[bold yellow]Concerns:[/bold yellow]")
            for concern in best.concerns:
                rprint(f"  ⚠ {concern}")

        # Display technical analysis info if available
        if best.metadata and "technical_analysis" in best.metadata:
            tech_data = best.metadata["technical_analysis"]
            if tech_data["enabled"]:
                rprint("\n[bold cyan]Technical Analysis:[/bold cyan]")
                rprint(
                    f"  Fundamental Score: {tech_data['fundamental_score']}/100"
                )
                rprint(f"  Technical Score: {tech_data['technical_score']}/100")
                rprint(f"  Combined Score: {tech_data['combined_score']}/100")

                # Display chart path
                if tech_data.get("chart_path"):
                    rprint(f"\n📊 [bold]K-line Chart:[/bold] {tech_data['chart_path']}")

                # Display technical signals
                if tech_data.get("signals"):
                    signals = tech_data["signals"]
                    if signals.get("buy") and signals["buy"] != ["无明显信号"]:
                        rprint("\n[bold green]Buy Signals:[/bold green]")
                        for signal in signals["buy"]:
                            rprint(f"  ▲ {signal}")
                    if signals.get("sell") and signals["sell"] != ["无明显信号"]:
                        rprint("\n[bold yellow]Sell Signals:[/bold yellow]")
                        for signal in signals["sell"]:
                            rprint(f"  ▼ {signal}")
