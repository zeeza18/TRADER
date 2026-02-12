"""Data collection modules."""

from src.data.market import MarketDataCollector
from src.data.news import NewsCollector
from src.data.reddit import RedditCollector
from src.data.nse import NSECollector
from src.data.trends import TrendsCollector

__all__ = [
    "MarketDataCollector",
    "NewsCollector",
    "RedditCollector",
    "NSECollector",
    "TrendsCollector",
]
