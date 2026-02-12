"""Database models.

Separate tables for each instrument type:
- stocks + stock_prices: NSE/BSE listed stocks
- etfs + etf_prices: Exchange traded funds
- indices + index_prices: Market indices (NIFTY, BANKNIFTY, etc.)
- crypto + crypto_prices: Cryptocurrencies
- commodities + commodity_prices: MCX commodities (Gold, Silver, Crude Oil)
- mutual_funds + mutual_fund_navs: AMFI mutual funds
- bonds + bond_prices: Government and corporate bonds

Supporting tables:
- market_snapshots: Daily market-wide data (VIX, breadth, sectors)
- institutional_activity: FII/DII flows, bulk deals
- news_items + news_mentions: News with stock linking
- social_posts + social_stock_mentions: Social media sentiment
- trend_records: Google Trends/FOMO data
- stock_signals + stock_scores: Trading signals and composite scores

User & Trading:
- users + sessions: User authentication
- portfolios + positions + trades + watchlist: Trading system
"""

from src.models.base import Base, TimestampMixin

# Instrument models (instruments.py)
from src.models.instruments import (
    # Stocks
    Stock,
    StockPrice,
    # ETFs
    ETF,
    ETFPrice,
    # Indices
    Index,
    IndexPrice,
    # Crypto
    Crypto,
    CryptoPrice,
    # Commodities
    Commodity,
    CommodityPrice,
    # Mutual Funds
    MutualFund,
    MutualFundNAV,
    # Bonds
    Bond,
    BondPrice,
    # Market Data
    MarketSnapshot,
    InstitutionalActivity,
    # News
    NewsItem,
    NewsMention,
    # Social
    SocialPost,
    SocialStockMention,
    # Trends
    TrendRecord,
    # Signals & Scores
    StockSignal,
    StockScore,
    # Enums
    Exchange,
    Sector,
)

# User & Auth
from src.models.user import User, Session, INVITE_CODE, JWT_SECRET, JWT_ALGORITHM

# Portfolio & Trading
from src.models.portfolio import Portfolio, Position, Trade, Watchlist

__all__ = [
    # Base
    "Base",
    "TimestampMixin",
    # Stocks
    "Stock",
    "StockPrice",
    # ETFs
    "ETF",
    "ETFPrice",
    # Indices
    "Index",
    "IndexPrice",
    # Crypto
    "Crypto",
    "CryptoPrice",
    # Commodities
    "Commodity",
    "CommodityPrice",
    # Mutual Funds
    "MutualFund",
    "MutualFundNAV",
    # Bonds
    "Bond",
    "BondPrice",
    # Market Data
    "MarketSnapshot",
    "InstitutionalActivity",
    # News
    "NewsItem",
    "NewsMention",
    # Social
    "SocialPost",
    "SocialStockMention",
    # Trends
    "TrendRecord",
    # Signals & Scores
    "StockSignal",
    "StockScore",
    # Enums
    "Exchange",
    "Sector",
    # User & Auth
    "User",
    "Session",
    "INVITE_CODE",
    "JWT_SECRET",
    "JWT_ALGORITHM",
    # Portfolio & Trading
    "Portfolio",
    "Position",
    "Trade",
    "Watchlist",
]
