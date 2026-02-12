"""
Instrument Models - Separate tables for each type.

Tables:
- stocks: NSE/BSE listed stocks
- etfs: Exchange traded funds
- indices: Market indices (NIFTY, BANKNIFTY, etc.)
- crypto: Cryptocurrencies
- commodities: MCX commodities (Gold, Silver, Crude Oil, etc.)
- mutual_funds: AMFI mutual funds
- bonds: Government and corporate bonds
- stock_prices: OHLCV data for stocks
- etf_prices: OHLCV data for ETFs
- index_prices: OHLCV data for indices
- crypto_prices: Price data for crypto
- commodity_prices: OHLCV data for commodities
- mutual_fund_navs: NAV data for mutual funds
- bond_prices: Price/yield data for bonds
"""

from datetime import datetime, date
from decimal import Decimal
from enum import Enum
from typing import Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Index as DbIndex,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base, TimestampMixin


# ==================== ENUMS ====================

class Exchange(str, Enum):
    """Exchanges."""
    NSE = "NSE"
    BSE = "BSE"
    MCX = "MCX"
    NCDEX = "NCDEX"
    NFO = "NFO"
    BFO = "BFO"
    CDS = "CDS"
    CRYPTO = "CRYPTO"


class Sector(str, Enum):
    """Market sectors."""
    BANKING = "Banking"
    IT = "IT"
    PHARMA = "Pharma"
    HEALTHCARE = "Healthcare"
    AUTO = "Auto"
    FMCG = "FMCG"
    ENERGY = "Energy"
    METALS = "Metals"
    REALTY = "Realty"
    INFRA = "Infra"
    TELECOM = "Telecom"
    MEDIA = "Media"
    FINANCIAL = "Financial"
    CONSUMER = "Consumer"
    CHEMICALS = "Chemicals"
    OTHER = "Other"


# ==================== STOCKS ====================

