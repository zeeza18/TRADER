"""Tests for risk management module."""

import pytest
from decimal import Decimal

from src.risk.manager import RiskManager, RiskAssessment


class TestRiskManager:
    """Tests for RiskManager class."""

    def test_assess_trade_approved(self, sample_portfolio):
        """Test trade assessment with valid parameters."""
        rm = RiskManager(capital=500000)

        result = rm.assess_trade(
            symbol="RELIANCE",
            entry_price=2500,
            stop_loss=2375,  # 5% below
            target_price=2875,  # 15% above
            sector="Energy",
            portfolio=sample_portfolio,
        )

        assert isinstance(result, RiskAssessment)
        assert result.approved is True
        assert result.position_size > 0
        assert result.risk_reward_ratio >= 1.5

    def test_assess_trade_max_positions(self, sample_portfolio):
        """Test rejection when max positions reached."""
        rm = RiskManager(capital=500000, max_positions=2)
        sample_portfolio["open_positions"] = 2

        result = rm.assess_trade(
            symbol="TCS",
            entry_price=3500,
            stop_loss=3325,
            target_price=4025,
            sector="IT",
            portfolio=sample_portfolio,
        )

        assert result.approved is False
        assert "Max positions" in str(result.concerns)

    def test_assess_trade_daily_circuit_breaker(self, sample_portfolio):
        """Test rejection when daily loss exceeds threshold."""
        rm = RiskManager(capital=500000)
        sample_portfolio["daily_pnl_pct"] = -3.5  # Below -3% threshold

        result = rm.assess_trade(
            symbol="INFY",
            entry_price=1500,
            stop_loss=1425,
            target_price=1725,
            sector="IT",
            portfolio=sample_portfolio,
        )

        assert result.approved is False
        assert "Daily loss circuit breaker" in str(result.concerns)

    def test_calculate_stop_loss_percentage(self):
        """Test percentage-based stop loss calculation."""
        rm = RiskManager()
        stop = rm.calculate_stop_loss(entry_price=1000, method="percentage")
        assert stop == 950  # 5% below

    def test_calculate_stop_loss_atr(self):
        """Test ATR-based stop loss calculation."""
        rm = RiskManager()
        stop = rm.calculate_stop_loss(entry_price=1000, atr=25, method="atr")
        assert stop == 950  # 2 * ATR below

    def test_calculate_trailing_stop_not_activated(self):
        """Test trailing stop before activation threshold."""
        rm = RiskManager()
        stop = rm.calculate_trailing_stop(
            entry_price=1000,
            current_price=1050,  # 5% up
            highest_price=1050,
            activation_pct=0.10,  # Needs 10% to activate
        )
        # Should return initial stop (5% below entry)
        assert stop == 950

    def test_calculate_trailing_stop_activated(self):
        """Test trailing stop after activation threshold."""
        rm = RiskManager()
        stop = rm.calculate_trailing_stop(
            entry_price=1000,
            current_price=1150,
            highest_price=1150,  # 15% up - exceeds 10% activation
            activation_pct=0.10,
            trail_pct=0.08,
        )
        # Should trail 8% below highest
        assert stop == 1058  # 1150 * 0.92

    def test_position_sizing_respects_risk_limit(self, sample_portfolio):
        """Test that position size respects 2% risk rule."""
        rm = RiskManager(capital=500000, max_risk_per_trade=0.02)

        result = rm.assess_trade(
            symbol="TEST",
            entry_price=100,
            stop_loss=95,  # ₹5 risk per share
            target_price=115,
            sector="Test",
            portfolio=sample_portfolio,
        )

        # Max risk = 500000 * 0.02 = 10000
        # Shares = 10000 / 5 = 2000 (by risk)
        # But also limited by max position size
        max_position = 500000 * 0.15 / 100  # 750 shares
        assert result.position_size <= max_position
