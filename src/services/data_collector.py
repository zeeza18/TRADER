"""
Comprehensive Data Collection Service.

Orchestrates all data collection:
- Price data (Yahoo Finance)
- News (RSS feeds)
- NSE data (FII/DII, bulk deals)
- Social media (Reddit)
- Google Trends

Run schedules:
- Pre-market (8:00 AM): News, overnight data
- Market hours (every 30 sec): Prices
- Post-market (4:00 PM): EOD data, FII/DII
- Nightly (11:00 PM): Cleanup, optimization
"""

import asyncio
from datetime import datetime, date, timedelta
from decimal import Decimal
import json

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.dialects.postgresql import insert

from src.core.config import settings
from src.core.logging import get_logger
from src.models import (
    Instrument, InstrumentPrice, NewsItem, InstitutionalActivity,
    SocialPost, TrendRecord
)

logger = get_logger(__name__)


class DataCollector:
    """Main data collection orchestrator."""

    def __init__(self):
        self.engine = create_engine(settings.database_url)
        self.SessionLocal = sessionmaker(bind=self.engine)
        self.logger = logger

    def _get_db(self):
        return self.SessionLocal()

    # ==================== NEWS ====================

    async def collect_news(self) -> dict:
        """Collect news from all RSS sources and store in DB."""
        from src.data.news import NewsCollector

        db = self._get_db()
        try:
            async with NewsCollector() as collector:
                articles = await collector.fetch_all_feeds()

            saved = 0
            skipped = 0

            for article in articles:
                # Check if exists
                existing = db.execute(
                    select(NewsItem).where(NewsItem.url == article.url)
                ).scalar_one_or_none()

                if existing:
                    skipped += 1
                    continue

                news = NewsItem(
                    source=article.source,
                    url=article.url,
                    title=article.title,
                    summary=article.summary,
                    published_at=article.published_at,
                    is_processed=False,
                )
                db.add(news)
                saved += 1

            db.commit()
            self.logger.info(f"News collected: {saved} new, {skipped} skipped")
            return {"success": True, "saved": saved, "skipped": skipped}

        except Exception as e:
            db.rollback()
            self.logger.error(f"Error collecting news: {e}")
            return {"success": False, "error": str(e)}
        finally:
            db.close()

    async def collect_stock_news(self, symbol: str) -> dict:
        """Collect news for a specific stock."""
        from src.data.news import NewsCollector

        db = self._get_db()
        try:
            # Get stock info
            stock = db.execute(
                select(Instrument).where(Stock.symbol == symbol)
            ).scalar_one_or_none()

            company_name = stock.name if stock else ""

            async with NewsCollector() as collector:
                articles = await collector.search_stock_news(symbol, company_name)

            saved = 0
            for article in articles:
                existing = db.execute(
                    select(NewsItem).where(NewsItem.url == article.url)
                ).scalar_one_or_none()

                if existing:
                    # Update symbols mentioned
                    if existing.symbols_mentioned:
                        symbols = json.loads(existing.symbols_mentioned)
                        if symbol not in symbols:
                            symbols.append(symbol)
                            existing.symbols_mentioned = json.dumps(symbols)
                    else:
                        existing.symbols_mentioned = json.dumps([symbol])
                    continue

                news = NewsItem(
                    source=article.source,
                    url=article.url,
                    title=article.title,
                    summary=article.summary,
                    published_at=article.published_at,
                    symbols_mentioned=json.dumps([symbol]),
                    is_processed=False,
                )
                db.add(news)
                saved += 1

            db.commit()
            return {"success": True, "saved": saved, "symbol": symbol}

        except Exception as e:
            db.rollback()
            self.logger.error(f"Error collecting news for {symbol}: {e}")
            return {"success": False, "error": str(e)}
        finally:
            db.close()

    # ==================== NSE DATA ====================

    async def collect_fii_dii(self) -> dict:
        """Collect FII/DII data from NSE."""
        from src.data.nse import NSECollector

        db = self._get_db()
        try:
            async with NSECollector() as nse:
                data = await nse.get_fii_dii_data()

            if not data:
                return {"success": False, "error": "No FII/DII data available"}

            # Check if exists
            existing = db.execute(
                select(InstitutionalActivity).where(
                    InstitutionalActivity.date == data.date,
                    InstitutionalActivity.activity_type == "fii_dii",
                    InstitutionalActivity.instrument_id == None,
                )
            ).scalar_one_or_none()

            if existing:
                # Update
                existing.fii_buy = data.fii_buy
                existing.fii_sell = data.fii_sell
                existing.fii_net = data.fii_net
                existing.dii_buy = data.dii_buy
                existing.dii_sell = data.dii_sell
                existing.dii_net = data.dii_net
            else:
                # Insert new
                activity = InstitutionalActivity(
                    date=data.date,
                    activity_type="fii_dii",
                    instrument_id=None,  # Market-wide
                    fii_buy=data.fii_buy,
                    fii_sell=data.fii_sell,
                    fii_net=data.fii_net,
                    dii_buy=data.dii_buy,
                    dii_sell=data.dii_sell,
                    dii_net=data.dii_net,
                )
                db.add(activity)

            db.commit()

            self.logger.info(f"FII/DII data saved for {data.date}")
            return {
                "success": True,
                "date": str(data.date),
                "fii_net": float(data.fii_net),
                "dii_net": float(data.dii_net),
            }

        except Exception as e:
            db.rollback()
            self.logger.error(f"Error collecting FII/DII: {e}")
            return {"success": False, "error": str(e)}
        finally:
            db.close()

    async def collect_bulk_deals(self) -> dict:
        """Collect bulk deals from NSE."""
        from src.data.nse import NSECollector

        db = self._get_db()
        try:
            async with NSECollector() as nse:
                deals = await nse.get_bulk_deals()

            if not deals:
                return {"success": True, "saved": 0, "message": "No bulk deals today"}

            saved = 0
            for deal in deals:
                # Get instrument ID if available
                inst = db.execute(
                    select(Instrument).where(Instrument.symbol == deal.symbol)
                ).scalar_one_or_none()

                # Check if exists
                existing = db.execute(
                    select(InstitutionalActivity).where(
                        InstitutionalActivity.date == deal.date,
                        InstitutionalActivity.activity_type == "bulk_deal",
                        InstitutionalActivity.client_name == deal.client_name,
                        InstitutionalActivity.instrument_id == (inst.id if inst else None),
                    )
                ).scalar_one_or_none()

                if existing:
                    continue

                activity = InstitutionalActivity(
                    date=deal.date,
                    activity_type="bulk_deal",
                    instrument_id=inst.id if inst else None,
                    client_name=deal.client_name,
                    deal_type=deal.deal_type,
                    quantity=deal.quantity,
                    price=deal.price,
                    remarks=deal.remarks,
                )
                db.add(activity)
                saved += 1

            db.commit()
            self.logger.info(f"Bulk deals saved: {saved}")
            return {"success": True, "saved": saved}

        except Exception as e:
            db.rollback()
            self.logger.error(f"Error collecting bulk deals: {e}")
            return {"success": False, "error": str(e)}
        finally:
            db.close()

    # ==================== SOCIAL ====================

    def collect_reddit(self, limit_per_sub: int = 25) -> dict:
        """Collect Reddit posts from Indian stock subreddits."""
        from src.data.reddit import RedditCollector

        db = self._get_db()
        try:
            collector = RedditCollector()
            posts = collector.fetch_all_subreddits(limit_per_sub=limit_per_sub)

            saved = 0
            for post in posts:
                # Check if exists
                existing = db.execute(
                    select(SocialPost).where(SocialPost.post_id == post.post_id)
                ).scalar_one_or_none()

                if existing:
                    # Update engagement
                    existing.score = post.score
                    existing.comments = post.num_comments
                    continue

                mention = SocialPost(
                    post_id=post.post_id,
                    platform="reddit",
                    title=post.title,
                    content=post.content[:5000] if post.content else None,
                    author=post.author,
                    url=post.url,
                    score=post.score,
                    comments=post.num_comments,
                    posted_at=post.created_at,
                )
                db.add(mention)
                saved += 1

            db.commit()
            self.logger.info(f"Reddit posts saved: {saved}")
            return {"success": True, "saved": saved, "total_fetched": len(posts)}

        except Exception as e:
            db.rollback()
            self.logger.error(f"Error collecting Reddit: {e}")
            return {"success": False, "error": str(e)}
        finally:
            db.close()

    # ==================== TRENDS ====================

    def collect_trends(self, symbols: list[str]) -> dict:
        """Collect Google Trends data for symbols."""
        from src.data.trends import TrendsCollector

        db = self._get_db()
        try:
            collector = TrendsCollector()
            saved = 0

            for symbol in symbols:
                result = collector.detect_fomo(symbol)

                if "error" in result:
                    continue

                trend = TrendRecord(
                    symbol=symbol,
                    keyword=f"{symbol} stock",
                    interest_value=result["current_interest"],
                    interest_avg_7d=int(result["average_interest"]),
                    interest_change_pct=Decimal(str(result["above_average_pct"])),
                    fomo_detected=result["fomo_detected"],
                    fomo_level=result["fomo_level"],
                    recorded_at=datetime.utcnow(),
                )
                db.add(trend)
                saved += 1

            db.commit()
            self.logger.info(f"Trends data saved: {saved}")
            return {"success": True, "saved": saved}

        except Exception as e:
            db.rollback()
            self.logger.error(f"Error collecting trends: {e}")
            return {"success": False, "error": str(e)}
        finally:
            db.close()

    # ==================== ORCHESTRATION ====================

    async def run_pre_market(self) -> dict:
        """
        Pre-market data collection (run at 8:00 AM).

        Collects:
        - Overnight news
        - Previous day FII/DII
        """
        self.logger.info("Starting pre-market data collection...")

        results = {}

        # News
        results["news"] = await self.collect_news()

        # FII/DII (previous day)
        results["fii_dii"] = await self.collect_fii_dii()

        # Bulk deals
        results["bulk_deals"] = await self.collect_bulk_deals()

        self.logger.info(f"Pre-market collection complete: {results}")
        return results

    async def run_post_market(self) -> dict:
        """
        Post-market data collection (run at 4:00 PM).

        Collects:
        - End of day prices
        - Day's news
        - FII/DII
        - Bulk deals
        """
        self.logger.info("Starting post-market data collection...")

        results = {}

        # News
        results["news"] = await self.collect_news()

        # FII/DII
        results["fii_dii"] = await self.collect_fii_dii()

        # Bulk deals
        results["bulk_deals"] = await self.collect_bulk_deals()

        # Reddit
        results["reddit"] = self.collect_reddit()

        self.logger.info(f"Post-market collection complete: {results}")
        return results

    def get_collection_stats(self) -> dict:
        """Get statistics about collected data."""
        from sqlalchemy import func

        db = self._get_db()
        try:
            news_count = db.execute(select(func.count(NewsItem.id))).scalar()
            news_today = db.execute(
                select(func.count(NewsItem.id))
                .where(NewsItem.created_at >= date.today())
            ).scalar()

            fiidii_count = db.execute(select(func.count(FIIDIIActivity.id))).scalar()
            fiidii_latest = db.execute(
                select(func.max(FIIDIIActivity.date))
            ).scalar()

            bulk_count = db.execute(select(func.count(BulkDeal.id))).scalar()

            social_count = db.execute(select(func.count(SocialPost.id))).scalar()

            trends_count = db.execute(select(func.count(TrendRecord.id))).scalar()

            return {
                "news": {
                    "total": news_count,
                    "today": news_today,
                },
                "fii_dii": {
                    "total_days": fiidii_count,
                    "latest_date": str(fiidii_latest) if fiidii_latest else None,
                },
                "bulk_deals": {
                    "total": bulk_count,
                },
                "social": {
                    "total": social_count,
                },
                "trends": {
                    "total": trends_count,
                },
            }
        finally:
            db.close()
