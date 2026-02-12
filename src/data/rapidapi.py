"""
RapidAPI Data Collectors.

Paid but reliable data sources:
- Yahoo Finance (prices, fundamentals)
- Reddit (social sentiment)

Setup:
1. Go to https://rapidapi.com
2. Subscribe to:
   - Yahoo Finance: https://rapidapi.com/sparior/api/yahoo-finance15
   - Reddit: https://rapidapi.com/socialminer/api/reddit34
3. Add to .env:
   RAPIDAPI_KEY=your_key_here
"""

import asyncio
from dataclasses import dataclass
from datetime import datetime, date
from decimal import Decimal
from typing import Any, Optional

import aiohttp

from src.core.config import settings
from src.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class PriceData:
    """Stock price data."""
    symbol: str
    date: date
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: int
    adj_close: Optional[Decimal] = None


@dataclass
class RedditPost:
    """Reddit post data."""
    post_id: str
    subreddit: str
    title: str
    content: str
    author: str
    url: str
    score: int
    num_comments: int
    created_at: datetime


class YahooFinanceAPI:
    """
    Yahoo Finance via RapidAPI.

    Endpoints:
    - /api/v1/markets/stock/history - Historical prices
    - /api/v1/markets/stock/quotes - Real-time quotes
    - /api/v1/markets/stock/modules - Fundamentals
    """

    BASE_URL = "https://yahoo-finance15.p.rapidapi.com"

    def __init__(self, api_key: str = None):
        self.api_key = api_key or getattr(settings, 'rapidapi_key', None)
        if not self.api_key:
            logger.warning("RAPIDAPI_KEY not set. Yahoo Finance API won't work.")

        self.headers = {
            "X-RapidAPI-Key": self.api_key or "",
            "X-RapidAPI-Host": "yahoo-finance15.p.rapidapi.com",
        }
        self.session: aiohttp.ClientSession = None
        self.logger = logger

    async def __aenter__(self):
        self.session = aiohttp.ClientSession(headers=self.headers)
        return self

    async def __aexit__(self, *args):
        if self.session:
            await self.session.close()

    async def _get(self, endpoint: str, params: dict = None) -> dict | None:
        """Make GET request to RapidAPI."""
        if not self.api_key:
            self.logger.error("RAPIDAPI_KEY not configured")
            return None

        url = f"{self.BASE_URL}{endpoint}"

        try:
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    text = await response.text()
                    self.logger.error(f"RapidAPI error {response.status}: {text[:200]}")
                    return None
        except Exception as e:
            self.logger.error(f"RapidAPI request failed: {e}")
            return None

    async def get_historical_prices(
        self,
        symbol: str,
        interval: str = "1d",
        range_period: str = "1y",
    ) -> list[PriceData]:
        """
        Get historical price data.

        Args:
            symbol: Stock symbol (e.g., "RELIANCE.NS" for NSE)
            interval: 1m, 5m, 15m, 1h, 1d, 1wk, 1mo
            range_period: 1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, max

        Returns:
            List of PriceData objects
        """
        # Add .NS suffix for Indian stocks if not present
        if not symbol.endswith('.NS') and not symbol.endswith('.BO'):
            symbol = f"{symbol}.NS"

        data = await self._get(
            "/api/v1/markets/stock/history",
            params={
                "symbol": symbol,
                "interval": interval,
                "diffandsplits": "false",
            }
        )

        if not data or 'body' not in data:
            return []

        prices = []
        try:
            body = data.get('body', {})

            # Body is a dict with timestamps as keys
            for timestamp_str, item in body.items():
                if not isinstance(item, dict):
                    continue

                # Parse date from the item
                date_str = item.get('date')
                if date_str:
                    dt = datetime.strptime(date_str, '%Y-%m-%d').date()
                else:
                    dt = datetime.fromtimestamp(int(timestamp_str)).date()

                prices.append(PriceData(
                    symbol=symbol.replace('.NS', '').replace('.BO', ''),
                    date=dt,
                    open=Decimal(str(item.get('open', 0))),
                    high=Decimal(str(item.get('high', 0))),
                    low=Decimal(str(item.get('low', 0))),
                    close=Decimal(str(item.get('close', 0))),
                    volume=int(item.get('volume', 0)),
                    adj_close=Decimal(str(item.get('adjclose', 0))) if item.get('adjclose') else None,
                ))

            # Sort by date
            prices.sort(key=lambda x: x.date)

            self.logger.info(f"Fetched {len(prices)} price records for {symbol}")
            return prices

        except Exception as e:
            self.logger.error(f"Error parsing price data: {e}")
            return []

    async def get_quote(self, symbol: str) -> dict:
        """Get real-time quote for a stock."""
        if not symbol.endswith('.NS') and not symbol.endswith('.BO'):
            symbol = f"{symbol}.NS"

        data = await self._get(
            "/api/v1/markets/stock/quotes",
            params={"ticker": symbol}
        )

        if not data or 'body' not in data:
            return {}

        try:
            body = data.get('body', [])
            # Body is a list - get first item
            if isinstance(body, list) and len(body) > 0:
                quote = body[0]
            else:
                return {}

            return {
                'symbol': symbol.replace('.NS', '').replace('.BO', ''),
                'name': quote.get('shortName') or quote.get('longName'),
                'price': quote.get('regularMarketPrice'),
                'change': quote.get('regularMarketChange'),
                'change_pct': quote.get('regularMarketChangePercent'),
                'volume': quote.get('regularMarketVolume'),
                'high': quote.get('regularMarketDayHigh'),
                'low': quote.get('regularMarketDayLow'),
                'open': quote.get('regularMarketOpen'),
                'prev_close': quote.get('regularMarketPreviousClose'),
                'market_cap': quote.get('marketCap'),
                'pe_ratio': quote.get('trailingPE'),
                'week52_high': quote.get('fiftyTwoWeekHigh'),
                'week52_low': quote.get('fiftyTwoWeekLow'),
                'avg_volume': quote.get('averageDailyVolume3Month'),
                'market_state': quote.get('marketState'),
            }
        except Exception as e:
            self.logger.error(f"Error parsing quote: {e}")
            return {}

    async def get_fundamentals(self, symbol: str) -> dict:
        """Get company fundamentals."""
        if not symbol.endswith('.NS') and not symbol.endswith('.BO'):
            symbol = f"{symbol}.NS"

        data = await self._get(
            "/api/v1/markets/stock/modules",
            params={
                "ticker": symbol,
                "module": "financial-data,default-key-statistics"
            }
        )

        if not data or 'body' not in data:
            return {}

        try:
            body = data.get('body', {})
            return {
                'symbol': symbol.replace('.NS', ''),
                'pe_ratio': body.get('trailingPE', {}).get('raw'),
                'pb_ratio': body.get('priceToBook', {}).get('raw'),
                'roe': body.get('returnOnEquity', {}).get('raw'),
                'debt_to_equity': body.get('debtToEquity', {}).get('raw'),
                'revenue_growth': body.get('revenueGrowth', {}).get('raw'),
                'profit_margin': body.get('profitMargins', {}).get('raw'),
                'market_cap': body.get('marketCap', {}).get('raw'),
            }
        except Exception as e:
            self.logger.error(f"Error parsing fundamentals: {e}")
            return {}


