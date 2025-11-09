"""Strategy selection results and stock features data access layer."""

from datetime import date
from decimal import Decimal

from sqlalchemy import text
from sqlalchemy.engine import Engine

from src.models.config import DatabaseConfig
from src.utils.exceptions import DatabaseConnectionError
from src.utils.logging import LoggerMixin


class StrategyDataService(LoggerMixin):
    """Service for accessing strategy selection results and stock features."""

    def __init__(self, engine: Engine):
        """
        Initialize strategy data service.

        Args:
            engine: SQLAlchemy engine instance
        """
        self.engine = engine
        self.logger.info("Initialized StrategyDataService")

    async def get_stock_selection_results(
        self,
        strategy_name: str | None = None,
        target_date: date | None = None,
    ) -> list[dict]:
        """
        Fetch stock selection results for a given strategy and date.

        Args:
            strategy_name: Name of the strategy (None = all strategies)
            target_date: Target date (default: today)

        Returns:
            List of selection results with ticker, strategy, score, etc.

        Raises:
            DatabaseConnectionError: Cannot connect to MySQL
        """
        if target_date is None:
            target_date = date.today()

        query_conditions = ["date = :target_date"]
        params = {"target_date": target_date}

        if strategy_name:
            query_conditions.append("strategy_name = :strategy_name")
            params["strategy_name"] = strategy_name

        query = text(f"""
            SELECT
                id,
                date,
                ticker,
                strategy_name,
                selection_score,
                rank_in_strategy,
                created_at
            FROM stock_selection_results
            WHERE {" AND ".join(query_conditions)}
            ORDER BY strategy_name, rank_in_strategy
        """)

        try:
            with self.engine.connect() as conn:
                result = conn.execute(query, params)
                rows = result.mappings().all()

                results = []
                for row in rows:
                    results.append({
                        "id": row["id"],
                        "date": row["date"],
                        "ticker": row["ticker"],
                        "strategy_name": row["strategy_name"],
                        "selection_score": float(row["selection_score"]) if row["selection_score"] else None,
                        "rank_in_strategy": row["rank_in_strategy"],
                        "created_at": row["created_at"],
                    })

                self.logger.debug(
                    f"Retrieved {len(results)} selection results for date={target_date}, "
                    f"strategy={strategy_name or 'all'}"
                )
                return results

        except Exception as e:
            self.logger.error(f"Database error fetching selection results: {e}")
            raise DatabaseConnectionError(f"Failed to fetch selection results: {e}")

    async def get_stock_basic_data(
        self,
        ticker: str,
        target_date: date | None = None,
    ) -> dict | None:
        """
        Fetch basic stock data for a given ticker and date.

        Args:
            ticker: Stock ticker symbol
            target_date: Target date (default: today)

        Returns:
            Dictionary with basic stock data or None if not found

        Raises:
            DatabaseConnectionError: Cannot connect to MySQL
        """
        if target_date is None:
            target_date = date.today()

        query = text("""
            SELECT
                ticker,
                date,
                open,
                high,
                low,
                close,
                volume,
                turnover,
                amplitude,
                change_pct,
                change_amount,
                turnover_rate
            FROM stock_basic_d
            WHERE ticker = :ticker
                AND date = :target_date
            LIMIT 1
        """)

        try:
            with self.engine.connect() as conn:
                result = conn.execute(
                    query,
                    {"ticker": ticker, "target_date": target_date},
                )
                row = result.mappings().first()

                if not row:
                    self.logger.warning(f"No basic data found for {ticker} on {target_date}")
                    return None

                data = {
                    "ticker": row["ticker"],
                    "date": row["date"],
                    "open": float(row["open"]) if row["open"] else None,
                    "high": float(row["high"]) if row["high"] else None,
                    "low": float(row["low"]) if row["low"] else None,
                    "close": float(row["close"]) if row["close"] else None,
                    "volume": int(row["volume"]) if row["volume"] else None,
                    "turnover": float(row["turnover"]) if row["turnover"] else None,
                    "amplitude": float(row["amplitude"]) if row["amplitude"] else None,
                    "change_pct": float(row["change_pct"]) if row["change_pct"] else None,
                    "change_amount": float(row["change_amount"]) if row["change_amount"] else None,
                    "turnover_rate": float(row["turnover_rate"]) if row["turnover_rate"] else None,
                }

                self.logger.debug(f"Retrieved basic data for {ticker} on {target_date}")
                return data

        except Exception as e:
            self.logger.error(f"Database error fetching basic data for {ticker}: {e}")
            raise DatabaseConnectionError(f"Failed to fetch basic data: {e}")

    async def get_stock_factor_features(
        self,
        ticker: str,
        target_date: date | None = None,
    ) -> dict | None:
        """
        Fetch factor features for a given ticker and date.

        Args:
            ticker: Stock ticker symbol
            target_date: Target date (default: today)

        Returns:
            Dictionary with factor features or None if not found

        Raises:
            DatabaseConnectionError: Cannot connect to MySQL
        """
        if target_date is None:
            target_date = date.today()

        query = text("""
            SELECT *
            FROM stock_factor_feature
            WHERE ticker = :ticker
                AND date = :target_date
            LIMIT 1
        """)

        try:
            with self.engine.connect() as conn:
                result = conn.execute(
                    query,
                    {"ticker": ticker, "target_date": target_date},
                )
                row = result.mappings().first()

                if not row:
                    self.logger.warning(f"No factor features found for {ticker} on {target_date}")
                    return None

                # Convert row to dict, handling Decimal types
                features = {}
                for key, value in row.items():
                    if isinstance(value, Decimal):
                        features[key] = float(value)
                    else:
                        features[key] = value

                self.logger.debug(f"Retrieved {len(features)} factor features for {ticker} on {target_date}")
                return features

        except Exception as e:
            self.logger.error(f"Database error fetching factor features for {ticker}: {e}")
            raise DatabaseConnectionError(f"Failed to fetch factor features: {e}")

    async def get_tickers_by_strategy(
        self,
        strategy_name: str,
        target_date: date | None = None,
        limit: int = 50,
    ) -> list[str]:
        """
        Get list of tickers selected by a specific strategy.

        Args:
            strategy_name: Name of the strategy
            target_date: Target date (default: today)
            limit: Maximum number of tickers to return

        Returns:
            List of ticker symbols

        Raises:
            DatabaseConnectionError: Cannot connect to MySQL
        """
        if target_date is None:
            target_date = date.today()

        query = text("""
            SELECT ticker
            FROM stock_selection_results
            WHERE strategy_name = :strategy_name
                AND date = :target_date
            ORDER BY rank_in_strategy
            LIMIT :limit
        """)

        try:
            with self.engine.connect() as conn:
                result = conn.execute(
                    query,
                    {"strategy_name": strategy_name, "target_date": target_date, "limit": limit},
                )
                rows = result.fetchall()

                tickers = [row[0] for row in rows]
                self.logger.debug(
                    f"Retrieved {len(tickers)} tickers for strategy={strategy_name} on {target_date}"
                )
                return tickers

        except Exception as e:
            self.logger.error(f"Database error fetching tickers for strategy {strategy_name}: {e}")
            raise DatabaseConnectionError(f"Failed to fetch tickers: {e}")

    async def get_all_strategies(self, target_date: date | None = None) -> list[str]:
        """
        Get list of all available strategies for a given date.

        Args:
            target_date: Target date (default: today)

        Returns:
            List of strategy names

        Raises:
            DatabaseConnectionError: Cannot connect to MySQL
        """
        if target_date is None:
            target_date = date.today()

        query = text("""
            SELECT DISTINCT strategy_name
            FROM stock_selection_results
            WHERE date = :target_date
            ORDER BY strategy_name
        """)

        try:
            with self.engine.connect() as conn:
                result = conn.execute(query, {"target_date": target_date})
                rows = result.fetchall()

                strategies = [row[0] for row in rows]
                self.logger.debug(f"Retrieved {len(strategies)} strategies for {target_date}")
                return strategies

        except Exception as e:
            self.logger.error(f"Database error fetching strategies: {e}")
            raise DatabaseConnectionError(f"Failed to fetch strategies: {e}")
