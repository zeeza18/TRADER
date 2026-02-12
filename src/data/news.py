"""News collection from various Indian financial news sources."""

import asyncio
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from urllib.parse import urljoin

import aiohttp
import feedparser
from bs4 import BeautifulSoup

from src.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class NewsArticle:
    """Represents a news article."""

    title: str
    url: str
    source: str
    published_at: datetime | None = None
    content: str | None = None
    summary: str | None = None
    category: str | None = None


class NewsCollector:
    """Collects news from Indian financial news sources."""

    # RSS Feeds for Indian financial news
    RSS_FEEDS = {
        "moneycontrol": {
            "markets": "https://www.moneycontrol.com/rss/marketreports.xml",
            "news": "https://www.moneycontrol.com/rss/latestnews.xml",
            "business": "https://www.moneycontrol.com/rss/business.xml",
        },
        "economictimes": {
            "markets": "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms",
            "stocks": "https://economictimes.indiatimes.com/markets/stocks/rssfeeds/2146842.cms",
            "news": "https://economictimes.indiatimes.com/rssfeedstopstories.cms",
        },
        "livemint": {
            "markets": "https://www.livemint.com/rss/markets",
            "companies": "https://www.livemint.com/rss/companies",
        },
        "businessstandard": {
            "markets": "https://www.business-standard.com/rss/markets-106.rss",
            "companies": "https://www.business-standard.com/rss/companies-101.rss",
        },
    }

    # Google News RSS for custom searches
    GOOGLE_NEWS_BASE = "https://news.google.com/rss/search?q={query}+india+stock&hl=en-IN&gl=IN&ceid=IN:en"

    def __init__(self):
        self.logger = logger
        self.session: aiohttp.ClientSession | None = None

    async def __aenter__(self):
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=30),
            headers={"User-Agent": "AgenticTrader/1.0"},
        )
        return self

    async def __aexit__(self, *args):
        if self.session:
            await self.session.close()

    async def _ensure_session(self):
        if not self.session:
            self.session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=30),
                headers={"User-Agent": "AgenticTrader/1.0"},
            )

    async def fetch_rss_feed(self, url: str) -> list[NewsArticle]:
        """Fetch and parse an RSS feed."""
        await self._ensure_session()
        articles = []

        try:
            async with self.session.get(url) as response:
                if response.status != 200:
                    self.logger.warning(f"RSS feed returned {response.status}: {url}")
                    return []

                content = await response.text()
                feed = feedparser.parse(content)

                for entry in feed.entries[:20]:  # Limit to 20 per feed
                    published = None
                    if hasattr(entry, "published_parsed") and entry.published_parsed:
                        published = datetime(*entry.published_parsed[:6])

                    article = NewsArticle(
                        title=entry.get("title", ""),
                        url=entry.get("link", ""),
                        source=feed.feed.get("title", "Unknown"),
                        published_at=published,
                        summary=entry.get("summary", ""),
                    )
                    articles.append(article)

                self.logger.debug(f"Fetched {len(articles)} articles from {url}")

        except Exception as e:
            self.logger.error(f"Error fetching RSS feed {url}: {e}")

        return articles

    async def fetch_all_feeds(self) -> list[NewsArticle]:
        """Fetch all configured RSS feeds."""
        all_articles = []
        tasks = []

        for source, feeds in self.RSS_FEEDS.items():
            for category, url in feeds.items():
                tasks.append(self.fetch_rss_feed(url))

        results = await asyncio.gather(*tasks, return_exceptions=True)

        for result in results:
            if isinstance(result, list):
                all_articles.extend(result)
            elif isinstance(result, Exception):
                self.logger.error(f"Feed fetch error: {result}")

        # Deduplicate by URL
        seen_urls = set()
        unique_articles = []
        for article in all_articles:
            if article.url not in seen_urls:
                seen_urls.add(article.url)
                unique_articles.append(article)

        self.logger.info(f"Fetched {len(unique_articles)} unique articles from all feeds")
        return unique_articles

    async def search_stock_news(self, symbol: str, company_name: str = "") -> list[NewsArticle]:
        """Search for news about a specific stock using Google News RSS."""
        await self._ensure_session()

        query = f"{symbol}"
        if company_name:
            query += f"+OR+{company_name.replace(' ', '+')}"

        url = self.GOOGLE_NEWS_BASE.format(query=query)
        return await self.fetch_rss_feed(url)

    async def scrape_article_content(self, url: str) -> str | None:
        """Scrape full article content from URL."""
        await self._ensure_session()

        try:
            async with self.session.get(url) as response:
                if response.status != 200:
                    return None

                html = await response.text()
                soup = BeautifulSoup(html, "lxml")

                # Remove script and style elements
                for element in soup(["script", "style", "nav", "footer", "header"]):
                    element.decompose()

                # Try common article content selectors
                content_selectors = [
                    "article",
                    ".article-content",
                    ".story-content",
                    ".article-body",
                    ".content-body",
                    "#article-body",
                    ".post-content",
                ]

                for selector in content_selectors:
                    content_elem = soup.select_one(selector)
                    if content_elem:
                        # Get text and clean it
                        text = content_elem.get_text(separator="\n", strip=True)
                        if len(text) > 100:  # Minimum content length
                            return text[:5000]  # Limit content length

                # Fallback: get all paragraphs
                paragraphs = soup.find_all("p")
                text = "\n".join(p.get_text(strip=True) for p in paragraphs)
                if len(text) > 100:
                    return text[:5000]

                return None

        except Exception as e:
            self.logger.error(f"Error scraping {url}: {e}")
            return None

    async def get_news_for_stocks(
        self, symbols: list[str], limit_per_stock: int = 5
    ) -> dict[str, list[NewsArticle]]:
        """Get news for multiple stocks."""
        results = {}

        tasks = [self.search_stock_news(symbol) for symbol in symbols]
        all_results = await asyncio.gather(*tasks, return_exceptions=True)

        for symbol, result in zip(symbols, all_results):
            if isinstance(result, list):
                results[symbol] = result[:limit_per_stock]
            else:
                results[symbol] = []
                self.logger.error(f"Error fetching news for {symbol}: {result}")

        return results

    def filter_by_keywords(
        self, articles: list[NewsArticle], keywords: list[str]
    ) -> list[NewsArticle]:
        """Filter articles containing specific keywords."""
        filtered = []
        keywords_lower = [k.lower() for k in keywords]

        for article in articles:
            text = f"{article.title} {article.summary or ''}".lower()
            if any(kw in text for kw in keywords_lower):
                filtered.append(article)

        return filtered