class RedditAPI:
    """
    Reddit via RapidAPI (reddit34 API).

    Endpoints:
    - /getSubredditInfo - Get subreddit info
    - /getPostsBySubreddit - Get posts from subreddit
    - /searchPosts - Search posts
    """

    BASE_URL = "https://reddit34.p.rapidapi.com"

    # Indian stock subreddits
    SUBREDDITS = [
        "IndianStreetBets",
        "IndianStockMarket",
        "IndiaInvestments",
        "DalalStreetBets",
    ]

    def __init__(self, api_key: str = None):
        self.api_key = api_key or getattr(settings, 'rapidapi_key', None)
        if not self.api_key:
            logger.warning("RAPIDAPI_KEY not set. Reddit API won't work.")

        self.headers = {
            "x-rapidapi-key": self.api_key or "",
            "x-rapidapi-host": "reddit34.p.rapidapi.com",
        }
        self.session: aiohttp.ClientSession = None
        self.logger = logger

    async def __aenter__(self):
        self.session = aiohttp.ClientSession(headers=self.headers)
        return self

    async def __aexit__(self, *args):
        if self.session:
            await self.session.close()

    async def _get(self, endpoint: str, params: dict = None) -> dict | None:
        """Make GET request to RapidAPI."""
        if not self.api_key:
            self.logger.error("RAPIDAPI_KEY not configured")
            return None

        url = f"{self.BASE_URL}{endpoint}"

        try:
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    text = await response.text()
                    self.logger.error(f"Reddit API error {response.status}: {text[:200]}")
                    return None
        except Exception as e:
            self.logger.error(f"Reddit API request failed: {e}")
            return None

    async def get_subreddit_posts(
        self,
        subreddit: str,
        sort: str = "hot",
        limit: int = 25,
    ) -> list[RedditPost]:
        """
        Get posts from a subreddit.

        Args:
            subreddit: Subreddit name (without r/)
            sort: hot, new, top, rising
            limit: Number of posts (max 100)
        """
        data = await self._get(
            "/getPostsBySubreddit",
            params={
                "subreddit": subreddit,
                "sort": sort,
            }
        )

        if not data or not data.get('success'):
            return []

        posts = []
        try:
            # reddit34 API structure: data.posts[].data
            posts_data = data.get('data', {}).get('posts', [])

            for item in posts_data[:limit]:
                post = item.get('data', {})

                # Parse timestamp
                created_utc = post.get('created_utc', 0)
                if created_utc:
                    created_at = datetime.fromtimestamp(created_utc)
                else:
                    created_at = datetime.now()

                posts.append(RedditPost(
                    post_id=post.get('id', ''),
                    subreddit=subreddit,
                    title=post.get('title', ''),
                    content=post.get('selftext', ''),
                    author=post.get('author', ''),
                    url=f"https://reddit.com{post.get('permalink', '')}",
                    score=post.get('score', 0),
                    num_comments=post.get('num_comments', 0),
                    created_at=created_at,
                ))

            self.logger.info(f"Fetched {len(posts)} posts from r/{subreddit}")
            return posts

        except Exception as e:
            self.logger.error(f"Error parsing Reddit posts: {e}")
            return []

    async def fetch_all_subreddits(self, limit_per_sub: int = 25) -> list[RedditPost]:
        """Fetch posts from all Indian stock subreddits."""
        all_posts = []

        for subreddit in self.SUBREDDITS:
            posts = await self.get_subreddit_posts(subreddit, limit=limit_per_sub)
            all_posts.extend(posts)
            await asyncio.sleep(0.5)  # Rate limit

        self.logger.info(f"Fetched {len(all_posts)} total posts from {len(self.SUBREDDITS)} subreddits")
        return all_posts

    async def search_posts(self, query: str, limit: int = 25) -> list[RedditPost]:
        """Search for posts containing a keyword."""
        data = await self._get(
            "/searchPosts",
            params={
                "query": query,
                "sort": "relevance",
            }
        )

        if not data or not data.get('success'):
            return []

        posts = []
        try:
            posts_data = data.get('data', {}).get('posts', [])

            for item in posts_data[:limit]:
                post = item.get('data', {})

                created_utc = post.get('created_utc', 0)
                if created_utc:
                    created_at = datetime.fromtimestamp(created_utc)
                else:
                    created_at = datetime.now()

                posts.append(RedditPost(
                    post_id=post.get('id', ''),
                    subreddit=post.get('subreddit', ''),
                    title=post.get('title', ''),
                    content=post.get('selftext', ''),
                    author=post.get('author', ''),
                    url=f"https://reddit.com{post.get('permalink', '')}",
                    score=post.get('score', 0),
                    num_comments=post.get('num_comments', 0),
                    created_at=created_at,
                ))

            return posts

        except Exception as e:
            self.logger.error(f"Error parsing search results: {e}")
            return []


# ============== CONVENIENCE FUNCTIONS ==============

async def fetch_stock_prices(symbols: list[str], period: str = "1y") -> dict[str, list[PriceData]]:
    """Fetch prices for multiple stocks."""
    results = {}

    async with YahooFinanceAPI() as api:
        for symbol in symbols:
            prices = await api.get_historical_prices(symbol, range_period=period)
            results[symbol] = prices
            await asyncio.sleep(0.2)  # Respect rate limits

    return results


async def fetch_reddit_sentiment() -> list[RedditPost]:
    """Fetch all Reddit posts from Indian stock subreddits."""
    async with RedditAPI() as api:
        return await api.fetch_all_subreddits()
