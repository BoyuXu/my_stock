"""Document management CLI commands."""

from pathlib import Path

import typer
from rich import print as rprint
from rich.console import Console
from rich.table import Table

from src.data_access.vector_store import KnowledgeVectorStore
from src.knowledge_processor.import_service import DocumentImportService
from src.utils.config_loader import load_app_config

console = Console()


def docs_import_command(
    force: bool = typer.Option(False, "--force", help="Force re-import all documents"),
    embedding: str = typer.Option(
        "huggingface", "--embedding", "-e", help="Embedding type: openai or huggingface"
    ),
) -> None:
    """Import all knowledge documents from knowledge_doc/ folder into RAG system."""
    try:
        app_config = load_app_config()

        # Initialize vector store
        rprint("🔍 [cyan]Initializing vector store...[/cyan]")
        vector_store = KnowledgeVectorStore(
            embedding_type=embedding,
            openai_api_key=app_config.openai_api_key if embedding == "openai" else None,
        )

        # Clear existing data if force flag is set
        if force:
            rprint("⚠️  [yellow]Force mode: Clearing existing vector store...[/yellow]")
            vector_store.clear_all()

        # Show current stats
        stats_before = vector_store.get_stats()
        rprint(
            f"📊 Current vector store: {stats_before['total_chunks']} chunks "
            f"from {stats_before['unique_documents']} documents"
        )

        # Initialize import service
        import_service = DocumentImportService(vector_store=vector_store)

        # Determine knowledge_doc path (relative to project root)
        knowledge_doc_path = Path.cwd() / "knowledge_doc"

        if not knowledge_doc_path.exists():
            rprint(f"❌ [red]Error:[/red] Knowledge folder not found: {knowledge_doc_path}")
            rprint("   Please ensure knowledge_doc/ folder exists in project root")
            raise typer.Exit(1)

        rprint(f"📁 Importing documents from: {knowledge_doc_path}")
        rprint("")

        # Import all documents
        results = import_service.import_folder(knowledge_doc_path)

        # Display results
        rprint("\n✅ [green]Import Complete![/green]\n")

        # Summary table
        table = Table(title="Import Summary")
        table.add_column("Metric", style="cyan")
        table.add_column("Value", justify="right", style="yellow")

        table.add_row("Total Files", str(results["total_files"]))
        table.add_row("Processed Successfully", str(results["processed"]))
        table.add_row("Failed", str(results["failed"]), style="red" if results["failed"] > 0 else "green")
        table.add_row("Total Chunks Created", str(results["total_chunks"]))
        table.add_row("Slang Terms Parsed", str(results["slang_terms"]))
        table.add_row("Duration (ms)", str(results["duration_ms"]))

        console.print(table)

        # Show updated stats
        stats_after = vector_store.get_stats()
        rprint(
            f"\n📊 Updated vector store: {stats_after['total_chunks']} chunks "
            f"from {stats_after['unique_documents']} documents"
        )
        rprint(
            f"   Added {stats_after['total_chunks'] - stats_before['total_chunks']} new chunks"
        )

        # Display errors if any
        if results["errors"]:
            rprint(f"\n⚠️  [yellow]Warnings/Errors ({len(results['errors'])}):[/yellow]")
            for error in results["errors"][:10]:  # Show first 10
                rprint(f"   • {error}")
            if len(results["errors"]) > 10:
                rprint(f"   ... and {len(results['errors']) - 10} more")

        rprint("\n🎉 Knowledge base is ready for use with --rag flag!")
        rprint(
            f"   Example: .venv/bin/python -m src.cli.main score AAPL --rag --technical"
        )

    except Exception as e:
        rprint(f"❌ [red]Import failed:[/red] {e}")
        import traceback

        traceback.print_exc()
        raise typer.Exit(1)


