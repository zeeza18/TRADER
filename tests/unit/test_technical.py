"""Tests for technical analysis module."""

import pytest
import pandas as pd
import numpy as np

from src.analysis.technical import TechnicalAnalyzer


class TestTechnicalAnalyzer:
    """Tests for TechnicalAnalyzer class."""

    @pytest.fixture
    def sample_df(self):
        """Create sample OHLCV dataframe."""
        dates = pd.date_range(start="2024-01-01", periods=100, freq="D")
        np.random.seed(42)

        # Generate realistic price data
        close = 100 + np.cumsum(np.random.randn(100) * 2)
        high = close + np.abs(np.random.randn(100) * 1)
        low = close - np.abs(np.random.randn(100) * 1)
        open_price = close + np.random.randn(100) * 0.5
        volume = np.random.randint(100000, 1000000, 100)

        return pd.DataFrame({
            "open": open_price,
            "high": high,
            "low": low,
            "close": close,
            "volume": volume,
        }, index=dates)

    def test_calculate_all_indicators(self, sample_df):
        """Test that all indicators are calculated."""
        analyzer = TechnicalAnalyzer()
        indicators = analyzer.calculate_all_indicators(sample_df)

        assert "rsi" in indicators
        assert "macd" in indicators
        assert "sma_20" in indicators
        assert "bb_upper" in indicators
        assert "atr" in indicators

    def test_empty_dataframe(self):
        """Test handling of empty dataframe."""
        analyzer = TechnicalAnalyzer()
        indicators = analyzer.calculate_all_indicators(pd.DataFrame())

        assert "error" in indicators

    def test_insufficient_data(self):
        """Test handling of insufficient data."""
        analyzer = TechnicalAnalyzer()
        small_df = pd.DataFrame({
            "open": [100, 101],
            "high": [102, 103],
            "low": [99, 100],
            "close": [101, 102],
            "volume": [1000, 1100],
        })

        indicators = analyzer.calculate_all_indicators(small_df)
        assert "error" in indicators

    def test_rsi_range(self, sample_df):
        """Test that RSI is within valid range."""
        analyzer = TechnicalAnalyzer()
        indicators = analyzer.calculate_all_indicators(sample_df)

        rsi = indicators.get("rsi")
        assert rsi is not None
        assert 0 <= rsi <= 100

    def test_get_signal_bullish(self):
        """Test bullish signal generation."""
        analyzer = TechnicalAnalyzer()

        bullish_indicators = {
            "rsi": 45,  # Not overbought
            "macd_bullish": True,
            "above_sma_20": True,
            "above_ema_20": True,
            "volume_trend": "high",
        }

        signal = analyzer.get_signal_from_indicators(bullish_indicators)
        assert signal["score"] >= 50
        assert signal["signal"] in ["buy", "hold"]

    def test_get_signal_bearish(self):
        """Test bearish signal generation."""
        analyzer = TechnicalAnalyzer()

        bearish_indicators = {
            "rsi": 75,  # Overbought
            "macd_bullish": False,
            "above_sma_20": False,
            "above_ema_20": False,
            "volume_trend": "low",
        }

        signal = analyzer.get_signal_from_indicators(bearish_indicators)
        assert signal["score"] <= 50
        assert signal["signal"] in ["sell", "hold"]
