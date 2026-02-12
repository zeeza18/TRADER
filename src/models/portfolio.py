"""Portfolio, positions, trades, and watchlist models."""

from datetime import datetime
from decimal import Decimal
from typing import Optional, TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from src.models.user import User
    from src.models.instruments import Stock, StockSignal


class Portfolio(Base, TimestampMixin):
    """User's portfolio summary."""

    __tablename__ = "portfolios"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True)

    # Capital
    initial_capital: Mapped[Decimal] = mapped_column(Numeric(15, 2), default=500000)
    current_capital: Mapped[Decimal] = mapped_column(Numeric(15, 2), default=500000)
    cash_available: Mapped[Decimal] = mapped_column(Numeric(15, 2), default=500000)

    # P&L
    total_realized_pnl: Mapped[Decimal] = mapped_column(Numeric(15, 2), default=0)
    total_unrealized_pnl: Mapped[Decimal] = mapped_column(Numeric(15, 2), default=0)

    # Stats
    total_trades: Mapped[int] = mapped_column(Integer, default=0)
    winning_trades: Mapped[int] = mapped_column(Integer, default=0)
    losing_trades: Mapped[int] = mapped_column(Integer, default=0)

    # Daily tracking
    daily_pnl: Mapped[Decimal] = mapped_column(Numeric(15, 2), default=0)
    weekly_pnl: Mapped[Decimal] = mapped_column(Numeric(15, 2), default=0)
    monthly_pnl: Mapped[Decimal] = mapped_column(Numeric(15, 2), default=0)

    # Risk tracking
    max_drawdown: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=0)
    consecutive_losses: Mapped[int] = mapped_column(Integer, default=0)

    # Relationship
    user: Mapped["User"] = relationship(back_populates="portfolio")

    def __repr__(self) -> str:
        return f"<Portfolio user={self.user_id} capital={self.current_capital}>"

    @property
    def total_pnl(self) -> Decimal:
        return self.total_realized_pnl + self.total_unrealized_pnl

    @property
    def total_return_pct(self) -> float:
        if self.initial_capital > 0:
            return float((self.current_capital - self.initial_capital) / self.initial_capital * 100)
        return 0.0

    @property
    def win_rate(self) -> float:
        total = self.winning_trades + self.losing_trades
        if total > 0:
            return self.winning_trades / total * 100
        return 0.0


class Position(Base, TimestampMixin):
    """Current open positions for a user."""

    __tablename__ = "positions"
    __table_args__ = (
        Index("ix_position_user_stock", "user_id", "stock_id"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    stock_id: Mapped[int] = mapped_column(ForeignKey("stocks.id"), index=True)

    # Position details
    quantity: Mapped[int] = mapped_column(Integer)
    avg_entry_price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    current_price: Mapped[Decimal] = mapped_column(Numeric(12, 2))

    # Risk management
    stop_loss: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    target_price: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 2))
    trailing_stop: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 2))

    # Strategy
    strategy: Mapped[str] = mapped_column(String(50), default="manual")
    signal_id: Mapped[Optional[int]] = mapped_column(ForeignKey("stock_signals.id"))

    # Status
    status: Mapped[str] = mapped_column(String(20), default="open")  # open, partial, closed

    # Timestamps
    opened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    closed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    # Relationships
    user: Mapped["User"] = relationship(back_populates="positions")
    stock: Mapped["Stock"] = relationship()
    signal: Mapped[Optional["StockSignal"]] = relationship()

    def __repr__(self) -> str:
        return f"<Position {self.stock_id} qty={self.quantity}>"

    @property
    def market_value(self) -> Decimal:
        return self.current_price * self.quantity

    @property
    def cost_basis(self) -> Decimal:
        return self.avg_entry_price * self.quantity

    @property
    def unrealized_pnl(self) -> Decimal:
        return self.market_value - self.cost_basis

    @property
    def unrealized_pnl_pct(self) -> float:
        if self.cost_basis > 0:
            return float(self.unrealized_pnl / self.cost_basis * 100)
        return 0.0


class Trade(Base, TimestampMixin):
    """Trade history for a user."""

    __tablename__ = "trades"
    __table_args__ = (
        Index("ix_trade_user_date", "user_id", "executed_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    stock_id: Mapped[int] = mapped_column(ForeignKey("stocks.id"), index=True)
    position_id: Mapped[Optional[int]] = mapped_column(ForeignKey("positions.id"))
    signal_id: Mapped[Optional[int]] = mapped_column(ForeignKey("stock_signals.id"))

    # Trade details
    side: Mapped[str] = mapped_column(String(4))  # buy, sell
    quantity: Mapped[int] = mapped_column(Integer)
    price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    amount: Mapped[Decimal] = mapped_column(Numeric(15, 2))

    # Execution
    order_type: Mapped[str] = mapped_column(String(20), default="market")  # market, limit
    status: Mapped[str] = mapped_column(String(20), default="executed")  # pending, executed, cancelled
    broker_order_id: Mapped[Optional[str]] = mapped_column(String(50))

    # P&L (for sell trades)
    realized_pnl: Mapped[Optional[Decimal]] = mapped_column(Numeric(15, 2))

    # Fees
    brokerage: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0)
    taxes: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0)

    # Strategy
    strategy: Mapped[str] = mapped_column(String(50), default="manual")
    notes: Mapped[Optional[str]] = mapped_column(Text)

    # Timestamp
    executed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    # Relationships
    user: Mapped["User"] = relationship(back_populates="trades")
    stock: Mapped["Stock"] = relationship()
    signal: Mapped[Optional["StockSignal"]] = relationship()

    def __repr__(self) -> str:
        return f"<Trade {self.side} {self.quantity} @ {self.price}>"


class Watchlist(Base, TimestampMixin):
    """User's watchlist of stocks to monitor."""

    __tablename__ = "watchlist"
    __table_args__ = (
        Index("ix_watchlist_user_stock", "user_id", "stock_id", unique=True),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    stock_id: Mapped[int] = mapped_column(ForeignKey("stocks.id"), index=True)

    # User notes
    notes: Mapped[Optional[str]] = mapped_column(Text)
    alert_price_above: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 2))
    alert_price_below: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 2))

    # Relationships
    user: Mapped["User"] = relationship(back_populates="watchlist")
    stock: Mapped["Stock"] = relationship()

    def __repr__(self) -> str:
        return f"<Watchlist user={self.user_id} stock={self.stock_id}>"
