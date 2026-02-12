"""Risk management and position sizing."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from src.core.config import settings
from src.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class RiskAssessment:
    """Result of risk assessment."""

    approved: bool
    position_size: int  # Number of shares
    position_value: Decimal
    risk_amount: Decimal
    stop_loss_price: Decimal
    risk_reward_ratio: float
    concerns: list[str]
    reasoning: str


class RiskManager:
    """
    Risk management system enforcing position sizing and portfolio rules.

    Rules:
    - 2% max risk per trade
    - 15% max position size
    - 7 max open positions
    - 30% max sector concentration
    - Circuit breakers for drawdowns
    """

    def __init__(
        self,
        capital: float | None = None,
        max_risk_per_trade: float | None = None,
        max_position_pct: float | None = None,
        max_positions: int | None = None,
        max_sector_pct: float | None = None,
    ):
        self.capital = capital or settings.initial_capital
        self.max_risk_per_trade = max_risk_per_trade or settings.max_risk_per_trade_pct
        self.max_position_pct = max_position_pct or settings.max_position_pct
        self.max_positions = max_positions or settings.max_positions
        self.max_sector_pct = max_sector_pct or settings.max_sector_pct
        self.logger = logger

    def assess_trade(
        self,
        symbol: str,
        entry_price: float,
        stop_loss: float,
        target_price: float,
        sector: str,
        portfolio: dict[str, Any],
    ) -> RiskAssessment:
        """
        Assess whether a trade should be taken and calculate position size.

        Args:
            symbol: Stock symbol
            entry_price: Proposed entry price
            stop_loss: Stop loss price
            target_price: Target price
            sector: Stock sector
            portfolio: Current portfolio state

        Returns:
            RiskAssessment with approval status and sizing
        """
        concerns = []
        approved = True

        # Get portfolio state
        cash_available = portfolio.get("cash_available", self.capital)
        open_positions = portfolio.get("open_positions", 0)
        sector_exposure = portfolio.get("sector_exposure", {})
        daily_pnl = portfolio.get("daily_pnl_pct", 0)
        weekly_pnl = portfolio.get("weekly_pnl_pct", 0)
        consecutive_losses = portfolio.get("consecutive_losses", 0)

        # Circuit breaker checks
        if daily_pnl <= -3:
            approved = False
            concerns.append(f"Daily loss circuit breaker hit ({daily_pnl}%)")

        if weekly_pnl <= -8:
            approved = False
            concerns.append(f"Weekly loss circuit breaker hit ({weekly_pnl}%)")

        if consecutive_losses >= 5:
            approved = False
            concerns.append(f"5 consecutive losses - pause trading")

        # Position count check
        if open_positions >= self.max_positions:
            approved = False
            concerns.append(f"Max positions reached ({open_positions}/{self.max_positions})")

        # Sector concentration check
        current_sector_exposure = sector_exposure.get(sector, 0)
        if current_sector_exposure >= self.max_sector_pct * self.capital:
            approved = False
            concerns.append(f"Sector {sector} at max exposure")

        # Calculate position size
        risk_per_share = abs(entry_price - stop_loss)
        if risk_per_share <= 0:
            approved = False
            concerns.append("Invalid stop loss (at or above entry)")
            risk_per_share = entry_price * 0.05  # Default 5% for calculation

        risk_amount = self.capital * self.max_risk_per_trade
        shares_by_risk = int(risk_amount / risk_per_share)

        max_position_value = min(
            self.capital * self.max_position_pct,
            cash_available,
        )
        shares_by_position = int(max_position_value / entry_price)

        # Check sector room
        sector_room = (self.max_sector_pct * self.capital) - current_sector_exposure
        shares_by_sector = int(sector_room / entry_price) if sector_room > 0 else 0

        # Take minimum
        position_size = max(0, min(shares_by_risk, shares_by_position, shares_by_sector))
        position_value = Decimal(str(position_size * entry_price))
        actual_risk = Decimal(str(position_size * risk_per_share))

        # Validate position size
        if position_size <= 0:
            approved = False
            concerns.append("Calculated position size is zero")

        if position_value < 1000:  # Minimum trade size
            approved = False
            concerns.append(f"Position value too small: Rs.{position_value}")

        # Calculate risk/reward
        reward_per_share = target_price - entry_price
        if risk_per_share > 0:
            risk_reward = reward_per_share / risk_per_share
        else:
            risk_reward = 0

        if risk_reward < 1.5:
            concerns.append(f"Risk/reward below 1.5 ({risk_reward:.2f})")
            if risk_reward < 1.0:
                approved = False

        # Build reasoning
        if approved:
            reasoning = (
                f"Trade approved. Position: {position_size} shares @ Rs.{entry_price:.2f} = "
                f"Rs.{position_value:,.0f} ({float(position_value)/self.capital*100:.1f}% of capital). "
                f"Risk: Rs.{actual_risk:,.0f} ({float(actual_risk)/self.capital*100:.2f}%). "
                f"R:R = {risk_reward:.2f}"
            )
        else:
            reasoning = f"Trade rejected. Concerns: {'; '.join(concerns)}"

        self.logger.info(
            "Risk assessment complete",
            symbol=symbol,
            approved=approved,
            position_size=position_size,
            concerns=concerns,
        )

        return RiskAssessment(
            approved=approved,
            position_size=position_size,
            position_value=position_value,
            risk_amount=actual_risk,
            stop_loss_price=Decimal(str(stop_loss)),
            risk_reward_ratio=risk_reward,
            concerns=concerns,
            reasoning=reasoning,
        )

    def calculate_stop_loss(
        self,
        entry_price: float,
        atr: float | None = None,
        support_level: float | None = None,
        method: str = "percentage",
    ) -> float:
        """
        Calculate stop loss price using various methods.

        Methods:
        - percentage: Fixed 5% below entry
        - atr: 2x ATR below entry
        - support: Just below support level
        - combined: Most conservative of all
        """
        stops = []

        # Percentage method (default 5%)
        pct_stop = entry_price * 0.95
        stops.append(pct_stop)

        # ATR method
        if atr:
            atr_stop = entry_price - (2 * atr)
            stops.append(atr_stop)

        # Support level method
        if support_level and support_level < entry_price:
            support_stop = support_level * 0.99  # Just below support
            stops.append(support_stop)

        if method == "percentage":
            return pct_stop
        elif method == "atr" and atr:
            return entry_price - (2 * atr)
        elif method == "support" and support_level:
            return support_level * 0.99
        else:  # combined - most conservative
            return max(stops)  # Highest stop = tightest risk

    def calculate_trailing_stop(
        self,
        entry_price: float,
        current_price: float,
        highest_price: float,
        initial_stop_pct: float = 0.05,
        trail_pct: float = 0.08,
        activation_pct: float = 0.10,
    ) -> float:
        """
        Calculate trailing stop price.

        Args:
            entry_price: Original entry price
            current_price: Current market price
            highest_price: Highest price since entry
            initial_stop_pct: Initial stop percentage (5%)
            trail_pct: Trailing stop percentage (8%)
            activation_pct: Profit % to activate trailing (10%)
        """
        initial_stop = entry_price * (1 - initial_stop_pct)

        # Check if trailing stop should activate
        profit_pct = (highest_price - entry_price) / entry_price

        if profit_pct >= activation_pct:
            # Activate trailing stop
            trailing_stop = highest_price * (1 - trail_pct)
            return max(initial_stop, trailing_stop)
        else:
            return initial_stop

    def get_portfolio_risk_metrics(self, portfolio: dict[str, Any]) -> dict[str, Any]:
        """Calculate portfolio-level risk metrics."""
        positions = portfolio.get("positions", [])
        total_value = portfolio.get("total_value", self.capital)

        if not positions:
            return {
                "total_exposure": 0,
                "sector_concentration": {},
                "max_single_position": 0,
                "total_risk": 0,
                "diversification_score": 100,
            }

        # Calculate metrics
        total_exposure = sum(p.get("market_value", 0) for p in positions)
        sector_values = {}
        max_position = 0

        for pos in positions:
            sector = pos.get("sector", "Unknown")
            value = pos.get("market_value", 0)

            sector_values[sector] = sector_values.get(sector, 0) + value
            max_position = max(max_position, value)

        # Sector concentration (Herfindahl index)
        if total_exposure > 0:
            sector_shares = [v / total_exposure for v in sector_values.values()]
            herfindahl = sum(s ** 2 for s in sector_shares)
            diversification_score = int((1 - herfindahl) * 100)
        else:
            diversification_score = 100

        return {
            "total_exposure": total_exposure,
            "exposure_pct": total_exposure / total_value * 100 if total_value else 0,
            "sector_concentration": {k: v / total_value * 100 for k, v in sector_values.items()},
            "max_single_position": max_position,
            "max_position_pct": max_position / total_value * 100 if total_value else 0,
            "position_count": len(positions),
            "diversification_score": diversification_score,
        }
