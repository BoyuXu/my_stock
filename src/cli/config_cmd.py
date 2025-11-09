"""Configuration CLI commands."""

import asyncio

import typer
from rich import print as rprint
from rich.console import Console
from rich.table import Table

from src.data_access.stock_data import StockDataService
from src.llm_providers.openai_provider import OpenAIProvider
from src.models.config import LLMProviderConfig
from src.utils.config_loader import load_app_config, load_database_config
from src.utils.exceptions import ConfigurationError, DatabaseConnectionError

console = Console()


def config_validate_command() -> None:
    """Validate configuration."""
    try:
        rprint("🔍 [bold]Validating configuration...[/bold]\n")

        # Load configuration
        app_config = load_app_config()
        rprint("✓ [green]App config loaded[/green]")

        db_config = load_database_config()
        rprint("✓ [green]Database config loaded[/green]")

        # Check LLM providers
        rprint("\n[bold]LLM Providers:[/bold]")

        if app_config.openai_api_key:
            try:
                openai_config = LLMProviderConfig(
                    provider="openai",
                    api_key=app_config.openai_api_key,
                    model_name="gpt-4-turbo",
                )
                provider = OpenAIProvider(openai_config)
                if provider.validate_config():
                    rprint("  ✓ [green]OpenAI (gpt-4-turbo)[/green]")
            except Exception as e:
                rprint(f"  ✗ [red]OpenAI: {e}[/red]")
        else:
            rprint("  ✗ [yellow]OpenAI: Not configured (OPENAI_API_KEY missing)[/yellow]")

        if app_config.gemini_api_key:
            rprint("  ⚠ [yellow]Gemini: Configured but not yet implemented[/yellow]")
        else:
            rprint("  ✗ [yellow]Gemini: Not configured (GEMINI_API_KEY missing)[/yellow]")

        if app_config.qwen_api_key:
            rprint("  ⚠ [yellow]Qwen: Configured but not yet implemented[/yellow]")
        else:
            rprint("  ✗ [yellow]Qwen: Not configured (QWEN_API_KEY missing)[/yellow]")

        # Check database connection
        rprint("\n[bold]Database:[/bold]")
        try:
            _stock_service = StockDataService(db_config)  # Test connection
            rprint(
                f"  ✓ [green]Connected to {db_config.host}:{db_config.port}/{db_config.database}[/green]"
            )
        except Exception as e:
            rprint(f"  ✗ [red]Database connection failed: {e}[/red]")

        rprint("\n✅ [green]Configuration validation complete[/green]")

    except ConfigurationError as e:
        rprint(f"\n❌ [red]Configuration error:[/red] {e}")
        raise typer.Exit(1)
    except Exception as e:
        rprint(f"\n❌ [red]Unexpected error:[/red] {e}")
        raise typer.Exit(1)


def config_show_command() -> None:
    """Show current configuration."""
    try:
        app_config = load_app_config()
        db_config = load_database_config()

        rprint("[bold]Application Configuration:[/bold]\n")

        # Database settings (hide password)
        table = Table(title="Database Settings")
        table.add_column("Setting", style="cyan")
        table.add_column("Value", style="yellow")

        table.add_row("Host", db_config.host)
        table.add_row("Port", str(db_config.port))
        table.add_row("Database", db_config.database)
        table.add_row("Username", db_config.username)
        table.add_row("Password", "***" if db_config.password else "(not set)")
        table.add_row("Pool Size", str(db_config.pool_size))

        console.print(table)

        # LLM API Keys
        table2 = Table(title="LLM API Keys")
        table2.add_column("Provider", style="cyan")
        table2.add_column("Status", style="yellow")

        table2.add_row("OpenAI", "✓ Set" if app_config.openai_api_key else "✗ Not set")
        table2.add_row("Gemini", "✓ Set" if app_config.gemini_api_key else "✗ Not set")
        table2.add_row("Qwen", "✓ Set" if app_config.qwen_api_key else "✗ Not set")

        console.print(table2)

        # App settings
        table3 = Table(title="Application Settings")
        table3.add_column("Setting", style="cyan")
        table3.add_column("Value", style="yellow")

        table3.add_row("Log Level", app_config.log_level)
        table3.add_row("Max Workers", str(app_config.max_workers))

        console.print(table3)

    except Exception as e:
        rprint(f"❌ [red]Error:[/red] {e}")
        raise typer.Exit(1)


def config_test_db_command(
    ticker: str | None = typer.Option(None, "--ticker", "-t", help="Test with specific ticker"),
) -> None:
    """Test database connection."""
    try:
        rprint("🔍 [bold]Testing database connection...[/bold]\n")

        db_config = load_database_config()
        stock_service = StockDataService(db_config)

        rprint(
            f"✓ [green]Connected to {db_config.host}:{db_config.port}/{db_config.database}[/green]"
        )

        if ticker:
            rprint(f"\nTesting ticker: {ticker.upper()}")
            exists = asyncio.run(stock_service.validate_ticker(ticker.upper()))

            if exists:
                rprint(f"  ✓ [green]Ticker {ticker.upper()} found[/green]")

                # Get latest date
                latest_date = asyncio.run(stock_service.get_latest_data_date(ticker.upper()))
                rprint(f"  Latest data date: {latest_date}")

                # Get sample data
                data = asyncio.run(stock_service.get_stock_data(ticker.upper(), days=1))
                if data:
                    latest = data[0]
                    rprint(f"  Latest close price: ${float(latest.close):.2f}")
            else:
                rprint(f"  ✗ [red]Ticker {ticker.upper()} not found[/red]")

        rprint("\n✅ [green]Database test complete[/green]")

    except DatabaseConnectionError as e:
        rprint(f"\n❌ [red]Database connection failed:[/red] {e}")
        raise typer.Exit(1)
    except Exception as e:
        rprint(f"\n❌ [red]Error:[/red] {e}")
        raise typer.Exit(1)


def config_test_llm_command(
    model: str = typer.Option("gpt", "--model", "-m", help="Model to test"),
) -> None:
    """Test LLM provider connection."""
    try:
        rprint(f"🔍 [bold]Testing {model} provider...[/bold]\n")

        app_config = load_app_config()

        if model == "gpt":
            if not app_config.openai_api_key:
                rprint("❌ [red]OpenAI API key not configured[/red]")
                raise typer.Exit(1)

            config = LLMProviderConfig(
                provider="openai",
                api_key=app_config.openai_api_key,
                model_name="gpt-4-turbo",
            )
            provider = OpenAIProvider(config)

            if provider.validate_config():
                rprint("✓ [green]OpenAI provider configured correctly[/green]")
                rprint(f"  Model: {config.model_name}")
                rprint(f"  Token limit: {provider.get_token_limit():,}")
                rprint(f"  Provider name: {provider.get_provider_name()}")
        else:
            rprint(f"⚠ [yellow]{model} provider not yet implemented[/yellow]")

        rprint("\n✅ [green]LLM provider test complete[/green]")

    except ConfigurationError as e:
        rprint(f"\n❌ [red]Configuration error:[/red] {e}")
        raise typer.Exit(1)
    except Exception as e:
        rprint(f"\n❌ [red]Error:[/red] {e}")
        raise typer.Exit(1)
