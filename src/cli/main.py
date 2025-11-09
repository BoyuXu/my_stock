"""Main CLI entry point for stock scorer."""

import asyncio
from pathlib import Path
from uuid import UUID

import typer
from rich import print as rprint
from rich.console import Console
from rich.table import Table

from src.cli.config_cmd import (
    config_show_command,
    config_test_db_command,
    config_test_llm_command,
    config_validate_command,
)
from src.cli.docs_cmd import (
    docs_import_command,
    docs_stats_command,
    slang_list_command,
    slang_search_command,
)
from src.cli.backtest_cmd import backtest_strategy_command
from src.cli.backtest_top10_cmd import backtest_top10_command
from src.cli.ensemble_cmd import ensemble_analyze_command, ensemble_batch_command
from src.cli.hybrid_backtest_cmd import hybrid_backtest
from src.cli.rag_cmd import rag_rebuild_command, rag_search_command, rag_status_command
from src.cli.score_cmd import score_command
from src.data_access.knowledge_docs import KnowledgeDocService
from src.utils.exceptions import (
    DocumentNotFoundError,
    DuplicateDocumentError,
    FileTooLargeError,
    UnsupportedFormatError,
)
from src.utils.logging import setup_logging

# Create Typer app
app = typer.Typer(
    name="stock-scorer",
    help="LLM-based stock scoring system",
    add_completion=False,
)

# Register scoring commands
app.command("score")(score_command)

# Register config commands
app.command("config-validate")(config_validate_command)
app.command("config-show")(config_show_command)
app.command("config-test-db")(config_test_db_command)
app.command("config-test-llm")(config_test_llm_command)

# Register RAG commands
app.command("rag-status")(rag_status_command)
app.command("rag-rebuild")(rag_rebuild_command)
app.command("rag-search")(rag_search_command)

# Register knowledge import commands
app.command("docs-import")(docs_import_command)
app.command("docs-stats")(docs_stats_command)
app.command("slang-list")(slang_list_command)
app.command("slang-search")(slang_search_command)

# Register ensemble commands
app.command("ensemble-analyze")(ensemble_analyze_command)
app.command("ensemble-batch")(ensemble_batch_command)

# Register backtest commands
app.command("backtest")(backtest_strategy_command)
app.command("backtest-top10")(backtest_top10_command)
app.command("hybrid-backtest")(hybrid_backtest)

# Setup console for rich output
console = Console()


@app.callback()
def main_callback(
    log_level: str = typer.Option(
        "INFO",
        "--log-level",
        "-l",
        help="Logging level (DEBUG, INFO, WARNING, ERROR)",
    ),
) -> None:
    """Stock scorer CLI - Score stocks using LLM analysis."""
    setup_logging(level=log_level)


# ===== Document Management Commands =====


@app.command("docs-add")
def docs_add(
    file_path: Path = typer.Argument(..., help="Path to knowledge document"),
    category: str | None = typer.Option(None, "--category", "-c", help="Document category"),
) -> None:
    """Add a new knowledge document."""
    try:
        doc_service = KnowledgeDocService()

        # Run async function
        doc = asyncio.run(
            doc_service.add_knowledge_document(file_path=file_path, category=category)
        )

        rprint(f"✅ [green]Successfully added document:[/green] {doc.filename}")
        rprint(f"   ID: {doc.id}")
        rprint(f"   Words: {doc.word_count:,}")
        rprint(f"   Size: {doc.file_size_bytes:,} bytes")
        if doc.category:
            rprint(f"   Category: {doc.category}")

    except FileNotFoundError as e:
        rprint(f"❌ [red]Error:[/red] {e}")
        raise typer.Exit(1)
    except UnsupportedFormatError as e:
        rprint(f"❌ [red]Error:[/red] {e}")
        rprint("   Supported formats: .txt, .md, .pdf, .docx")
        raise typer.Exit(1)
    except FileTooLargeError as e:
        rprint(f"❌ [red]Error:[/red] {e}")
        raise typer.Exit(1)
    except DuplicateDocumentError as e:
        rprint(f"❌ [red]Error:[/red] {e}")
        rprint("   This document has already been uploaded")
        raise typer.Exit(1)
    except Exception as e:
        rprint(f"❌ [red]Unexpected error:[/red] {e}")
        raise typer.Exit(1)


