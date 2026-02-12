"""Paper trading execution for testing strategies."""

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Any
import json
from pathlib import Path

from src.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class PaperPosition:
    """A paper trading position."""

    symbol: str
    quantity: int
    entry_price: Decimal
    current_price: Decimal
    stop_loss: Decimal
    target_1: Decimal | None = None
    target_2: Decimal | None = None
    strategy: str = ""
    opened_at: datetime = field(default_factory=datetime.utcnow)

    @property
    def market_value(self) -> Decimal:
        return self.current_price * self.quantity

    @property
    def cost_basis(self) -> Decimal:
        return self.entry_price * self.quantity

    @property
    def unrealized_pnl(self) -> Decimal:
        return self.market_value - self.cost_basis

    @property
    def unrealized_pnl_pct(self) -> float:
        if self.cost_basis > 0:
            return float(self.unrealized_pnl / self.cost_basis * 100)
        return 0.0


@dataclass
class PaperTrade:
    """A completed paper trade."""

    symbol: str
    side: str  # buy, sell
    quantity: int
    price: Decimal
    timestamp: datetime = field(default_factory=datetime.utcnow)
    order_id: str = ""
    strategy: str = ""
    pnl: Decimal | None = None


class PaperTrader:
    """
    Paper trading system for testing strategies without real money.

    Simulates order execution, position management, and P&L tracking.
    """

    def __init__(
        self,
        initial_capital: float = 500000,
        data_dir: str = "data/paper_trading",
    ):
        self.initial_capital = Decimal(str(initial_capital))
        self.cash = self.initial_capital
        self.positions: dict[str, PaperPosition] = {}
        self.trades: list[PaperTrade] = []
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.logger = logger
        self._order_counter = 0

        # Load existing state if available
        self._load_state()

    def _generate_order_id(self) -> str:
        """Generate unique order ID."""
        self._order_counter += 1
        return f"PAPER-{datetime.utcnow().strftime('%Y%m%d')}-{self._order_counter:04d}"

    def buy(
        self,
        symbol: str,
        quantity: int,
        price: float,
        stop_loss: float,
        target_1: float | None = None,
        target_2: float | None = None,
        strategy: str = "",
    ) -> dict[str, Any]:
        """Execute a paper buy order."""
        price_dec = Decimal(str(price))
        cost = price_dec * quantity

        if cost > self.cash:
            return {
                "success": False,
                "error": f"Insufficient cash. Need Rs.{cost}, have Rs.{self.cash}",
            }

        if symbol in self.positions:
            # Add to existing position
            pos = self.positions[symbol]
            total_cost = pos.cost_basis + cost
            total_qty = pos.quantity + quantity
            pos.entry_price = total_cost / total_qty
            pos.quantity = total_qty
            pos.current_price = price_dec
        else:
            # New position
            self.positions[symbol] = PaperPosition(
                symbol=symbol,
                quantity=quantity,
                entry_price=price_dec,
                current_price=price_dec,
                stop_loss=Decimal(str(stop_loss)),
                target_1=Decimal(str(target_1)) if target_1 else None,
                target_2=Decimal(str(target_2)) if target_2 else None,
                strategy=strategy,
            )

        self.cash -= cost
        order_id = self._generate_order_id()

        trade = PaperTrade(
            symbol=symbol,
            side="buy",
            quantity=quantity,
            price=price_dec,
            order_id=order_id,
            strategy=strategy,
        )
        self.trades.append(trade)
        self._save_state()

        self.logger.info(
            "Paper BUY executed",
            symbol=symbol,
            quantity=quantity,
            price=price,
            order_id=order_id,
        )

        return {
            "success": True,
            "order_id": order_id,
            "symbol": symbol,
            "quantity": quantity,
            "price": float(price_dec),
            "cost": float(cost),
            "cash_remaining": float(self.cash),
        }

    def sell(
        self,
        symbol: str,
        quantity: int | None = None,
        price: float | None = None,
        reason: str = "",
    ) -> dict[str, Any]:
        """Execute a paper sell order."""
        if symbol not in self.positions:
            return {"success": False, "error": f"No position in {symbol}"}

        pos = self.positions[symbol]
        quantity = quantity or pos.quantity
        price_dec = Decimal(str(price)) if price else pos.current_price

        if quantity > pos.quantity:
            return {
                "success": False,
                "error": f"Cannot sell {quantity} shares, only have {pos.quantity}",
            }

        proceeds = price_dec * quantity
        cost_basis = pos.entry_price * quantity
        pnl = proceeds - cost_basis

        # Update position or remove
        if quantity == pos.quantity:
            del self.positions[symbol]
        else:
            pos.quantity -= quantity

        self.cash += proceeds
        order_id = self._generate_order_id()

        trade = PaperTrade(
            symbol=symbol,
            side="sell",
            quantity=quantity,
            price=price_dec,
            order_id=order_id,
            strategy=pos.strategy,
            pnl=pnl,
        )
        self.trades.append(trade)
        self._save_state()

        self.logger.info(
            "Paper SELL executed",
            symbol=symbol,
            quantity=quantity,
            price=float(price_dec),
            pnl=float(pnl),
            reason=reason,
        )

        return {
            "success": True,
            "order_id": order_id,
            "symbol": symbol,
            "quantity": quantity,
            "price": float(price_dec),
            "proceeds": float(proceeds),
            "pnl": float(pnl),
            "pnl_pct": float(pnl / cost_basis * 100) if cost_basis else 0,
            "cash_remaining": float(self.cash),
        }

    def update_prices(self, prices: dict[str, float]) -> None:
        """Update current prices for all positions."""
        for symbol, price in prices.items():
            if symbol in self.positions:
                self.positions[symbol].current_price = Decimal(str(price))

    def check_stop_losses(self, prices: dict[str, float]) -> list[dict[str, Any]]:
        """Check and execute stop losses."""
        triggered = []

        for symbol, price in prices.items():
            if symbol in self.positions:
                pos = self.positions[symbol]
                if Decimal(str(price)) <= pos.stop_loss:
                    result = self.sell(symbol, price=price, reason="stop_loss")
                    if result["success"]:
                        triggered.append(result)

        return triggered

    def check_targets(self, prices: dict[str, float]) -> list[dict[str, Any]]:
        """Check and execute profit targets."""
        triggered = []

        for symbol, price in prices.items():
            if symbol in self.positions:
                pos = self.positions[symbol]
                price_dec = Decimal(str(price))

                # Check target 1 (sell 1/3)
                if pos.target_1 and price_dec >= pos.target_1:
                    qty_to_sell = pos.quantity // 3
                    if qty_to_sell > 0:
                        result = self.sell(symbol, quantity=qty_to_sell, price=price, reason="target_1")
                        if result["success"]:
                            triggered.append(result)
                            pos.target_1 = None  # Clear target

                # Check target 2 (sell 1/3)
                elif pos.target_2 and price_dec >= pos.target_2:
                    qty_to_sell = pos.quantity // 2
                    if qty_to_sell > 0:
                        result = self.sell(symbol, quantity=qty_to_sell, price=price, reason="target_2")
                        if result["success"]:
                            triggered.append(result)
                            pos.target_2 = None

        return triggered

    def get_portfolio_summary(self) -> dict[str, Any]:
        """Get current portfolio summary."""
        total_value = self.cash
        total_cost = Decimal("0")
        unrealized_pnl = Decimal("0")

        positions_list = []
        for symbol, pos in self.positions.items():
            positions_list.append({
                "symbol": symbol,
                "quantity": pos.quantity,
                "entry_price": float(pos.entry_price),
                "current_price": float(pos.current_price),
                "market_value": float(pos.market_value),
                "unrealized_pnl": float(pos.unrealized_pnl),
                "unrealized_pnl_pct": pos.unrealized_pnl_pct,
                "stop_loss": float(pos.stop_loss),
                "strategy": pos.strategy,
            })
            total_value += pos.market_value
            total_cost += pos.cost_basis
            unrealized_pnl += pos.unrealized_pnl

        # Calculate realized P&L
        realized_pnl = sum(
            t.pnl for t in self.trades if t.pnl is not None
        )

        return {
            "cash": float(self.cash),
            "positions_value": float(total_value - self.cash),
            "total_value": float(total_value),
            "initial_capital": float(self.initial_capital),
            "total_pnl": float(total_value - self.initial_capital),
            "total_pnl_pct": float((total_value - self.initial_capital) / self.initial_capital * 100),
            "unrealized_pnl": float(unrealized_pnl),
            "realized_pnl": float(realized_pnl) if realized_pnl else 0,
            "positions": positions_list,
            "position_count": len(self.positions),
            "trade_count": len(self.trades),
        }

    def get_trade_history(self, limit: int = 50) -> list[dict[str, Any]]:
        """Get recent trade history."""
        trades = sorted(self.trades, key=lambda t: t.timestamp, reverse=True)[:limit]
        return [
            {
                "order_id": t.order_id,
                "symbol": t.symbol,
                "side": t.side,
                "quantity": t.quantity,
                "price": float(t.price),
                "pnl": float(t.pnl) if t.pnl else None,
                "strategy": t.strategy,
                "timestamp": t.timestamp.isoformat(),
            }
            for t in trades
        ]

    def _save_state(self) -> None:
        """Save trading state to file."""
        state = {
            "cash": str(self.cash),
            "positions": {
                symbol: {
                    "quantity": pos.quantity,
                    "entry_price": str(pos.entry_price),
                    "current_price": str(pos.current_price),
                    "stop_loss": str(pos.stop_loss),
                    "target_1": str(pos.target_1) if pos.target_1 else None,
                    "target_2": str(pos.target_2) if pos.target_2 else None,
                    "strategy": pos.strategy,
                    "opened_at": pos.opened_at.isoformat(),
                }
                for symbol, pos in self.positions.items()
            },
            "order_counter": self._order_counter,
        }

        state_file = self.data_dir / "state.json"
        with open(state_file, "w") as f:
            json.dump(state, f, indent=2)

    def _load_state(self) -> None:
        """Load trading state from file."""
        state_file = self.data_dir / "state.json"
        if not state_file.exists():
            return

        try:
            with open(state_file) as f:
                state = json.load(f)

            self.cash = Decimal(state["cash"])
            self._order_counter = state.get("order_counter", 0)

            for symbol, pos_data in state.get("positions", {}).items():
                self.positions[symbol] = PaperPosition(
                    symbol=symbol,
                    quantity=pos_data["quantity"],
                    entry_price=Decimal(pos_data["entry_price"]),
                    current_price=Decimal(pos_data["current_price"]),
                    stop_loss=Decimal(pos_data["stop_loss"]),
                    target_1=Decimal(pos_data["target_1"]) if pos_data.get("target_1") else None,
                    target_2=Decimal(pos_data["target_2"]) if pos_data.get("target_2") else None,
                    strategy=pos_data.get("strategy", ""),
                    opened_at=datetime.fromisoformat(pos_data["opened_at"]),
                )

            self.logger.info(f"Loaded paper trading state: {len(self.positions)} positions")

        except Exception as e:
            self.logger.error(f"Error loading state: {e}")
