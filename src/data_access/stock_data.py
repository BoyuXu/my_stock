"""Stock data access layer with MySQL connection pooling."""

from datetime import date

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.pool import QueuePool

from src.models.config import DatabaseConfig
from src.models.stock import StockData
from src.utils.exceptions import DatabaseConnectionError, TickerNotFoundError
from src.utils.logging import LoggerMixin


class StockDataService(LoggerMixin):
    """Service for accessing stock data from MySQL database."""

    def __init__(self, config: DatabaseConfig):
        """
        Initialize stock data service with database configuration.

        Args:
            config: Database configuration
        """
        self.config = config
        self.engine = self._create_engine()

    def _create_engine(self) -> Engine:
        """
        Create SQLAlchemy engine with connection pooling.

        Returns:
            Configured SQLAlchemy engine
        """
        connection_string = (
            f"mysql+pymysql://{self.config.username}:{self.config.password}"
            f"@{self.config.host}:{self.config.port}/{self.config.database}"
        )

        engine = create_engine(
            connection_string,
            poolclass=QueuePool,
            pool_size=self.config.pool_size,
            max_overflow=self.config.max_overflow,
            pool_pre_ping=True,  # Verify connection health
            connect_args={"connect_timeout": self.config.connect_timeout},
        )

        self.logger.info(
            f"Created MySQL connection pool: "
            f"host={self.config.host}, database={self.config.database}, "
            f"pool_size={self.config.pool_size}"
        )

        return engine

    async def get_stock_data(
        self,
        ticker: str,
        days: int = 30,
        end_date: date | None = None,
    ) -> list[StockData]:
        """
        Fetch recent daily stock data for a ticker.

        Args:
            ticker: Stock ticker symbol (must be uppercase)
            days: Number of days to retrieve (default: 30)
            end_date: Retrieve data up to this date (default: latest available)

        Returns:
            List of StockData objects, sorted by date descending

        Raises:
            TickerNotFoundError: Ticker doesn't exist in database
            DatabaseConnectionError: Cannot connect to MySQL
        """
        if end_date is None:
            end_date = date.today()

        query = text("""
            SELECT
                ticker,
                date,
                open,
                high,
                low,
                close,
                volume,
                ma_20,
                ma_50,
                rsi
            FROM stock_daily_data
            WHERE ticker = :ticker
                AND date <= :end_date
            ORDER BY date DESC
            LIMIT :days
        """)

        try:
            with self.engine.connect() as conn:
                result = conn.execute(
                    query,
                    {"ticker": ticker, "end_date": end_date, "days": days},
                )
                rows = result.mappings().all()

                if not rows:
                    raise TickerNotFoundError(ticker)

                stock_data_list = []
                for row in rows:
                    stock_data = StockData(
                        ticker=row["ticker"],
                        date=row["date"],
                        open=row["open"],
                        high=row["high"],
                        low=row["low"],
                        close=row["close"],
                        volume=row["volume"],
                        ma_20=row.get("ma_20"),
                        ma_50=row.get("ma_50"),
                        rsi=row.get("rsi"),
                    )
                    stock_data_list.append(stock_data)

                self.logger.debug(f"Retrieved {len(stock_data_list)} days of data for {ticker}")
                return stock_data_list

        except TickerNotFoundError:
            raise
        except Exception as e:
            self.logger.error(f"Database error fetching data for {ticker}: {e}")
            raise DatabaseConnectionError(f"Failed to fetch stock data: {e}")

    async def validate_ticker(self, ticker: str) -> bool:
        """
        Check if a ticker exists in the database.

        Args:
            ticker: Stock ticker symbol

        Returns:
            True if ticker exists, False otherwise
        """
        query = text("""
            SELECT COUNT(*) as count
            FROM stock_daily_data
            WHERE ticker = :ticker
            LIMIT 1
        """)

        try:
            with self.engine.connect() as conn:
                result = conn.execute(query, {"ticker": ticker})
                row = result.fetchone()
                return row[0] > 0 if row else False
        except Exception as e:
            self.logger.error(f"Error validating ticker {ticker}: {e}")
            return False

    async def get_latest_data_date(self, ticker: str) -> date:
        """
        Get the most recent date for which data is available.

        Args:
            ticker: Stock ticker symbol

        Returns:
            Latest data date

        Raises:
            TickerNotFoundError: Ticker doesn't exist
        """
        query = text("""
            SELECT MAX(date) as latest_date
            FROM stock_daily_data
            WHERE ticker = :ticker
        """)

        try:
            with self.engine.connect() as conn:
                result = conn.execute(query, {"ticker": ticker})
                row = result.fetchone()

                if not row or row[0] is None:
                    raise TickerNotFoundError(ticker)

                return row[0]
        except TickerNotFoundError:
            raise
        except Exception as e:
            self.logger.error(f"Error getting latest date for {ticker}: {e}")
            raise DatabaseConnectionError(f"Failed to get latest date: {e}")

    def close(self) -> None:
        """Close database connection pool."""
        if self.engine:
            self.engine.dispose()
            self.logger.info("Closed MySQL connection pool")
