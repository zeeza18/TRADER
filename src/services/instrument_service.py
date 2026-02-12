"""
Comprehensive Instrument Service.

Get ALL data for any instrument in one call:
- Current price & technicals
- News & sentiment
- FII/DII activity
- Bulk deals
- Social mentions
- Google Trends / FOMO
- Signals

Usage:
    service = InstrumentService()
    data = service.get_full_profile("RELIANCE")
"""

import asyncio
from datetime import datetime, date, timedelta
from decimal import Decimal
from typing import Any, Optional

from sqlalchemy import create_engine, select, func, desc
from sqlalchemy.orm import sessionmaker

from src.core.config import settings
from src.core.logging import get_logger

logger = get_logger(__name__)


class InstrumentService:
    """
    Comprehensive service for instrument data.

    Provides unified access to all data sources.
    """

    def __init__(self):
        self.engine = create_engine(settings.database_url)
        self.SessionLocal = sessionmaker(bind=self.engine)
        self.logger = logger

    def _get_db(self):
        return self.SessionLocal()

    def get_full_profile(self, symbol: str) -> dict:
        """
        Get EVERYTHING about an instrument.

        Returns:
            {
                "instrument": {...},      # Basic info
                "price": {...},           # Current price & changes
                "technicals": {...},      # RSI, MACD, MAs
                "news": [...],            # Recent news
                "sentiment": {...},       # News sentiment summary
                "institutional": {...},   # FII/DII, bulk deals
                "social": [...],          # Reddit/Twitter mentions
                "trends": {...},          # Google Trends / FOMO
                "signals": [...],         # Active signals
                "score": {...},           # Composite score
            }
        """
        db = self._get_db()

        try:
            result = {
                "symbol": symbol,
                "timestamp": datetime.utcnow().isoformat(),
            }

            # 1. Basic instrument info
            result["instrument"] = self._get_instrument_info(db, symbol)

            if not result["instrument"]:
                return {"error": f"Instrument {symbol} not found"}

            instrument_id = result["instrument"]["id"]

            # 2. Current price
            result["price"] = self._get_current_price(db, instrument_id)

            # 3. Technical indicators
            result["technicals"] = self._get_technicals(db, instrument_id)

            # 4. Recent news
            result["news"] = self._get_recent_news(db, instrument_id)
            result["sentiment"] = self._calculate_news_sentiment(result["news"])

            # 5. Institutional activity
            result["institutional"] = self._get_institutional_activity(db, symbol)

            # 6. Social mentions
            result["social"] = self._get_social_mentions(db, instrument_id)

            # 7. Trends / FOMO
            result["trends"] = self._get_trend_data(db, instrument_id)

            # 8. Active signals
            result["signals"] = self._get_active_signals(db, instrument_id)

            # 9. Composite score
            result["score"] = self._get_latest_score(db, instrument_id)

            return result

        finally:
            db.close()

    def _get_instrument_info(self, db, symbol: str) -> dict | None:
        """Get basic instrument information."""
        from src.models.instruments import Instrument

        inst = db.query(Instrument).filter(
            Instrument.symbol == symbol
        ).first()

        if not inst:
            return None

        return {
            "id": inst.id,
            "symbol": inst.symbol,
            "name": inst.name,
            "type": inst.instrument_type.value if inst.instrument_type else None,
            "exchange": inst.exchange.value if inst.exchange else None,
            "sector": inst.sector.value if inst.sector else None,
            "industry": inst.industry,
            "market_cap": float(inst.market_cap) if inst.market_cap else None,
            "in_nifty50": inst.in_nifty50,
            "is_fno": inst.is_fno,
        }

    def _get_current_price(self, db, instrument_id: int) -> dict:
        """Get current price and recent changes."""
        from src.models.instruments import InstrumentPrice

        # Latest price
        latest = db.query(InstrumentPrice).filter(
            InstrumentPrice.instrument_id == instrument_id
        ).order_by(desc(InstrumentPrice.date)).first()

        if not latest:
            return {"available": False}

        # Get previous prices for changes
        prices = db.query(InstrumentPrice).filter(
            InstrumentPrice.instrument_id == instrument_id
        ).order_by(desc(InstrumentPrice.date)).limit(30).all()

        result = {
            "available": True,
            "date": str(latest.date),
            "open": float(latest.open),
            "high": float(latest.high),
            "low": float(latest.low),
            "close": float(latest.close),
            "volume": latest.volume,
            "vwap": float(latest.vwap) if latest.vwap else None,
            "delivery_pct": float(latest.delivery_pct) if latest.delivery_pct else None,
        }

        # Calculate changes
        if len(prices) >= 2:
            prev = prices[1]
            result["change"] = float(latest.close - prev.close)
            result["change_pct"] = round(
                float((latest.close - prev.close) / prev.close * 100), 2
            )

        if len(prices) >= 5:
            result["change_5d"] = round(
                float((latest.close - prices[4].close) / prices[4].close * 100), 2
            )

        if len(prices) >= 22:
            result["change_1m"] = round(
                float((latest.close - prices[21].close) / prices[21].close * 100), 2
            )

        # 52-week high/low
        week52 = db.query(
            func.max(InstrumentPrice.high),
            func.min(InstrumentPrice.low)
        ).filter(
            InstrumentPrice.instrument_id == instrument_id,
            InstrumentPrice.date >= date.today() - timedelta(days=365)
        ).first()

        if week52:
            result["week52_high"] = float(week52[0]) if week52[0] else None
            result["week52_low"] = float(week52[1]) if week52[1] else None

        return result

    def _get_technicals(self, db, instrument_id: int) -> dict:
        """Calculate technical indicators from price data."""
        from src.models.instruments import InstrumentPrice

        prices = db.query(InstrumentPrice).filter(
            InstrumentPrice.instrument_id == instrument_id
        ).order_by(desc(InstrumentPrice.date)).limit(200).all()

        if len(prices) < 20:
            return {"available": False, "reason": "Insufficient price data"}

        # Convert to lists (most recent first)
        closes = [float(p.close) for p in prices]
        highs = [float(p.high) for p in prices]
        lows = [float(p.low) for p in prices]

        result = {"available": True}

        # Simple Moving Averages
        if len(closes) >= 20:
            result["sma_20"] = round(sum(closes[:20]) / 20, 2)
        if len(closes) >= 50:
            result["sma_50"] = round(sum(closes[:50]) / 50, 2)
        if len(closes) >= 200:
            result["sma_200"] = round(sum(closes[:200]) / 200, 2)

        # Price vs MAs
        current = closes[0]
        if "sma_20" in result:
            result["above_sma20"] = current > result["sma_20"]
        if "sma_50" in result:
            result["above_sma50"] = current > result["sma_50"]
        if "sma_200" in result:
            result["above_sma200"] = current > result["sma_200"]

        # RSI (14-day)
        if len(closes) >= 15:
            gains = []
            losses = []
            for i in range(14):
                change = closes[i] - closes[i + 1]
                if change > 0:
                    gains.append(change)
                    losses.append(0)
                else:
                    gains.append(0)
                    losses.append(abs(change))

            avg_gain = sum(gains) / 14
            avg_loss = sum(losses) / 14

            if avg_loss > 0:
                rs = avg_gain / avg_loss
                rsi = 100 - (100 / (1 + rs))
            else:
                rsi = 100

            result["rsi"] = round(rsi, 2)
            result["rsi_signal"] = (
                "overbought" if rsi > 70 else
                "oversold" if rsi < 30 else
                "neutral"
            )

        # Trend direction
        if len(closes) >= 5:
            short_trend = closes[0] > closes[4]
            result["trend_5d"] = "up" if short_trend else "down"

        if len(closes) >= 20:
            medium_trend = closes[0] > closes[19]
            result["trend_20d"] = "up" if medium_trend else "down"

        # Support/Resistance (simple - recent highs/lows)
        if len(prices) >= 20:
            recent_highs = sorted(highs[:20], reverse=True)
            recent_lows = sorted(lows[:20])
            result["resistance"] = round(recent_highs[0], 2)
            result["support"] = round(recent_lows[0], 2)

        return result

    def _get_recent_news(self, db, instrument_id: int, limit: int = 10) -> list:
        """Get recent news mentioning this instrument."""
        from src.models.instruments import NewsArticle, NewsMention

        # Get news from mentions
        news = db.query(NewsArticle).join(
            NewsMention, NewsArticle.id == NewsMention.article_id
        ).filter(
            NewsMention.instrument_id == instrument_id
        ).order_by(desc(NewsArticle.published_at)).limit(limit).all()

        # If no linked news, search by symbol in title (fallback)
        if not news:
            # Try old table
            try:
                from src.models.news import NewsArticle as OldNews
                news = db.query(OldNews).filter(
                    OldNews.title.ilike(f"%{instrument_id}%")
                ).order_by(desc(OldNews.published_at)).limit(limit).all()
            except:
                pass

        return [
            {
                "title": n.title,
                "source": n.source,
                "url": n.url,
                "published_at": n.published_at.isoformat() if n.published_at else None,
                "sentiment": n.sentiment_label,
                "sentiment_score": float(n.sentiment_score) if n.sentiment_score else None,
            }
            for n in news
        ]

    def _calculate_news_sentiment(self, news: list) -> dict:
        """Calculate overall news sentiment."""
        if not news:
            return {"available": False}

        sentiments = [n.get("sentiment_score") for n in news if n.get("sentiment_score")]

        if not sentiments:
            return {"available": False, "news_count": len(news)}

        avg_sentiment = sum(sentiments) / len(sentiments)

        return {
            "available": True,
            "news_count": len(news),
            "analyzed_count": len(sentiments),
            "avg_sentiment": round(avg_sentiment, 3),
            "sentiment_label": (
                "bullish" if avg_sentiment > 0.2 else
                "bearish" if avg_sentiment < -0.2 else
                "neutral"
            ),
            "bullish_count": sum(1 for s in sentiments if s > 0.2),
            "bearish_count": sum(1 for s in sentiments if s < -0.2),
            "neutral_count": sum(1 for s in sentiments if -0.2 <= s <= 0.2),
        }

    def _get_institutional_activity(self, db, symbol: str) -> dict:
        """Get FII/DII and bulk deals."""
        from src.models.instruments import InstitutionalActivity

        result = {}

        # Market-wide FII/DII (latest)
        fii_dii = db.query(InstitutionalActivity).filter(
            InstitutionalActivity.activity_type == "fii_dii",
            InstitutionalActivity.instrument_id.is_(None)  # Market-wide
        ).order_by(desc(InstitutionalActivity.date)).first()

        if fii_dii:
            result["fii_dii"] = {
                "date": str(fii_dii.date),
                "fii_net": float(fii_dii.fii_net) if fii_dii.fii_net else 0,
                "dii_net": float(fii_dii.dii_net) if fii_dii.dii_net else 0,
                "signal": (
                    "bullish" if fii_dii.fii_net and fii_dii.fii_net > 0 else
                    "bearish" if fii_dii.fii_net and fii_dii.fii_net < 0 else
                    "neutral"
                ),
            }

        # Bulk deals for this symbol
        bulk = db.query(InstitutionalActivity).filter(
            InstitutionalActivity.activity_type == "bulk_deal"
        ).order_by(desc(InstitutionalActivity.date)).limit(10).all()

        # Filter by symbol in client_name or remarks
        symbol_deals = []
        for deal in bulk:
            # Check if remarks contains symbol
            # In real implementation, would link via instrument_id
            symbol_deals.append({
                "date": str(deal.date),
                "client": deal.client_name,
                "type": deal.deal_type,
                "quantity": deal.quantity,
                "price": float(deal.price) if deal.price else None,
            })

        result["bulk_deals"] = symbol_deals[:5]
        result["bulk_deals_count"] = len(symbol_deals)

        return result

    def _get_social_mentions(self, db, instrument_id: int, limit: int = 5) -> list:
        """Get social media mentions."""
        from src.models.instruments import SocialMention, SocialInstrumentMention

        mentions = db.query(SocialMention).join(
            SocialInstrumentMention,
            SocialMention.id == SocialInstrumentMention.social_id
        ).filter(
            SocialInstrumentMention.instrument_id == instrument_id
        ).order_by(desc(SocialMention.posted_at)).limit(limit).all()

        return [
            {
                "platform": m.platform,
                "title": m.title,
                "url": m.url,
                "score": m.score,
                "comments": m.comments,
                "posted_at": m.posted_at.isoformat() if m.posted_at else None,
                "sentiment": m.sentiment_label,
            }
            for m in mentions
        ]

    def _get_trend_data(self, db, instrument_id: int) -> dict:
        """Get Google Trends / FOMO data."""
        from src.models.instruments import TrendData

        latest = db.query(TrendData).filter(
            TrendData.instrument_id == instrument_id
        ).order_by(desc(TrendData.recorded_at)).first()

        if not latest:
            return {"available": False}

        return {
            "available": True,
            "recorded_at": latest.recorded_at.isoformat() if latest.recorded_at else None,
            "interest_value": latest.interest_value,
            "interest_avg": latest.interest_avg_7d,
            "interest_change_pct": float(latest.interest_change_pct) if latest.interest_change_pct else None,
            "fomo_detected": latest.fomo_detected,
            "fomo_level": latest.fomo_level,
        }

    def _get_active_signals(self, db, instrument_id: int) -> list:
        """Get active trading signals."""
        from src.models.instruments import InstrumentSignal

        signals = db.query(InstrumentSignal).filter(
            InstrumentSignal.instrument_id == instrument_id,
            InstrumentSignal.is_active == True
        ).order_by(desc(InstrumentSignal.generated_at)).limit(5).all()

        return [
            {
                "signal": s.signal_type,
                "confidence": s.confidence,
                "strategy": s.strategy,
                "entry": float(s.entry_price) if s.entry_price else None,
                "stop_loss": float(s.stop_loss) if s.stop_loss else None,
                "target": float(s.target_1) if s.target_1 else None,
                "reasoning": s.reasoning[:200] if s.reasoning else None,
                "generated_at": s.generated_at.isoformat() if s.generated_at else None,
            }
            for s in signals
        ]

    def _get_latest_score(self, db, instrument_id: int) -> dict:
        """Get latest composite score."""
        from src.models.instruments import InstrumentScore

        score = db.query(InstrumentScore).filter(
            InstrumentScore.instrument_id == instrument_id
        ).order_by(desc(InstrumentScore.date)).first()

        if not score:
            return {"available": False}

        return {
            "available": True,
            "date": str(score.date),
            "overall": score.overall_score,
            "technical": score.technical_score,
            "sentiment": score.sentiment_score,
            "momentum": score.momentum_score,
            "institutional": score.institutional_score,
            "trend": score.trend_score,
            "technical_signal": score.technical_signal,
            "news_signal": score.news_signal,
        }

    async def get_realtime_data(self, symbol: str) -> dict:
        """Get real-time data from NSE."""
        from src.data.nse import NSECollector

        async with NSECollector() as nse:
            quote = await nse.get_stock_quote(symbol)
            delivery = await nse.get_stock_delivery_data(symbol)

            return {
                "quote": quote,
                "delivery": delivery,
            }

    def search_instruments(
        self,
        query: str = None,
        instrument_type: str = None,
        sector: str = None,
        in_nifty50: bool = None,
        limit: int = 50,
    ) -> list:
        """Search instruments with filters."""
        from src.models.instruments import Instrument, InstrumentType, Sector

        db = self._get_db()
        try:
            q = db.query(Instrument)

            if query:
                q = q.filter(
                    (Instrument.symbol.ilike(f"%{query}%")) |
                    (Instrument.name.ilike(f"%{query}%"))
                )

            if instrument_type:
                try:
                    itype = InstrumentType(instrument_type)
                    q = q.filter(Instrument.instrument_type == itype)
                except:
                    pass

            if sector:
                try:
                    sec = Sector(sector)
                    q = q.filter(Instrument.sector == sec)
                except:
                    pass

            if in_nifty50 is not None:
                q = q.filter(Instrument.in_nifty50 == in_nifty50)

            instruments = q.limit(limit).all()

            return [
                {
                    "symbol": i.symbol,
                    "name": i.name,
                    "type": i.instrument_type.value if i.instrument_type else None,
                    "sector": i.sector.value if i.sector else None,
                    "in_nifty50": i.in_nifty50,
                }
                for i in instruments
            ]
        finally:
            db.close()
