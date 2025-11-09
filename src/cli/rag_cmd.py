"""RAG vector store management CLI commands."""

import asyncio

import typer
from rich import print as rprint
from rich.console import Console
from rich.table import Table

from src.data_access.knowledge_docs import KnowledgeDocService
from src.data_access.vector_store import KnowledgeVectorStore
from src.utils.config_loader import load_app_config

console = Console()


def rag_status_command(
    embedding_type: str = typer.Option(
        "huggingface", "--embedding", "-e", help="Embedding type (openai/huggingface)"
    ),
) -> None:
    """Show RAG vector store status and statistics."""
    try:
        app_config = load_app_config()

        rprint("🔍 [bold]RAG Vector Store Status[/bold]\n")

        # Initialize vector store
        vector_store = KnowledgeVectorStore(
            embedding_type=embedding_type,
            openai_api_key=app_config.openai_api_key if embedding_type == "openai" else None,
        )

        # Get statistics
        stats = vector_store.get_stats()

        rprint("📊 [cyan]Statistics:[/cyan]")
        rprint(f"   Total chunks: {stats['total_chunks']}")
        rprint(f"   Unique documents: {stats['unique_documents']}")
        rprint(f"   Embedding type: {embedding_type}")

        if stats["categories"]:
            rprint("\n📚 [cyan]Categories:[/cyan]")
            table = Table()
            table.add_column("Category", style="yellow")
            table.add_column("Chunks", justify="right", style="cyan")

            for category, count in stats["categories"].items():
                table.add_row(category, str(count))

            console.print(table)

        rprint("\n✅ [green]RAG system is operational[/green]")

    except Exception as e:
        rprint(f"❌ [red]Error:[/red] {e}")
        raise typer.Exit(1)


def rag_rebuild_command(
    embedding_type: str = typer.Option(
        "huggingface", "--embedding", "-e", help="Embedding type (openai/huggingface)"
    ),
    force: bool = typer.Option(False, "--force", "-f", help="Skip confirmation prompt"),
) -> None:
    """Rebuild vector store from all knowledge documents."""
    try:
        app_config = load_app_config()

        if not force:
            confirm = typer.confirm("This will rebuild the entire vector store. Continue?")
            if not confirm:
                rprint("Operation cancelled")
                return

        rprint("🔄 [cyan]Rebuilding vector store...[/cyan]\n")

        # Initialize services
        vector_store = KnowledgeVectorStore(
            embedding_type=embedding_type,
            openai_api_key=app_config.openai_api_key if embedding_type == "openai" else None,
        )

        doc_service = KnowledgeDocService()

        # Clear existing vectors
        cleared = vector_store.clear_all()
        rprint(f"   Cleared {cleared} existing chunks")

        # Get all active documents
        docs = asyncio.run(doc_service.list_knowledge_documents(active_only=True))

        if not docs:
            rprint("⚠️  [yellow]No active documents found[/yellow]")
            return

        rprint(f"   Found {len(docs)} active documents")

        # Add each document to vector store
        total_chunks = 0
        for i, doc in enumerate(docs, 1):
            rprint(f"   [{i}/{len(docs)}] Processing {doc.filename}...", end="")
            chunks = vector_store.add_document(doc, force_update=False)
            total_chunks += chunks
            rprint(f" {chunks} chunks")

        rprint("\n✅ [green]Rebuild complete![/green]")
        rprint(f"   Total: {total_chunks} chunks from {len(docs)} documents")

    except Exception as e:
        rprint(f"\n❌ [red]Error:[/red] {e}")
        import traceback

        traceback.print_exc()
        raise typer.Exit(1)


def rag_search_command(
    query: str = typer.Argument(..., help="Search query"),
    k: int = typer.Option(5, "--top-k", "-k", help="Number of results to return"),
    category: str = typer.Option(None, "--category", "-c", help="Filter by category"),
    embedding_type: str = typer.Option(
        "huggingface", "--embedding", "-e", help="Embedding type (openai/huggingface)"
    ),
) -> None:
    """Search for relevant knowledge chunks."""
    try:
        app_config = load_app_config()

        rprint(f"🔍 [bold]Searching:[/bold] '{query}'\n")

        # Initialize vector store
        vector_store = KnowledgeVectorStore(
            embedding_type=embedding_type,
            openai_api_key=app_config.openai_api_key if embedding_type == "openai" else None,
        )

        # Search
        results = vector_store.search_relevant(query=query, k=k, filter_category=category)

        if not results:
            rprint("❌ No relevant results found")
            return

        # Display results
        for i, result in enumerate(results, 1):
            score = result["score"]
            content = result["content"]
            metadata = result["metadata"]

            score_color = "green" if score > 0.7 else "yellow" if score > 0.5 else "red"

            rprint(f"\n[bold]Result {i}[/bold] (Score: [{score_color}]{score:.3f}[/{score_color}])")
            rprint(f"[dim]Source: {metadata.get('filename', 'Unknown')}[/dim]")
            rprint(f"[dim]Category: {metadata.get('category', 'general')}[/dim]")
            rprint(f"\n{content[:300]}...")

        rprint(f"\n✅ Found {len(results)} relevant chunks")

    except Exception as e:
        rprint(f"❌ [red]Error:[/red] {e}")
        raise typer.Exit(1)
