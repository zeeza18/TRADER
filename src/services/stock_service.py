"""Stock data service - manages stock master list and prices."""

from datetime import datetime, date, timedelta
from decimal import Decimal
from typing import Optional
import time

import yfinance as yf
import pandas as pd
from sqlalchemy import create_engine, select, update
from sqlalchemy.orm import sessionmaker
from sqlalchemy.dialects.postgresql import insert

from src.core.config import settings
from src.core.logging import get_logger
from src.models import Stock, PriceHistory, StockScore

logger = get_logger(__name__)


# Nifty 50 stocks with sectors
NIFTY50_STOCKS = [
    {"symbol": "RELIANCE", "name": "Reliance Industries Ltd", "sector": "Energy"},
    {"symbol": "TCS", "name": "Tata Consultancy Services Ltd", "sector": "IT"},
    {"symbol": "HDFCBANK", "name": "HDFC Bank Ltd", "sector": "Banking"},
    {"symbol": "INFY", "name": "Infosys Ltd", "sector": "IT"},
    {"symbol": "ICICIBANK", "name": "ICICI Bank Ltd", "sector": "Banking"},
    {"symbol": "HINDUNILVR", "name": "Hindustan Unilever Ltd", "sector": "FMCG"},
    {"symbol": "SBIN", "name": "State Bank of India", "sector": "Banking"},
    {"symbol": "BHARTIARTL", "name": "Bharti Airtel Ltd", "sector": "Telecom"},
    {"symbol": "KOTAKBANK", "name": "Kotak Mahindra Bank Ltd", "sector": "Banking"},
    {"symbol": "ITC", "name": "ITC Ltd", "sector": "FMCG"},
    {"symbol": "LT", "name": "Larsen & Toubro Ltd", "sector": "Infrastructure"},
    {"symbol": "AXISBANK", "name": "Axis Bank Ltd", "sector": "Banking"},
    {"symbol": "ASIANPAINT", "name": "Asian Paints Ltd", "sector": "Consumer"},
    {"symbol": "MARUTI", "name": "Maruti Suzuki India Ltd", "sector": "Auto"},
    {"symbol": "HCLTECH", "name": "HCL Technologies Ltd", "sector": "IT"},
    {"symbol": "SUNPHARMA", "name": "Sun Pharmaceutical Industries Ltd", "sector": "Pharma"},
    {"symbol": "BAJFINANCE", "name": "Bajaj Finance Ltd", "sector": "Finance"},
    {"symbol": "TITAN", "name": "Titan Company Ltd", "sector": "Consumer"},
    {"symbol": "ULTRACEMCO", "name": "UltraTech Cement Ltd", "sector": "Cement"},
    {"symbol": "WIPRO", "name": "Wipro Ltd", "sector": "IT"},
    {"symbol": "NESTLEIND", "name": "Nestle India Ltd", "sector": "FMCG"},
    {"symbol": "TATAMOTORS", "name": "Tata Motors Ltd", "sector": "Auto"},
    {"symbol": "M&M", "name": "Mahindra & Mahindra Ltd", "sector": "Auto"},
    {"symbol": "TECHM", "name": "Tech Mahindra Ltd", "sector": "IT"},
    {"symbol": "POWERGRID", "name": "Power Grid Corporation of India Ltd", "sector": "Power"},
    {"symbol": "NTPC", "name": "NTPC Ltd", "sector": "Power"},
    {"symbol": "TATASTEEL", "name": "Tata Steel Ltd", "sector": "Metals"},
    {"symbol": "JSWSTEEL", "name": "JSW Steel Ltd", "sector": "Metals"},
    {"symbol": "ADANIENT", "name": "Adani Enterprises Ltd", "sector": "Diversified"},
    {"symbol": "ADANIPORTS", "name": "Adani Ports and SEZ Ltd", "sector": "Infrastructure"},
    {"symbol": "ONGC", "name": "Oil and Natural Gas Corporation Ltd", "sector": "Energy"},
    {"symbol": "COALINDIA", "name": "Coal India Ltd", "sector": "Mining"},
    {"symbol": "BPCL", "name": "Bharat Petroleum Corporation Ltd", "sector": "Energy"},
    {"symbol": "GRASIM", "name": "Grasim Industries Ltd", "sector": "Cement"},
    {"symbol": "BAJAJFINSV", "name": "Bajaj Finserv Ltd", "sector": "Finance"},
    {"symbol": "DIVISLAB", "name": "Divi's Laboratories Ltd", "sector": "Pharma"},
    {"symbol": "DRREDDY", "name": "Dr. Reddy's Laboratories Ltd", "sector": "Pharma"},
    {"symbol": "CIPLA", "name": "Cipla Ltd", "sector": "Pharma"},
    {"symbol": "EICHERMOT", "name": "Eicher Motors Ltd", "sector": "Auto"},
    {"symbol": "HEROMOTOCO", "name": "Hero MotoCorp Ltd", "sector": "Auto"},
    {"symbol": "BAJAJ-AUTO", "name": "Bajaj Auto Ltd", "sector": "Auto"},
    {"symbol": "BRITANNIA", "name": "Britannia Industries Ltd", "sector": "FMCG"},
    {"symbol": "APOLLOHOSP", "name": "Apollo Hospitals Enterprise Ltd", "sector": "Healthcare"},
    {"symbol": "INDUSINDBK", "name": "IndusInd Bank Ltd", "sector": "Banking"},
    {"symbol": "SBILIFE", "name": "SBI Life Insurance Company Ltd", "sector": "Insurance"},
    {"symbol": "HDFCLIFE", "name": "HDFC Life Insurance Company Ltd", "sector": "Insurance"},
    {"symbol": "TATACONSUM", "name": "Tata Consumer Products Ltd", "sector": "FMCG"},
    {"symbol": "HINDALCO", "name": "Hindalco Industries Ltd", "sector": "Metals"},
    {"symbol": "SHRIRAMFIN", "name": "Shriram Finance Ltd", "sector": "Finance"},
    {"symbol": "LTIM", "name": "LTIMindtree Ltd", "sector": "IT"},
]