@app.command("docs-list")
def docs_list(
    all: bool = typer.Option(False, "--all", "-a", help="Include inactive documents"),
    category: str | None = typer.Option(None, "--category", "-c", help="Filter by category"),
) -> None:
    """List all knowledge documents."""
    try:
        doc_service = KnowledgeDocService()

        docs = asyncio.run(
            doc_service.list_knowledge_documents(active_only=not all, category=category)
        )

        if not docs:
            rprint("📄 No documents found")
            return

        # Create table
        table = Table(title=f"Knowledge Documents ({len(docs)} total)")
        table.add_column("ID", style="cyan")
        table.add_column("Filename", style="yellow")
        table.add_column("Category", style="magenta")
        table.add_column("Active", style="green")
        table.add_column("Words", justify="right", style="blue")
        table.add_column("Size", justify="right")

        for doc in docs:
            table.add_row(
                str(doc.id)[:8] + "...",
                doc.filename,
                doc.category or "-",
                "✓" if doc.is_active else "✗",
                f"{doc.word_count:,}",
                f"{doc.file_size_bytes:,}B",
            )

        console.print(table)

    except Exception as e:
        rprint(f"❌ [red]Error:[/red] {e}")
        raise typer.Exit(1)


@app.command("docs-show")
def docs_show(
    doc_id: str = typer.Argument(..., help="Document ID"),
) -> None:
    """Show details of a specific document."""
    try:
        doc_service = KnowledgeDocService()

        doc = asyncio.run(doc_service.get_knowledge_document(UUID(doc_id)))

        rprint("\n[bold]Document Details:[/bold]")
        rprint(f"  ID: {doc.id}")
        rprint(f"  Filename: {doc.filename}")
        rprint(f"  Format: {doc.format}")
        rprint(f"  Category: {doc.category or 'None'}")
        rprint(f"  Active: {'Yes' if doc.is_active else 'No'}")
        rprint(f"  Words: {doc.word_count:,}")
        rprint(f"  Size: {doc.file_size_bytes:,} bytes")
        rprint(f"  Uploaded: {doc.uploaded_at}")
        rprint(f"  File path: {doc.filepath}")
        rprint("\n[bold]Content Preview:[/bold]")
        preview = doc.content[:500] + "..." if len(doc.content) > 500 else doc.content
        rprint(f"{preview}\n")

    except DocumentNotFoundError as e:
        rprint(f"❌ [red]Error:[/red] {e}")
        raise typer.Exit(1)
    except ValueError:
        rprint("❌ [red]Error:[/red] Invalid document ID format")
        raise typer.Exit(1)
    except Exception as e:
        rprint(f"❌ [red]Error:[/red] {e}")
        raise typer.Exit(1)


@app.command("docs-activate")
def docs_activate(
    doc_id: str = typer.Argument(..., help="Document ID"),
) -> None:
    """Activate a document."""
    try:
        doc_service = KnowledgeDocService()

        doc = asyncio.run(doc_service.update_knowledge_document(UUID(doc_id), is_active=True))

        rprint(f"✅ [green]Activated document:[/green] {doc.filename}")

    except DocumentNotFoundError as e:
        rprint(f"❌ [red]Error:[/red] {e}")
        raise typer.Exit(1)
    except Exception as e:
        rprint(f"❌ [red]Error:[/red] {e}")
        raise typer.Exit(1)


@app.command("docs-deactivate")
def docs_deactivate(
    doc_id: str = typer.Argument(..., help="Document ID"),
) -> None:
    """Deactivate a document."""
    try:
        doc_service = KnowledgeDocService()

        doc = asyncio.run(doc_service.update_knowledge_document(UUID(doc_id), is_active=False))

        rprint(f"✅ [green]Deactivated document:[/green] {doc.filename}")

    except DocumentNotFoundError as e:
        rprint(f"❌ [red]Error:[/red] {e}")
        raise typer.Exit(1)
    except Exception as e:
        rprint(f"❌ [red]Error:[/red] {e}")
        raise typer.Exit(1)


@app.command("docs-delete")
def docs_delete(
    doc_id: str = typer.Argument(..., help="Document ID"),
    force: bool = typer.Option(False, "--force", "-f", help="Skip confirmation prompt"),
) -> None:
    """Delete a document."""
    try:
        doc_service = KnowledgeDocService()

        # Get document first
        doc = asyncio.run(doc_service.get_knowledge_document(UUID(doc_id)))

        # Confirm deletion
        if not force:
            confirm = typer.confirm(f"Are you sure you want to delete '{doc.filename}'?")
            if not confirm:
                rprint("Deletion cancelled")
                return

        asyncio.run(doc_service.delete_knowledge_document(UUID(doc_id)))

        rprint(f"✅ [green]Deleted document:[/green] {doc.filename}")

    except DocumentNotFoundError as e:
        rprint(f"❌ [red]Error:[/red] {e}")
        raise typer.Exit(1)
    except Exception as e:
        rprint(f"❌ [red]Error:[/red] {e}")
        raise typer.Exit(1)


def run() -> None:
    """Entry point for CLI."""
    app()


if __name__ == "__main__":
    run()