def docs_stats_command() -> None:
    """Display knowledge base statistics."""
    try:
        app_config = load_app_config()

        # Initialize vector store (detect embedding type from existing DB)
        try:
            vector_store = KnowledgeVectorStore(
                embedding_type="huggingface",  # Default
                openai_api_key=app_config.openai_api_key,
            )
        except Exception:
            # Try openai if huggingface fails
            vector_store = KnowledgeVectorStore(
                embedding_type="openai", openai_api_key=app_config.openai_api_key
            )

        stats = vector_store.get_stats()

        if stats["total_chunks"] == 0:
            rprint("📊 [yellow]Knowledge base is empty[/yellow]")
            rprint("   Run 'docs-import' to import documents")
            return

        rprint("\n📊 [bold]Knowledge Base Statistics[/bold]\n")

        table = Table()
        table.add_column("Metric", style="cyan")
        table.add_column("Value", justify="right", style="yellow")

        table.add_row("Total Documents", str(stats["unique_documents"]))
        table.add_row("Total Chunks", str(stats["total_chunks"]))
        table.add_row("Average Chunk Size", f"{stats['avg_chunk_size']:.0f} chars")

        console.print(table)

        # Document breakdown
        if stats.get("documents_by_category"):
            rprint("\n📁 [bold]Documents by Category:[/bold]")
            for category, count in stats["documents_by_category"].items():
                rprint(f"   • {category}: {count}")

    except Exception as e:
        rprint(f"❌ [red]Error:[/red] {e}")
        raise typer.Exit(1)


def slang_list_command(
    category: str = typer.Option(None, "--category", "-c", help="Filter by category")
) -> None:
    """List all trading slang/jargon terms."""
    try:
        # Load slang mapper
        knowledge_doc_path = Path.cwd() / "knowledge_doc"
        slang_file = knowledge_doc_path / "黑话映射.docx"

        if not slang_file.exists():
            rprint(f"❌ [red]Error:[/red] Slang mapping file not found: {slang_file}")
            raise typer.Exit(1)

        from src.knowledge_processor.slang_mapper import SlangMapper

        slang_mapper = SlangMapper()
        slang_mapper.parse_mapping_file(slang_file)

        rprint(f"\n📖 [bold]Trading Slang Dictionary[/bold] ({len(slang_mapper.mappings)} terms)\n")

        # Filter by category if specified
        if category:
            terms_to_show = slang_mapper.get_category_terms(category)
            if not terms_to_show:
                rprint(f"⚠️  [yellow]No terms found in category: {category}[/yellow]")
                rprint(f"   Available categories: {list(slang_mapper.categories.keys())}")
                return
        else:
            terms_to_show = list(slang_mapper.mappings.keys())

        # Display by category
        for cat_name in slang_mapper.categories:
            if category and cat_name != category:
                continue

            cat_terms = slang_mapper.get_category_terms(cat_name)
            if not cat_terms:
                continue

            rprint(f"[bold cyan]## {cat_name}[/bold cyan]")
            for term in cat_terms:
                mapping = slang_mapper.mappings[term]
                definition = mapping["definition"]
                rprint(f"  • [yellow]{term}[/yellow]: {definition}")

                if mapping.get("aliases"):
                    rprint(f"    别名: {', '.join(mapping['aliases'])}")
            rprint("")

    except Exception as e:
        rprint(f"❌ [red]Error:[/red] {e}")
        import traceback

        traceback.print_exc()
        raise typer.Exit(1)


def slang_search_command(term: str = typer.Argument(..., help="Term to search")) -> None:
    """Search for a specific slang term."""
    try:
        # Load slang mapper
        knowledge_doc_path = Path.cwd() / "knowledge_doc"
        slang_file = knowledge_doc_path / "黑话映射.docx"

        if not slang_file.exists():
            rprint(f"❌ [red]Error:[/red] Slang mapping file not found: {slang_file}")
            raise typer.Exit(1)

        from src.knowledge_processor.slang_mapper import SlangMapper

        slang_mapper = SlangMapper()
        slang_mapper.parse_mapping_file(slang_file)

        # Search for term
        definition = slang_mapper.get_definition(term)

        if definition:
            mapping = slang_mapper.mappings.get(term)
            if mapping:
                rprint(f"\n📖 [bold yellow]{term}[/bold yellow]")
                rprint(f"   定义: {mapping['definition']}")
                if mapping.get("supplementary"):
                    rprint(f"   补充: {mapping['supplementary']}")
                if mapping.get("aliases"):
                    rprint(f"   别名: {', '.join(mapping['aliases'])}")
                rprint(f"   类别: {mapping['category']}")
            else:
                rprint(f"\n📖 {term}: {definition}")
        else:
            rprint(f"⚠️  [yellow]Term not found: {term}[/yellow]")
            rprint("   Use 'slang-list' to see all available terms")

    except Exception as e:
        rprint(f"❌ [red]Error:[/red] {e}")
        raise typer.Exit(1)