class Stock(Base, TimestampMixin):
    """NSE/BSE listed stocks."""

    __tablename__ = "stocks"
    __table_args__ = (
        UniqueConstraint("symbol", "exchange", name="uq_stock_symbol_exchange"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    symbol: Mapped[str] = mapped_column(String(50), index=True)
    name: Mapped[str] = mapped_column(String(200))
    isin: Mapped[Optional[str]] = mapped_column(String(20))
    exchange: Mapped[str] = mapped_column(String(10), default="NSE")

    # Classification
    sector: Mapped[Optional[str]] = mapped_column(String(50))
    industry: Mapped[Optional[str]] = mapped_column(String(100))

    # Market data
    market_cap: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 2))
    market_cap_category: Mapped[Optional[str]] = mapped_column(String(20))  # large/mid/small

    # Flags
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_fno: Mapped[bool] = mapped_column(Boolean, default=False)
    in_nifty50: Mapped[bool] = mapped_column(Boolean, default=False)
    in_nifty100: Mapped[bool] = mapped_column(Boolean, default=False)
    in_nifty500: Mapped[bool] = mapped_column(Boolean, default=False)

    # Relationships
    prices: Mapped[list["StockPrice"]] = relationship(back_populates="stock", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Stock {self.symbol}>"


class StockPrice(Base, TimestampMixin):
    """Daily OHLCV data for stocks."""

    __tablename__ = "stock_prices"
    __table_args__ = (
        UniqueConstraint("stock_id", "date", name="uq_stock_price_date"),
        DbIndex("ix_stock_price_date", "stock_id", "date"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    stock_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("stocks.id", ondelete="CASCADE"))
    date: Mapped[date] = mapped_column(Date, index=True)

    open: Mapped[Decimal] = mapped_column(Numeric(14, 4))
    high: Mapped[Decimal] = mapped_column(Numeric(14, 4))
    low: Mapped[Decimal] = mapped_column(Numeric(14, 4))
    close: Mapped[Decimal] = mapped_column(Numeric(14, 4))
    volume: Mapped[int] = mapped_column(BigInteger)
    adj_close: Mapped[Optional[Decimal]] = mapped_column(Numeric(14, 4))

    # Delivery data (NSE specific)
    delivery_qty: Mapped[Optional[int]] = mapped_column(BigInteger)
    delivery_pct: Mapped[Optional[Decimal]] = mapped_column(Numeric(6, 2))

    # Relationship
    stock: Mapped["Stock"] = relationship(back_populates="prices")


# ==================== ETFs ====================

class ETF(Base, TimestampMixin):
    """Exchange Traded Funds."""

    __tablename__ = "etfs"
    __table_args__ = (
        UniqueConstraint("symbol", "exchange", name="uq_etf_symbol_exchange"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    symbol: Mapped[str] = mapped_column(String(50), index=True)
    name: Mapped[str] = mapped_column(String(200))
    isin: Mapped[Optional[str]] = mapped_column(String(20))
    exchange: Mapped[str] = mapped_column(String(10), default="NSE")

    # ETF specific
    underlying_index: Mapped[Optional[str]] = mapped_column(String(100))
    aum: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 2))  # Assets Under Management
    expense_ratio: Mapped[Optional[Decimal]] = mapped_column(Numeric(6, 4))
    nav: Mapped[Optional[Decimal]] = mapped_column(Numeric(14, 4))

    # Flags
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Relationships
    prices: Mapped[list["ETFPrice"]] = relationship(back_populates="etf", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<ETF {self.symbol}>"


class ETFPrice(Base, TimestampMixin):
    """Daily OHLCV data for ETFs."""

    __tablename__ = "etf_prices"
    __table_args__ = (
        UniqueConstraint("etf_id", "date", name="uq_etf_price_date"),
        DbIndex("ix_etf_price_date", "etf_id", "date"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    etf_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("etfs.id", ondelete="CASCADE"))
    date: Mapped[date] = mapped_column(Date, index=True)

    open: Mapped[Decimal] = mapped_column(Numeric(14, 4))
    high: Mapped[Decimal] = mapped_column(Numeric(14, 4))
    low: Mapped[Decimal] = mapped_column(Numeric(14, 4))
    close: Mapped[Decimal] = mapped_column(Numeric(14, 4))
    volume: Mapped[int] = mapped_column(BigInteger)
    nav: Mapped[Optional[Decimal]] = mapped_column(Numeric(14, 4))

    # Relationship
    etf: Mapped["ETF"] = relationship(back_populates="prices")


# ==================== INDICES ====================

class Index(Base, TimestampMixin):
    """Market Indices (NIFTY, BANKNIFTY, etc.)."""

    __tablename__ = "indices"
    __table_args__ = (
        UniqueConstraint("symbol", name="uq_index_symbol"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    symbol: Mapped[str] = mapped_column(String(100), index=True)
    name: Mapped[str] = mapped_column(String(200))
    exchange: Mapped[str] = mapped_column(String(10), default="NSE")

    # Index specific
    index_type: Mapped[Optional[str]] = mapped_column(String(50))  # broad/sector/thematic
    num_constituents: Mapped[Optional[int]] = mapped_column(Integer)

    # Flags
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_tradeable: Mapped[bool] = mapped_column(Boolean, default=False)  # F&O available

    # Relationships
    prices: Mapped[list["IndexPrice"]] = relationship(back_populates="index", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Index {self.symbol}>"


class IndexPrice(Base, TimestampMixin):
    """Daily OHLCV data for indices."""

    __tablename__ = "index_prices"
    __table_args__ = (
        UniqueConstraint("index_id", "date", name="uq_index_price_date"),
        DbIndex("ix_index_price_date", "index_id", "date"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    index_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("indices.id", ondelete="CASCADE"))
    date: Mapped[date] = mapped_column(Date, index=True)

    open: Mapped[Decimal] = mapped_column(Numeric(14, 4))
    high: Mapped[Decimal] = mapped_column(Numeric(14, 4))
    low: Mapped[Decimal] = mapped_column(Numeric(14, 4))
    close: Mapped[Decimal] = mapped_column(Numeric(14, 4))
    volume: Mapped[Optional[int]] = mapped_column(BigInteger)  # Some indices don't have volume

    # Relationship
    index: Mapped["Index"] = relationship(back_populates="prices")


# ==================== CRYPTO ====================

class Crypto(Base, TimestampMixin):
    """Cryptocurrencies."""

    __tablename__ = "crypto"
    __table_args__ = (
        UniqueConstraint("symbol", name="uq_crypto_symbol"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    symbol: Mapped[str] = mapped_column(String(20), index=True)
    name: Mapped[str] = mapped_column(String(100))
    coingecko_id: Mapped[Optional[str]] = mapped_column(String(100))

    # Crypto specific
    market_cap: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 2))
    market_cap_rank: Mapped[Optional[int]] = mapped_column(Integer)
    circulating_supply: Mapped[Optional[Decimal]] = mapped_column(Numeric(30, 8))
    total_supply: Mapped[Optional[Decimal]] = mapped_column(Numeric(30, 8))

    # Flags
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Relationships
    prices: Mapped[list["CryptoPrice"]] = relationship(back_populates="crypto", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Crypto {self.symbol}>"


class CryptoPrice(Base, TimestampMixin):
    """Daily price data for crypto."""

    __tablename__ = "crypto_prices"
    __table_args__ = (
        UniqueConstraint("crypto_id", "date", name="uq_crypto_price_date"),
        DbIndex("ix_crypto_price_date", "crypto_id", "date"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    crypto_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("crypto.id", ondelete="CASCADE"))
    date: Mapped[date] = mapped_column(Date, index=True)

    price_inr: Mapped[Decimal] = mapped_column(Numeric(20, 8))
    price_usd: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 8))
    volume_24h: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 2))
    market_cap: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 2))
    change_24h: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4))

    # Relationship
    crypto: Mapped["Crypto"] = relationship(back_populates="prices")


# ==================== COMMODITIES ====================

class Commodity(Base, TimestampMixin):
    """Commodities (MCX: Gold, Silver, Crude Oil, etc.)."""

    __tablename__ = "commodities"
    __table_args__ = (
        UniqueConstraint("symbol", "exchange", name="uq_commodity_symbol_exchange"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    symbol: Mapped[str] = mapped_column(String(50), index=True)
    name: Mapped[str] = mapped_column(String(200))
    exchange: Mapped[str] = mapped_column(String(10), default="MCX")

    # Commodity specific
    category: Mapped[Optional[str]] = mapped_column(String(50))  # precious_metals, energy, base_metals, agri
    unit: Mapped[Optional[str]] = mapped_column(String(20))  # kg, barrel, quintal
    lot_size: Mapped[Optional[int]] = mapped_column(Integer)
    tick_size: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4))

    # Contract info
    expiry_date: Mapped[Optional[date]] = mapped_column(Date)
    contract_start: Mapped[Optional[date]] = mapped_column(Date)

    # Flags
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Relationships
    prices: Mapped[list["CommodityPrice"]] = relationship(back_populates="commodity", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Commodity {self.symbol}>"


class CommodityPrice(Base, TimestampMixin):
    """Daily OHLCV data for commodities."""

    __tablename__ = "commodity_prices"
    __table_args__ = (
        UniqueConstraint("commodity_id", "date", name="uq_commodity_price_date"),
        DbIndex("ix_commodity_price_date", "commodity_id", "date"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    commodity_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("commodities.id", ondelete="CASCADE"))
    date: Mapped[date] = mapped_column(Date, index=True)

    open: Mapped[Decimal] = mapped_column(Numeric(14, 4))
    high: Mapped[Decimal] = mapped_column(Numeric(14, 4))
    low: Mapped[Decimal] = mapped_column(Numeric(14, 4))
    close: Mapped[Decimal] = mapped_column(Numeric(14, 4))
    volume: Mapped[Optional[int]] = mapped_column(BigInteger)
    open_interest: Mapped[Optional[int]] = mapped_column(BigInteger)

    # Relationship
    commodity: Mapped["Commodity"] = relationship(back_populates="prices")


# ==================== MUTUAL FUNDS ====================

class MutualFund(Base, TimestampMixin):
    """Mutual Funds (AMFI data)."""

    __tablename__ = "mutual_funds"
    __table_args__ = (
        UniqueConstraint("scheme_code", name="uq_mf_scheme_code"),
        DbIndex("ix_mf_scheme_code", "scheme_code"),
        DbIndex("ix_mf_category", "category"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    scheme_code: Mapped[str] = mapped_column(String(20), index=True)  # AMFI scheme code
    scheme_name: Mapped[str] = mapped_column(String(500))
    isin: Mapped[Optional[str]] = mapped_column(String(20))

    # Fund details
    amc: Mapped[str] = mapped_column(String(200))  # Asset Management Company
    category: Mapped[Optional[str]] = mapped_column(String(100))  # equity, debt, hybrid, etc.
    sub_category: Mapped[Optional[str]] = mapped_column(String(100))  # large_cap, mid_cap, etc.
    fund_type: Mapped[Optional[str]] = mapped_column(String(50))  # open-ended, close-ended

    # Performance
    aum: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 2))  # Assets Under Management
    expense_ratio: Mapped[Optional[Decimal]] = mapped_column(Numeric(6, 4))
    risk_rating: Mapped[Optional[str]] = mapped_column(String(20))  # low, moderate, high

    # Returns (in percentage)
    return_1m: Mapped[Optional[Decimal]] = mapped_column(Numeric(8, 4))
    return_3m: Mapped[Optional[Decimal]] = mapped_column(Numeric(8, 4))
    return_6m: Mapped[Optional[Decimal]] = mapped_column(Numeric(8, 4))
    return_1y: Mapped[Optional[Decimal]] = mapped_column(Numeric(8, 4))
    return_3y: Mapped[Optional[Decimal]] = mapped_column(Numeric(8, 4))
    return_5y: Mapped[Optional[Decimal]] = mapped_column(Numeric(8, 4))

    # Benchmark
    benchmark_index: Mapped[Optional[str]] = mapped_column(String(100))

    # Flags
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Relationships
    navs: Mapped[list["MutualFundNAV"]] = relationship(back_populates="fund", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<MutualFund {self.scheme_code}>"


class MutualFundNAV(Base, TimestampMixin):
    """Daily NAV data for mutual funds."""

    __tablename__ = "mutual_fund_navs"
    __table_args__ = (
        UniqueConstraint("fund_id", "date", name="uq_mf_nav_date"),
        DbIndex("ix_mf_nav_date", "fund_id", "date"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    fund_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("mutual_funds.id", ondelete="CASCADE"))
    date: Mapped[date] = mapped_column(Date, index=True)

    nav: Mapped[Decimal] = mapped_column(Numeric(14, 4))
    repurchase_price: Mapped[Optional[Decimal]] = mapped_column(Numeric(14, 4))
    sale_price: Mapped[Optional[Decimal]] = mapped_column(Numeric(14, 4))

    # Relationship
    fund: Mapped["MutualFund"] = relationship(back_populates="navs")


# ==================== BONDS ====================

class Bond(Base, TimestampMixin):
    """Government and Corporate Bonds."""

    __tablename__ = "bonds"
    __table_args__ = (
        UniqueConstraint("isin", name="uq_bond_isin"),
        DbIndex("ix_bond_isin", "isin"),
        DbIndex("ix_bond_type", "bond_type"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    isin: Mapped[str] = mapped_column(String(20), index=True)
    name: Mapped[str] = mapped_column(String(300))
    symbol: Mapped[Optional[str]] = mapped_column(String(50))

    # Bond details
    bond_type: Mapped[str] = mapped_column(String(50))  # gsec, tbill, corporate, sgb (sovereign gold bond)
    issuer: Mapped[str] = mapped_column(String(200))  # GOI, State, Corporate name

    # Terms
    face_value: Mapped[Decimal] = mapped_column(Numeric(14, 4), default=100)
    coupon_rate: Mapped[Optional[Decimal]] = mapped_column(Numeric(8, 4))  # Annual interest rate %
    coupon_frequency: Mapped[Optional[str]] = mapped_column(String(20))  # annual, semi-annual, quarterly
    issue_date: Mapped[Optional[date]] = mapped_column(Date)
    maturity_date: Mapped[Optional[date]] = mapped_column(Date)

    # Credit
    credit_rating: Mapped[Optional[str]] = mapped_column(String(20))  # AAA, AA+, etc.
    rating_agency: Mapped[Optional[str]] = mapped_column(String(50))  # CRISIL, ICRA, etc.

    # Trading
    exchange: Mapped[Optional[str]] = mapped_column(String(10))  # NSE, BSE
    is_listed: Mapped[bool] = mapped_column(Boolean, default=True)

    # Flags
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Relationships
    prices: Mapped[list["BondPrice"]] = relationship(back_populates="bond", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Bond {self.isin}>"


class BondPrice(Base, TimestampMixin):
    """Daily price/yield data for bonds."""

    __tablename__ = "bond_prices"
    __table_args__ = (
        UniqueConstraint("bond_id", "date", name="uq_bond_price_date"),
        DbIndex("ix_bond_price_date", "bond_id", "date"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    bond_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("bonds.id", ondelete="CASCADE"))
    date: Mapped[date] = mapped_column(Date, index=True)

    # Price
    clean_price: Mapped[Decimal] = mapped_column(Numeric(14, 4))  # Price without accrued interest
    dirty_price: Mapped[Optional[Decimal]] = mapped_column(Numeric(14, 4))  # Price with accrued interest
    accrued_interest: Mapped[Optional[Decimal]] = mapped_column(Numeric(14, 4))

    # Yield
    ytm: Mapped[Optional[Decimal]] = mapped_column(Numeric(8, 4))  # Yield to Maturity
    current_yield: Mapped[Optional[Decimal]] = mapped_column(Numeric(8, 4))
    modified_duration: Mapped[Optional[Decimal]] = mapped_column(Numeric(8, 4))

    # Trading
    volume: Mapped[Optional[int]] = mapped_column(BigInteger)
    trades: Mapped[Optional[int]] = mapped_column(Integer)

    # Relationship
    bond: Mapped["Bond"] = relationship(back_populates="prices")


# ==================== MARKET DATA ====================

class MarketSnapshot(Base, TimestampMixin):
    """Daily market-wide data snapshot."""

    __tablename__ = "market_snapshots"
    __table_args__ = (
        UniqueConstraint("date", name="uq_market_snapshot_date"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    date: Mapped[date] = mapped_column(Date, index=True)

    # Indices
    nifty_close: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 2))
    nifty_change_pct: Mapped[Optional[Decimal]] = mapped_column(Numeric(6, 2))
    banknifty_close: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 2))
    sensex_close: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 2))

    # VIX
    india_vix: Mapped[Optional[Decimal]] = mapped_column(Numeric(8, 2))
    vix_change_pct: Mapped[Optional[Decimal]] = mapped_column(Numeric(6, 2))

    # Breadth
    advances: Mapped[Optional[int]] = mapped_column(Integer)
    declines: Mapped[Optional[int]] = mapped_column(Integer)
    unchanged: Mapped[Optional[int]] = mapped_column(Integer)

    # Sector performance (JSON)
    sector_performance: Mapped[Optional[str]] = mapped_column(Text)


class InstitutionalActivity(Base, TimestampMixin):
    """FII/DII activity and bulk deals."""

    __tablename__ = "institutional_activity"
    __table_args__ = (
        UniqueConstraint("date", "activity_type", "stock_id", "client_name", name="uq_inst_activity"),
        DbIndex("ix_inst_activity_date", "date"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    date: Mapped[date] = mapped_column(Date, index=True)
    activity_type: Mapped[str] = mapped_column(String(20))  # fii_dii, bulk_deal, block_deal

    # For bulk/block deals - link to stock
    stock_id: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("stocks.id"))

    # FII data (market-wide when stock_id is NULL)
    fii_buy: Mapped[Optional[Decimal]] = mapped_column(Numeric(15, 2))
    fii_sell: Mapped[Optional[Decimal]] = mapped_column(Numeric(15, 2))
    fii_net: Mapped[Optional[Decimal]] = mapped_column(Numeric(15, 2))

    # DII data
    dii_buy: Mapped[Optional[Decimal]] = mapped_column(Numeric(15, 2))
    dii_sell: Mapped[Optional[Decimal]] = mapped_column(Numeric(15, 2))
    dii_net: Mapped[Optional[Decimal]] = mapped_column(Numeric(15, 2))

    # For bulk/block deals
    client_name: Mapped[Optional[str]] = mapped_column(String(200))
    deal_type: Mapped[Optional[str]] = mapped_column(String(10))  # BUY/SELL
    quantity: Mapped[Optional[int]] = mapped_column(BigInteger)
    price: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 2))
    remarks: Mapped[Optional[str]] = mapped_column(String(500))


# ==================== NEWS & SOCIAL ====================

class NewsItem(Base, TimestampMixin):
    """News articles."""

    __tablename__ = "news_items"
    __table_args__ = (
        UniqueConstraint("url", name="uq_news_url"),
        DbIndex("ix_news_published", "published_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    source: Mapped[str] = mapped_column(String(100))
    url: Mapped[str] = mapped_column(String(1000), unique=True)
    title: Mapped[str] = mapped_column(String(500))
    content: Mapped[Optional[str]] = mapped_column(Text)
    summary: Mapped[Optional[str]] = mapped_column(Text)

    # AI Analysis
    sentiment_score: Mapped[Optional[Decimal]] = mapped_column(Numeric(4, 3))
    sentiment_label: Mapped[Optional[str]] = mapped_column(String(20))
    impact_score: Mapped[Optional[int]] = mapped_column(Integer)

    # Timestamps
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    is_processed: Mapped[bool] = mapped_column(Boolean, default=False)

    # Relationships
    mentions: Mapped[list["NewsMention"]] = relationship(back_populates="article")


class NewsMention(Base):
    """Links news to mentioned stocks."""

    __tablename__ = "news_mentions"
    __table_args__ = (
        UniqueConstraint("article_id", "stock_id", name="uq_news_mention"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    article_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("news_items.id"))
    stock_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("stocks.id"))
    relevance_score: Mapped[Optional[Decimal]] = mapped_column(Numeric(4, 3))
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False)

    article: Mapped["NewsItem"] = relationship(back_populates="mentions")


class SocialPost(Base, TimestampMixin):
    """Social media posts (Reddit, Twitter)."""

    __tablename__ = "social_posts"
    __table_args__ = (
        UniqueConstraint("platform", "post_id", name="uq_social_post"),
        DbIndex("ix_social_platform_date", "platform", "posted_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    platform: Mapped[str] = mapped_column(String(20))
    post_id: Mapped[str] = mapped_column(String(100))

    title: Mapped[Optional[str]] = mapped_column(String(500))
    content: Mapped[Optional[str]] = mapped_column(Text)
    author: Mapped[str] = mapped_column(String(100))
    url: Mapped[str] = mapped_column(String(500))
    subreddit: Mapped[Optional[str]] = mapped_column(String(100))

    score: Mapped[int] = mapped_column(Integer, default=0)
    comments: Mapped[int] = mapped_column(Integer, default=0)

    sentiment_score: Mapped[Optional[Decimal]] = mapped_column(Numeric(4, 3))
    sentiment_label: Mapped[Optional[str]] = mapped_column(String(20))

    posted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class SocialStockMention(Base):
    """Links social posts to mentioned stocks."""

    __tablename__ = "social_stock_mentions"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    social_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("social_posts.id"))
    stock_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("stocks.id"))


# ==================== TRENDS ====================

class TrendRecord(Base, TimestampMixin):
    """Google Trends data."""

    __tablename__ = "trend_records"
    __table_args__ = (
        DbIndex("ix_trend_stock_date", "stock_id", "recorded_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    stock_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("stocks.id"))

    keyword: Mapped[str] = mapped_column(String(100))
    interest_value: Mapped[int] = mapped_column(Integer)
    interest_avg_7d: Mapped[Optional[int]] = mapped_column(Integer)
    interest_change_pct: Mapped[Optional[Decimal]] = mapped_column(Numeric(8, 2))

    fomo_detected: Mapped[bool] = mapped_column(Boolean, default=False)
    fomo_level: Mapped[Optional[str]] = mapped_column(String(20))

    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


# ==================== SIGNALS & SCORES ====================

class StockSignal(Base, TimestampMixin):
    """Trading signals for stocks."""

    __tablename__ = "stock_signals"
    __table_args__ = (
        DbIndex("ix_signal_stock_date", "stock_id", "generated_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    stock_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("stocks.id"))

    signal_type: Mapped[str] = mapped_column(String(20))  # buy/sell/hold/watch
    confidence: Mapped[int] = mapped_column(Integer)  # 0-100
    strategy: Mapped[str] = mapped_column(String(50))

    reasoning: Mapped[Optional[str]] = mapped_column(Text)

    entry_price: Mapped[Optional[Decimal]] = mapped_column(Numeric(14, 4))
    stop_loss: Mapped[Optional[Decimal]] = mapped_column(Numeric(14, 4))
    target_1: Mapped[Optional[Decimal]] = mapped_column(Numeric(14, 4))
    target_2: Mapped[Optional[Decimal]] = mapped_column(Numeric(14, 4))

    risk_reward: Mapped[Optional[Decimal]] = mapped_column(Numeric(6, 2))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))


class StockScore(Base, TimestampMixin):
    """Composite AI scores for stocks."""

    __tablename__ = "stock_scores"
    __table_args__ = (
        UniqueConstraint("stock_id", "date", name="uq_stock_score_date"),
        DbIndex("ix_score_stock_date", "stock_id", "date"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    stock_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("stocks.id"))
    date: Mapped[date] = mapped_column(Date)

    # Component scores (0-100)
    technical_score: Mapped[Optional[int]] = mapped_column(Integer)
    fundamental_score: Mapped[Optional[int]] = mapped_column(Integer)
    sentiment_score: Mapped[Optional[int]] = mapped_column(Integer)
    momentum_score: Mapped[Optional[int]] = mapped_column(Integer)

    # Composite
    overall_score: Mapped[int] = mapped_column(Integer)
    rating: Mapped[str] = mapped_column(String(20))  # strong_buy, buy, hold, sell, strong_sell

    # Metadata
    reasoning: Mapped[Optional[str]] = mapped_column(Text)
