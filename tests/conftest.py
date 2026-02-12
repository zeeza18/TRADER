"""Pytest configuration and fixtures."""

import os
import pytest
from decimal import Decimal

# Set test environment
os.environ["APP_ENV"] = "testing"
os.environ["PAPER_TRADING"] = "true"


@pytest.fixture
def sample_stock_data():
    """Sample stock data for testing."""
    return {
        "symbol": "RELIANCE",
        "name": "Reliance Industries Ltd",
        "sector": "Energy",
        "current_price": 2500.00,
        "previous_close": 2480.00,
    }


@pytest.fixture
def sample_portfolio():
    """Sample portfolio state for testing."""
    return {
        "total_capital": 500000,
        "cash_available": 400000,
        "open_positions": 2,
        "sector_exposure": {"IT": 50000, "Banking": 50000},
        "daily_pnl_pct": 0.5,
        "weekly_pnl_pct": 1.2,
        "consecutive_losses": 0,
    }


@pytest.fixture
def sample_technical_indicators():
    """Sample technical indicators for testing."""
    return {
        "rsi": 55.0,
        "macd": 10.5,
        "macd_signal": 8.2,
        "macd_bullish": True,
        "sma_20": 2450.0,
        "ema_20": 2460.0,
        "above_sma_20": True,
        "above_ema_20": True,
        "bb_upper": 2600.0,
        "bb_lower": 2350.0,
        "atr": 45.0,
        "volume_ratio": 1.2,
    }


@pytest.fixture
def sample_news_articles():
    """Sample news articles for testing."""
    return [
        {
            "title": "Reliance reports strong Q3 earnings",
            "summary": "Company beats analyst expectations with 15% revenue growth",
            "source": "Moneycontrol",
            "impact_score": 75,
        },
        {
            "title": "Oil prices surge, benefiting energy sector",
            "summary": "Crude oil crosses $80, positive for Reliance refining margins",
            "source": "Economic Times",
            "impact_score": 60,
        },
    ]
