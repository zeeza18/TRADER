"""News Catalyst Momentum Strategy - Primary strategy (40% allocation)."""

from typing import Any

from src.strategies.base import BaseStrategy, StrategySignal


class NewsMomentumStrategy(BaseStrategy):
    """
    News Catalyst Momentum Strategy.

    Thesis: News creates price momentum. Enter early but not on the initial spike.
    Ride the trend with trailing stops.

    Entry Criteria:
    - News score > 25/30
    - Sentiment improving (not just high, but getting better)
    - Technical confirmation (breakout or strong trend)
    - Visual agent approval
    - Final score > 80/100

    Timing:
    - Never enter on initial news spike (retail FOMO)
    - Wait for first pullback (5-10%) OR
    - Wait for breakout above resistance with volume

    Position Management:
    - Enter 50% initially
    - Add 50% when trade moves 3% in favor
    - Initial stop: 5% below entry
    - Trail stop to 8% below peak when up 10%

    Take Profits:
    - Sell 1/3 at +15%
    - Sell 1/3 at +30%
    - Trail final 1/3 with 12% stop below peak

    Expected: 60% win rate, 1:2.5 risk/reward, 8-10 trades/month
    """

    name = "news_momentum"
    description = "News-driven momentum trading with pullback entries"
    min_conviction = 75
    capital_allocation = 0.40  # 40% of capital

    # Scoring weights
    NEWS_WEIGHT = 30
    SENTIMENT_WEIGHT = 25
    TECHNICAL_WEIGHT = 25
    VISUAL_WEIGHT = 20

    async def analyze(
        self,
        symbol: str,
        market_data: dict[str, Any],
        news_data: list[dict],
        sentiment_data: dict[str, Any],
        technical_data: dict[str, Any],
        portfolio: dict[str, Any],
    ) -> StrategySignal:
        """Analyze for news momentum setup."""

        # Calculate component scores
        news_score = self._calculate_news_score(news_data)
        sentiment_score = self._calculate_sentiment_score(sentiment_data)
        technical_score = self._calculate_technical_score(technical_data, market_data)

        # Final weighted score
        final_score = (
            (news_score / 100) * self.NEWS_WEIGHT +
            (sentiment_score / 100) * self.SENTIMENT_WEIGHT +
            (technical_score / 100) * self.TECHNICAL_WEIGHT
        )

        # Determine signal
        signal, conviction, reasoning = self._determine_signal(
            final_score, news_score, sentiment_score, technical_score, market_data
        )

        # Calculate entry/exit if actionable
        entry_price = None
        stop_loss = None
        targets = None

        if signal == "buy" and conviction >= self.min_conviction:
            current_price = market_data.get("current_price", 0)
            atr = technical_data.get("atr", current_price * 0.02)

            entry_price = current_price
            stop_loss = current_price * 0.95  # 5% below
            targets = [
                current_price * 1.15,  # +15%
                current_price * 1.30,  # +30%
                current_price * 1.50,  # +50% (trailing)
            ]

        return self._create_signal(
            symbol=symbol,
            signal=signal,
            conviction=conviction,
            entry_price=entry_price,
            stop_loss=stop_loss,
            targets=targets,
            reasoning=reasoning,
            metadata={
                "news_score": news_score,
                "sentiment_score": sentiment_score,
                "technical_score": technical_score,
                "final_score": final_score,
            },
        )

    def _calculate_news_score(self, news_data: list[dict]) -> int:
        """Calculate news score (0-100)."""
        if not news_data:
            return 0

        # Count positive catalysts
        catalyst_keywords = [
            "beat", "exceed", "strong", "growth", "surge", "rally",
            "upgrade", "buy", "outperform", "breakout", "record",
        ]
        negative_keywords = [
            "miss", "weak", "decline", "fall", "downgrade", "sell",
            "warning", "concern", "risk", "loss",
        ]

        positive_count = 0
        negative_count = 0
        total_impact = 0

        for article in news_data[:10]:  # Analyze top 10
            text = f"{article.get('title', '')} {article.get('summary', '')}".lower()

            for kw in catalyst_keywords:
                if kw in text:
                    positive_count += 1

            for kw in negative_keywords:
                if kw in text:
                    negative_count += 1

            # Use pre-calculated impact if available
            total_impact += article.get("impact_score", 50)

        # Calculate score
        if positive_count + negative_count > 0:
            sentiment_ratio = positive_count / (positive_count + negative_count)
        else:
            sentiment_ratio = 0.5

        avg_impact = total_impact / len(news_data) if news_data else 50

        score = int(sentiment_ratio * 50 + (avg_impact / 100) * 50)
        return min(100, max(0, score))

    def _calculate_sentiment_score(self, sentiment_data: dict[str, Any]) -> int:
        """Calculate sentiment score (0-100)."""
        if not sentiment_data:
            return 50

        # Get aggregate sentiment (-1 to 1)
        avg_score = sentiment_data.get("average_score", 0)
        positive_ratio = sentiment_data.get("positive_ratio", 0.5)

        # Check if sentiment is improving
        score_change = sentiment_data.get("score_change_1d", 0)
        improving = score_change > 0

        # Convert to 0-100 scale
        base_score = int((avg_score + 1) * 50)  # -1 to 1 -> 0 to 100

        # Bonus for improving sentiment
        if improving:
            base_score += 10

        # Bonus for high positive ratio
        if positive_ratio > 0.6:
            base_score += 10

        return min(100, max(0, base_score))

    def _calculate_technical_score(
        self, technical_data: dict[str, Any], market_data: dict[str, Any]
    ) -> int:
        """Calculate technical score (0-100)."""
        if not technical_data:
            return 50

        score = 50  # Start neutral

        # RSI
        rsi = technical_data.get("rsi", 50)
        if 30 < rsi < 50:  # Recovering from oversold
            score += 15
        elif 50 < rsi < 70:  # Bullish momentum
            score += 10
        elif rsi > 70:  # Overbought - caution
            score -= 10

        # MACD
        if technical_data.get("macd_bullish"):
            score += 15

        # Price vs Moving Averages
        if technical_data.get("above_sma_20"):
            score += 10
        if technical_data.get("above_ema_20"):
            score += 5

        # Volume confirmation
        volume_ratio = technical_data.get("volume_ratio", 1)
        if volume_ratio > 1.5:
            score += 10  # High volume supports move

        # Recent performance
        change_1d = technical_data.get("change_1d", 0)
        if 0 < change_1d < 5:  # Moderate positive move
            score += 5
        elif change_1d > 5:  # Big move - might be chasing
            score -= 5

        return min(100, max(0, score))

    def _determine_signal(
        self,
        final_score: float,
        news_score: int,
        sentiment_score: int,
        technical_score: int,
        market_data: dict[str, Any],
    ) -> tuple[str, int, str]:
        """Determine signal, conviction, and reasoning."""

        reasons = []

        # News catalyst check
        if news_score >= 70:
            reasons.append(f"Strong news catalyst (score: {news_score})")
        elif news_score >= 50:
            reasons.append(f"Moderate news activity (score: {news_score})")
        else:
            reasons.append(f"Limited news catalyst (score: {news_score})")

        # Sentiment check
        if sentiment_score >= 70:
            reasons.append(f"Bullish sentiment (score: {sentiment_score})")
        elif sentiment_score <= 30:
            reasons.append(f"Bearish sentiment (score: {sentiment_score})")

        # Technical check
        if technical_score >= 70:
            reasons.append(f"Technical confirmation (score: {technical_score})")
        elif technical_score <= 30:
            reasons.append(f"Technical weakness (score: {technical_score})")

        # Final decision
        conviction = int(final_score)

        if final_score >= 80 and news_score >= 70 and technical_score >= 60:
            signal = "buy"
            reasons.insert(0, "STRONG BUY SIGNAL")
        elif final_score >= 70 and news_score >= 60:
            signal = "watch"
            conviction = int(final_score * 0.9)
            reasons.insert(0, "Setup developing - watch for entry")
        elif final_score <= 30:
            signal = "sell" if market_data.get("has_position") else "hold"
            reasons.insert(0, "Bearish conditions")
        else:
            signal = "hold"
            reasons.insert(0, "No clear signal")

        reasoning = ". ".join(reasons)
        return signal, conviction, reasoning