class StockService:
    """Service for managing stock data."""

    def __init__(self):
        self.engine = create_engine(settings.database_url)
        self.SessionLocal = sessionmaker(bind=self.engine)
        self.logger = logger

    def _get_db(self):
        return self.SessionLocal()

    def populate_stocks(self, stocks: list[dict] = None) -> dict:
        """Populate stocks table with master list."""
        stocks = stocks or NIFTY50_STOCKS
        db = self._get_db()

        try:
            added = 0
            updated = 0

            for stock_data in stocks:
                # Check if exists
                existing = db.execute(
                    select(Stock).where(Stock.symbol == stock_data["symbol"])
                ).scalar_one_or_none()

                if existing:
                    existing.name = stock_data["name"]
                    existing.sector = stock_data["sector"]
                    updated += 1
                else:
                    stock = Stock(
                        symbol=stock_data["symbol"],
                        name=stock_data["name"],
                        sector=stock_data["sector"],
                        exchange="NSE",
                        is_active=True,
                        is_tradeable=True,
                    )
                    db.add(stock)
                    added += 1

            db.commit()
            self.logger.info(f"Stocks populated: {added} added, {updated} updated")
            return {"success": True, "added": added, "updated": updated}

        except Exception as e:
            db.rollback()
            self.logger.error(f"Error populating stocks: {e}")
            return {"success": False, "error": str(e)}
        finally:
            db.close()

    def fetch_historical_prices(
        self,
        symbol: str,
        period: str = "2y",
        interval: str = "1d",
    ) -> pd.DataFrame:
        """Fetch historical prices from Yahoo Finance."""
        try:
            ticker = yf.Ticker(f"{symbol}.NS")
            df = ticker.history(period=period, interval=interval)

            if df.empty:
                self.logger.warning(f"No data for {symbol}")
                return pd.DataFrame()

            # Standardize columns
            df = df.reset_index()
            df.columns = [c.lower() for c in df.columns]

            if 'date' in df.columns:
                df['date'] = pd.to_datetime(df['date']).dt.date
            elif 'datetime' in df.columns:
                df['date'] = pd.to_datetime(df['datetime']).dt.date

            self.logger.info(f"Fetched {len(df)} rows for {symbol}")
            return df

        except Exception as e:
            self.logger.error(f"Error fetching {symbol}: {e}")
            return pd.DataFrame()

    def store_price_history(self, symbol: str, df: pd.DataFrame) -> dict:
        """Store price data in database."""
        if df.empty:
            return {"success": False, "error": "Empty dataframe"}

        db = self._get_db()
        try:
            # Get stock ID
            stock = db.execute(
                select(Stock).where(Stock.symbol == symbol)
            ).scalar_one_or_none()

            if not stock:
                return {"success": False, "error": f"Stock {symbol} not found"}

            inserted = 0
            for _, row in df.iterrows():
                # Upsert price data
                stmt = insert(PriceHistory).values(
                    stock_id=stock.id,
                    date=row['date'],
                    timeframe='1d',
                    open=Decimal(str(row['open'])),
                    high=Decimal(str(row['high'])),
                    low=Decimal(str(row['low'])),
                    close=Decimal(str(row['close'])),
                    volume=int(row['volume']),
                ).on_conflict_do_update(
                    constraint='uq_price_stock_date_tf',
                    set_={
                        'open': Decimal(str(row['open'])),
                        'high': Decimal(str(row['high'])),
                        'low': Decimal(str(row['low'])),
                        'close': Decimal(str(row['close'])),
                        'volume': int(row['volume']),
                    }
                )
                db.execute(stmt)
                inserted += 1

            # Update stock current price
            latest = df.iloc[-1]
            stock.current_price = Decimal(str(latest['close']))
            stock.day_open = Decimal(str(latest['open']))
            stock.day_high = Decimal(str(latest['high']))
            stock.day_low = Decimal(str(latest['low']))
            stock.volume = int(latest['volume'])
            stock.price_updated_at = datetime.utcnow()

            # Calculate 52-week high/low
            if len(df) >= 252:
                stock.high_52w = Decimal(str(df['high'].tail(252).max()))
                stock.low_52w = Decimal(str(df['low'].tail(252).min()))

            db.commit()
            self.logger.info(f"Stored {inserted} prices for {symbol}")
            return {"success": True, "rows": inserted}

        except Exception as e:
            db.rollback()
            self.logger.error(f"Error storing prices for {symbol}: {e}")
            return {"success": False, "error": str(e)}
        finally:
            db.close()

    def load_all_historical(self, period: str = "2y", delay: float = 1.0) -> dict:
        """Load historical prices for all stocks in database."""
        db = self._get_db()
        try:
            stocks = db.execute(
                select(Stock).where(Stock.is_active == True)
            ).scalars().all()

            results = {"total": len(stocks), "success": 0, "failed": 0, "errors": []}

            for i, stock in enumerate(stocks):
                self.logger.info(f"[{i+1}/{len(stocks)}] Fetching {stock.symbol}...")

                df = self.fetch_historical_prices(stock.symbol, period=period)
                if not df.empty:
                    result = self.store_price_history(stock.symbol, df)
                    if result["success"]:
                        results["success"] += 1
                    else:
                        results["failed"] += 1
                        results["errors"].append(f"{stock.symbol}: {result.get('error')}")
                else:
                    results["failed"] += 1
                    results["errors"].append(f"{stock.symbol}: No data")

                # Rate limiting
                time.sleep(delay)

            return results

        finally:
            db.close()

    def update_current_prices(self) -> dict:
        """Update current prices for all stocks (quick refresh)."""
        db = self._get_db()
        try:
            stocks = db.execute(
                select(Stock).where(Stock.is_active == True)
            ).scalars().all()

            symbols = [f"{s.symbol}.NS" for s in stocks]
            symbol_map = {f"{s.symbol}.NS": s for s in stocks}

            # Bulk download
            data = yf.download(symbols, period="1d", progress=False)

            updated = 0
            for ticker_symbol, stock in symbol_map.items():
                try:
                    if ticker_symbol in data['Close'].columns:
                        price = data['Close'][ticker_symbol].iloc[-1]
                        if pd.notna(price):
                            stock.current_price = Decimal(str(round(price, 2)))
                            stock.price_updated_at = datetime.utcnow()
                            updated += 1
                except Exception:
                    pass

            db.commit()
            self.logger.info(f"Updated prices for {updated} stocks")
            return {"success": True, "updated": updated}

        except Exception as e:
            db.rollback()
            self.logger.error(f"Error updating prices: {e}")
            return {"success": False, "error": str(e)}
        finally:
            db.close()

    def get_stock_with_prices(self, symbol: str, days: int = 30) -> dict:
        """Get stock info with recent price history."""
        db = self._get_db()
        try:
            stock = db.execute(
                select(Stock).where(Stock.symbol == symbol)
            ).scalar_one_or_none()

            if not stock:
                return {"error": f"Stock {symbol} not found"}

            # Get recent prices
            cutoff = date.today() - timedelta(days=days)
            prices = db.execute(
                select(PriceHistory)
                .where(PriceHistory.stock_id == stock.id)
                .where(PriceHistory.date >= cutoff)
                .order_by(PriceHistory.date.desc())
            ).scalars().all()

            return {
                "stock": {
                    "id": stock.id,
                    "symbol": stock.symbol,
                    "name": stock.name,
                    "sector": stock.sector,
                    "current_price": float(stock.current_price) if stock.current_price else None,
                    "high_52w": float(stock.high_52w) if stock.high_52w else None,
                    "low_52w": float(stock.low_52w) if stock.low_52w else None,
                },
                "prices": [
                    {
                        "date": str(p.date),
                        "open": float(p.open),
                        "high": float(p.high),
                        "low": float(p.low),
                        "close": float(p.close),
                        "volume": p.volume,
                    }
                    for p in prices
                ]
            }
        finally:
            db.close()

    def get_all_stocks(self) -> list[dict]:
        """Get all active stocks with current prices."""
        db = self._get_db()
        try:
            stocks = db.execute(
                select(Stock).where(Stock.is_active == True).order_by(Stock.symbol)
            ).scalars().all()

            return [
                {
                    "id": s.id,
                    "symbol": s.symbol,
                    "name": s.name,
                    "sector": s.sector,
                    "current_price": float(s.current_price) if s.current_price else None,
                    "change_pct": s.change_pct,
                }
                for s in stocks
            ]
        finally:
            db.close()

    def get_data_stats(self) -> dict:
        """Get statistics about data in database."""
        db = self._get_db()
        try:
            from sqlalchemy import func

            stock_count = db.execute(select(func.count(Stock.id))).scalar()
            price_count = db.execute(select(func.count(PriceHistory.id))).scalar()

            # Date range
            min_date = db.execute(select(func.min(PriceHistory.date))).scalar()
            max_date = db.execute(select(func.max(PriceHistory.date))).scalar()

            # Stocks with prices
            stocks_with_data = db.execute(
                select(func.count(func.distinct(PriceHistory.stock_id)))
            ).scalar()

            return {
                "stocks": stock_count,
                "stocks_with_data": stocks_with_data,
                "price_records": price_count,
                "date_range": {
                    "from": str(min_date) if min_date else None,
                    "to": str(max_date) if max_date else None,
                }
            }
        finally:
            db.close()
