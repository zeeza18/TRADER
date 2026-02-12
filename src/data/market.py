"""Market data collection from NSE, Yahoo Finance, etc."""

from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any

import pandas as pd
import yfinance as yf

from src.core.logging import get_logger

logger = get_logger(__name__)


class MarketDataCollector:
    """Collects market data from various sources."""

    # NSE stock suffix for Yahoo Finance
    NSE_SUFFIX = ".NS"
    BSE_SUFFIX = ".BO"

    # Major Indian indices
    INDICES = {
        "NIFTY50": "^NSEI",
        "BANKNIFTY": "^NSEBANK",
        "NIFTYIT": "^CNXIT",
        "SENSEX": "^BSESN",
    }

    # Nifty 50 stocks (sample)
    NIFTY50_SYMBOLS = [
        "RELIANCE", "TCS", "HDFCBANK", "INFY", "ICICIBANK",
        "HINDUNILVR", "SBIN", "BHARTIARTL", "KOTAKBANK", "ITC",
        "LT", "AXISBANK", "ASIANPAINT", "MARUTI", "HCLTECH",
        "SUNPHARMA", "BAJFINANCE", "TITAN", "ULTRACEMCO", "WIPRO",
        "NESTLEIND", "TATAMOTORS", "M&M", "TECHM", "POWERGRID",
        "NTPC", "TATASTEEL", "JSWSTEEL", "ADANIENT", "ADANIPORTS",
    ]

    def __init__(self):
        self.logger = logger

    async def get_stock_data(
        self,
        symbol: str,
        period: str = "1mo",
        interval: str = "1d",
        exchange: str = "NSE",
    ) -> pd.DataFrame:
        """
        Fetch historical stock data from Yahoo Finance.

        Args:
            symbol: Stock symbol (e.g., "RELIANCE")
            period: Data period (1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, max)
            interval: Data interval (1m, 5m, 15m, 1h, 1d, 1wk, 1mo)
            exchange: NSE or BSE

        Returns:
            DataFrame with OHLCV data
        """
        try:
            suffix = self.NSE_SUFFIX if exchange == "NSE" else self.BSE_SUFFIX
            ticker_symbol = f"{symbol}{suffix}"

            ticker = yf.Ticker(ticker_symbol)
            df = ticker.history(period=period, interval=interval)

            if df.empty:
                self.logger.warning(f"No data returned for {ticker_symbol}")
                return pd.DataFrame()

            # Standardize column names
            df.columns = [col.lower() for col in df.columns]
            df.index.name = "date"

            self.logger.info(
                f"Fetched {len(df)} rows for {symbol}",
                period=period,
                interval=interval,
            )

            return df

        except Exception as e:
            self.logger.error(f"Error fetching data for {symbol}: {e}")
            return pd.DataFrame()

    async def get_realtime_price(self, symbol: str, exchange: str = "NSE") -> dict[str, Any]:
        """Get real-time price data for a stock."""
        try:
            suffix = self.NSE_SUFFIX if exchange == "NSE" else self.BSE_SUFFIX
            ticker = yf.Ticker(f"{symbol}{suffix}")
            info = ticker.info

            return {
                "symbol": symbol,
                "current_price": info.get("currentPrice") or info.get("regularMarketPrice"),
                "previous_close": info.get("previousClose") or info.get("regularMarketPreviousClose"),
                "open": info.get("open") or info.get("regularMarketOpen"),
                "day_high": info.get("dayHigh") or info.get("regularMarketDayHigh"),
                "day_low": info.get("dayLow") or info.get("regularMarketDayLow"),
                "volume": info.get("volume") or info.get("regularMarketVolume"),
                "market_cap": info.get("marketCap"),
                "pe_ratio": info.get("trailingPE"),
                "52_week_high": info.get("fiftyTwoWeekHigh"),
                "52_week_low": info.get("fiftyTwoWeekLow"),
                "avg_volume": info.get("averageVolume"),
                "sector": info.get("sector"),
                "industry": info.get("industry"),
                "name": info.get("longName") or info.get("shortName"),
            }

        except Exception as e:
            self.logger.error(f"Error getting realtime price for {symbol}: {e}")
            return {"symbol": symbol, "error": str(e)}

    async def get_index_data(self, index_name: str = "NIFTY50") -> dict[str, Any]:
        """Get current index data."""
        try:
            ticker_symbol = self.INDICES.get(index_name.upper())
            if not ticker_symbol:
                return {"error": f"Unknown index: {index_name}"}

            ticker = yf.Ticker(ticker_symbol)
            info = ticker.info

            return {
                "index": index_name,
                "value": info.get("regularMarketPrice"),
                "change": info.get("regularMarketChange"),
                "change_pct": info.get("regularMarketChangePercent"),
                "day_high": info.get("regularMarketDayHigh"),
                "day_low": info.get("regularMarketDayLow"),
                "previous_close": info.get("regularMarketPreviousClose"),
            }

        except Exception as e:
            self.logger.error(f"Error getting index data for {index_name}: {e}")
            return {"index": index_name, "error": str(e)}

    async def get_bulk_stock_data(
        self,
        symbols: list[str],
        period: str = "1mo",
        exchange: str = "NSE",
    ) -> dict[str, pd.DataFrame]:
        """Fetch data for multiple stocks."""
        results = {}
        suffix = self.NSE_SUFFIX if exchange == "NSE" else self.BSE_SUFFIX

        # Create ticker string for bulk download
        tickers = " ".join([f"{s}{suffix}" for s in symbols])

        try:
            data = yf.download(tickers, period=period, group_by="ticker", progress=False)

            for symbol in symbols:
                ticker_key = f"{symbol}{suffix}"
                if ticker_key in data.columns.get_level_values(0):
                    df = data[ticker_key].copy()
                    df.columns = [col.lower() for col in df.columns]
                    results[symbol] = df

            self.logger.info(f"Fetched data for {len(results)} stocks")

        except Exception as e:
            self.logger.error(f"Error in bulk download: {e}")

        return results

    async def get_stock_info(self, symbol: str, exchange: str = "NSE") -> dict[str, Any]:
        """Get detailed stock information."""
        try:
            suffix = self.NSE_SUFFIX if exchange == "NSE" else self.BSE_SUFFIX
            ticker = yf.Ticker(f"{symbol}{suffix}")
            info = ticker.info

            return {
                "symbol": symbol,
                "name": info.get("longName"),
                "sector": info.get("sector"),
                "industry": info.get("industry"),
                "market_cap": info.get("marketCap"),
                "pe_ratio": info.get("trailingPE"),
                "forward_pe": info.get("forwardPE"),
                "pb_ratio": info.get("priceToBook"),
                "dividend_yield": info.get("dividendYield"),
                "roe": info.get("returnOnEquity"),
                "debt_to_equity": info.get("debtToEquity"),
                "revenue_growth": info.get("revenueGrowth"),
                "profit_margins": info.get("profitMargins"),
                "52_week_high": info.get("fiftyTwoWeekHigh"),
                "52_week_low": info.get("fiftyTwoWeekLow"),
                "avg_volume_10d": info.get("averageVolume10days"),
                "shares_outstanding": info.get("sharesOutstanding"),
            }

        except Exception as e:
            self.logger.error(f"Error getting stock info for {symbol}: {e}")
            return {"symbol": symbol, "error": str(e)}
