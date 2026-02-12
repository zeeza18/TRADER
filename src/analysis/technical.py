"""Technical analysis using TA-Lib indicators."""

from typing import Any

import numpy as np
import pandas as pd

try:
    import talib
    TALIB_AVAILABLE = True
except ImportError:
    TALIB_AVAILABLE = False

from src.core.logging import get_logger

logger = get_logger(__name__)


class TechnicalAnalyzer:
    """Calculate technical indicators for stocks."""

    def __init__(self):
        self.logger = logger
        if not TALIB_AVAILABLE:
            self.logger.warning("TA-Lib not available. Using fallback calculations.")

    def calculate_all_indicators(self, df: pd.DataFrame) -> dict[str, Any]:
        """
        Calculate all technical indicators for a DataFrame.

        Args:
            df: DataFrame with columns: open, high, low, close, volume

        Returns:
            Dictionary with all calculated indicators
        """
        if df.empty or len(df) < 20:
            return {"error": "Insufficient data for technical analysis"}

        # Ensure we have the required columns
        required = ["open", "high", "low", "close", "volume"]
        if not all(col in df.columns for col in required):
            return {"error": f"Missing required columns. Need: {required}"}

        indicators = {}

        # Get numpy arrays
        open_price = df["open"].values.astype(float)
        high = df["high"].values.astype(float)
        low = df["low"].values.astype(float)
        close = df["close"].values.astype(float)
        volume = df["volume"].values.astype(float)

        try:
            # Moving Averages
            indicators.update(self._calculate_moving_averages(close))

            # RSI
            indicators["rsi"] = self._calculate_rsi(close)

            # MACD
            indicators.update(self._calculate_macd(close))

            # Bollinger Bands
            indicators.update(self._calculate_bollinger_bands(close))

            # ATR
            indicators["atr"] = self._calculate_atr(high, low, close)

            # Volume indicators
            indicators.update(self._calculate_volume_indicators(close, volume))

            # Price levels
            indicators.update(self._calculate_price_levels(df))

            # Momentum indicators
            indicators.update(self._calculate_momentum(close))

            # Support/Resistance
            indicators.update(self._find_support_resistance(df))

            # Current values (most recent)
            indicators["current_price"] = float(close[-1])
            indicators["current_volume"] = float(volume[-1])

        except Exception as e:
            self.logger.error(f"Error calculating indicators: {e}")
            indicators["error"] = str(e)

        return indicators

    def _calculate_moving_averages(self, close: np.ndarray) -> dict[str, float]:
        """Calculate various moving averages."""
        result = {}

        if TALIB_AVAILABLE:
            result["sma_20"] = float(talib.SMA(close, timeperiod=20)[-1])
            result["sma_50"] = float(talib.SMA(close, timeperiod=50)[-1]) if len(close) >= 50 else None
            result["sma_200"] = float(talib.SMA(close, timeperiod=200)[-1]) if len(close) >= 200 else None
            result["ema_20"] = float(talib.EMA(close, timeperiod=20)[-1])
            result["ema_50"] = float(talib.EMA(close, timeperiod=50)[-1]) if len(close) >= 50 else None
        else:
            # Fallback calculations
            result["sma_20"] = float(pd.Series(close).rolling(20).mean().iloc[-1])
            result["sma_50"] = float(pd.Series(close).rolling(50).mean().iloc[-1]) if len(close) >= 50 else None
            result["ema_20"] = float(pd.Series(close).ewm(span=20).mean().iloc[-1])

        # Price vs MAs
        current = close[-1]
        result["above_sma_20"] = current > result["sma_20"] if result["sma_20"] else None
        result["above_ema_20"] = current > result["ema_20"] if result["ema_20"] else None

        return result

    def _calculate_rsi(self, close: np.ndarray, period: int = 14) -> float:
        """Calculate RSI."""
        if TALIB_AVAILABLE:
            rsi = talib.RSI(close, timeperiod=period)
            return float(rsi[-1])
        else:
            # Fallback
            delta = pd.Series(close).diff()
            gain = delta.where(delta > 0, 0).rolling(period).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(period).mean()
            rs = gain / loss
            rsi = 100 - (100 / (1 + rs))
            return float(rsi.iloc[-1])

    def _calculate_macd(self, close: np.ndarray) -> dict[str, float]:
        """Calculate MACD indicator."""
        if TALIB_AVAILABLE:
            macd, signal, hist = talib.MACD(close, fastperiod=12, slowperiod=26, signalperiod=9)
            return {
                "macd": float(macd[-1]),
                "macd_signal": float(signal[-1]),
                "macd_hist": float(hist[-1]),
                "macd_bullish": float(macd[-1]) > float(signal[-1]),
            }
        else:
            # Fallback
            exp1 = pd.Series(close).ewm(span=12).mean()
            exp2 = pd.Series(close).ewm(span=26).mean()
            macd = exp1 - exp2
            signal = macd.ewm(span=9).mean()
            return {
                "macd": float(macd.iloc[-1]),
                "macd_signal": float(signal.iloc[-1]),
                "macd_hist": float((macd - signal).iloc[-1]),
                "macd_bullish": float(macd.iloc[-1]) > float(signal.iloc[-1]),
            }

    def _calculate_bollinger_bands(self, close: np.ndarray, period: int = 20) -> dict[str, float]:
        """Calculate Bollinger Bands."""
        if TALIB_AVAILABLE:
            upper, middle, lower = talib.BBANDS(close, timeperiod=period)
            return {
                "bb_upper": float(upper[-1]),
                "bb_middle": float(middle[-1]),
                "bb_lower": float(lower[-1]),
                "bb_width": float((upper[-1] - lower[-1]) / middle[-1]),
                "bb_position": float((close[-1] - lower[-1]) / (upper[-1] - lower[-1])),  # 0-1
            }
        else:
            # Fallback
            series = pd.Series(close)
            middle = series.rolling(period).mean()
            std = series.rolling(period).std()
            upper = middle + (std * 2)
            lower = middle - (std * 2)
            return {
                "bb_upper": float(upper.iloc[-1]),
                "bb_middle": float(middle.iloc[-1]),
                "bb_lower": float(lower.iloc[-1]),
            }

    def _calculate_atr(self, high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> float:
        """Calculate Average True Range."""
        if TALIB_AVAILABLE:
            atr = talib.ATR(high, low, close, timeperiod=period)
            return float(atr[-1])
        else:
            # Fallback
            tr1 = pd.Series(high) - pd.Series(low)
            tr2 = abs(pd.Series(high) - pd.Series(close).shift())
            tr3 = abs(pd.Series(low) - pd.Series(close).shift())
            tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
            atr = tr.rolling(period).mean()
            return float(atr.iloc[-1])

    def _calculate_volume_indicators(self, close: np.ndarray, volume: np.ndarray) -> dict[str, Any]:
        """Calculate volume-based indicators."""
        vol_series = pd.Series(volume)
        avg_volume = vol_series.rolling(20).mean().iloc[-1]

        result = {
            "avg_volume_20": float(avg_volume),
            "volume_ratio": float(volume[-1] / avg_volume) if avg_volume > 0 else 1.0,
            "volume_trend": "high" if volume[-1] > avg_volume * 1.5 else "normal" if volume[-1] > avg_volume * 0.5 else "low",
        }

        # On-Balance Volume (OBV)
        if TALIB_AVAILABLE:
            obv = talib.OBV(close, volume)
            result["obv"] = float(obv[-1])
            result["obv_trend"] = "up" if obv[-1] > obv[-5] else "down"

        return result

    def _calculate_price_levels(self, df: pd.DataFrame) -> dict[str, float]:
        """Calculate key price levels."""
        high = df["high"]
        low = df["low"]
        close = df["close"]

        return {
            "high_52w": float(high.tail(252).max()) if len(high) >= 252 else float(high.max()),
            "low_52w": float(low.tail(252).min()) if len(low) >= 252 else float(low.min()),
            "high_1m": float(high.tail(22).max()),
            "low_1m": float(low.tail(22).min()),
            "change_1d": float((close.iloc[-1] / close.iloc[-2] - 1) * 100) if len(close) >= 2 else 0,
            "change_1w": float((close.iloc[-1] / close.iloc[-5] - 1) * 100) if len(close) >= 5 else 0,
            "change_1m": float((close.iloc[-1] / close.iloc[-22] - 1) * 100) if len(close) >= 22 else 0,
        }

    def _calculate_momentum(self, close: np.ndarray) -> dict[str, Any]:
        """Calculate momentum indicators."""
        result = {}

        if TALIB_AVAILABLE:
            # Stochastic
            slowk, slowd = talib.STOCH(
                np.array(close), np.array(close), close,
                fastk_period=14, slowk_period=3, slowd_period=3
            )
            result["stoch_k"] = float(slowk[-1])
            result["stoch_d"] = float(slowd[-1])

            # ADX (trend strength)
            # ADX requires high, low, close - using close as proxy for demo
            result["momentum_10"] = float(talib.MOM(close, timeperiod=10)[-1])

        return result

    def _find_support_resistance(self, df: pd.DataFrame, lookback: int = 50) -> dict[str, list]:
        """Find support and resistance levels."""
        recent = df.tail(lookback)
        high = recent["high"].values
        low = recent["low"].values
        close = recent["close"].values

        # Simple pivot points
        pivot = (high[-1] + low[-1] + close[-1]) / 3
        r1 = 2 * pivot - low[-1]
        r2 = pivot + (high[-1] - low[-1])
        s1 = 2 * pivot - high[-1]
        s2 = pivot - (high[-1] - low[-1])

        return {
            "pivot": float(pivot),
            "resistance_levels": [float(r1), float(r2)],
            "support_levels": [float(s1), float(s2)],
        }

    def get_signal_from_indicators(self, indicators: dict[str, Any]) -> dict[str, Any]:
        """
        Generate a trading signal from indicators.

        Returns a dict with signal (buy/sell/hold), score (0-100), and reasoning.
        """
        if "error" in indicators:
            return {"signal": "hold", "score": 50, "reasoning": indicators["error"]}

        bullish_signals = 0
        bearish_signals = 0
        reasons = []

        # RSI
        rsi = indicators.get("rsi")
        if rsi:
            if rsi < 30:
                bullish_signals += 2
                reasons.append(f"RSI oversold ({rsi:.1f})")
            elif rsi > 70:
                bearish_signals += 2
                reasons.append(f"RSI overbought ({rsi:.1f})")
            elif 40 <= rsi <= 60:
                bullish_signals += 1  # Neutral with slight bullish bias

        # MACD
        if indicators.get("macd_bullish"):
            bullish_signals += 1
            reasons.append("MACD bullish crossover")
        else:
            bearish_signals += 1
            reasons.append("MACD bearish")

        # Price vs Moving Averages
        if indicators.get("above_sma_20"):
            bullish_signals += 1
        else:
            bearish_signals += 1

        if indicators.get("above_ema_20"):
            bullish_signals += 1
        else:
            bearish_signals += 1

        # Volume
        if indicators.get("volume_trend") == "high":
            # High volume amplifies the signal
            if bullish_signals > bearish_signals:
                bullish_signals += 1
                reasons.append("High volume confirming")
            else:
                bearish_signals += 1

        # Calculate score
        total_signals = bullish_signals + bearish_signals
        if total_signals > 0:
            score = int((bullish_signals / total_signals) * 100)
        else:
            score = 50

        # Determine signal
        if score >= 70:
            signal = "buy"
        elif score <= 30:
            signal = "sell"
        else:
            signal = "hold"

        return {
            "signal": signal,
            "score": score,
            "bullish_count": bullish_signals,
            "bearish_count": bearish_signals,
            "reasoning": "; ".join(reasons[:5]),
        }
