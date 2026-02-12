"""Reddit data collection for sentiment analysis."""

import asyncio
from dataclasses import dataclass
from datetime import datetime
from typing import Any

import praw
from praw.models import Submission

from src.core.config import settings
from src.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class RedditPostData:
    """Represents a Reddit post."""

    post_id: str
    subreddit: str
    title: str
    content: str
    author: str
    score: int
    num_comments: int
    upvote_ratio: float
    url: str
    created_at: datetime
    stocks_mentioned: list[str] | None = None


class RedditCollector:
    """Collects posts from Indian stock market subreddits."""

    # Target subreddits
    SUBREDDITS = [
        "IndianStockMarket",
        "IndiaInvestments",
        "DalalStreetBets",
        "IndianStreetBets",
    ]

    # Common stock-related keywords
    STOCK_KEYWORDS = [
        "buy", "sell", "hold", "bullish", "bearish", "target",
        "stop loss", "entry", "exit", "breakout", "breakdown",
        "support", "resistance", "earnings", "results", "dividend",
        "nifty", "banknifty", "sensex",
    ]

    def __init__(self):
        self.logger = logger
        self.reddit: praw.Reddit | None = None

    def _init_reddit(self):
        """Initialize Reddit client."""
        if self.reddit is None:
            if not settings.reddit_client_id:
                self.logger.warning("Reddit credentials not configured")
                return False

            self.reddit = praw.Reddit(
                client_id=settings.reddit_client_id,
                client_secret=settings.reddit_client_secret.get_secret_value(),
                user_agent=settings.reddit_user_agent,
            )
        return True

    def fetch_subreddit_posts(
        self,
        subreddit_name: str,
        sort: str = "hot",
        limit: int = 25,
        time_filter: str = "day",
    ) -> list[RedditPostData]:
        """
        Fetch posts from a subreddit.

        Args:
            subreddit_name: Name of subreddit
            sort: Sort method (hot, new, top, rising)
            limit: Number of posts to fetch
            time_filter: For 'top' sort - hour, day, week, month, year, all

        Returns:
            List of RedditPostData
        """
        if not self._init_reddit():
            return []

        posts = []
        try:
            subreddit = self.reddit.subreddit(subreddit_name)

            if sort == "hot":
                submissions = subreddit.hot(limit=limit)
            elif sort == "new":
                submissions = subreddit.new(limit=limit)
            elif sort == "top":
                submissions = subreddit.top(time_filter=time_filter, limit=limit)
            elif sort == "rising":
                submissions = subreddit.rising(limit=limit)
            else:
                submissions = subreddit.hot(limit=limit)

            for submission in submissions:
                post = RedditPostData(
                    post_id=submission.id,
                    subreddit=subreddit_name,
                    title=submission.title,
                    content=submission.selftext or "",
                    author=str(submission.author) if submission.author else "[deleted]",
                    score=submission.score,
                    num_comments=submission.num_comments,
                    upvote_ratio=submission.upvote_ratio,
                    url=f"https://reddit.com{submission.permalink}",
                    created_at=datetime.fromtimestamp(submission.created_utc),
                )
                posts.append(post)

            self.logger.debug(f"Fetched {len(posts)} posts from r/{subreddit_name}")

        except Exception as e:
            self.logger.error(f"Error fetching r/{subreddit_name}: {e}")

        return posts

    def fetch_all_subreddits(
        self,
        sort: str = "hot",
        limit_per_sub: int = 25,
    ) -> list[RedditPostData]:
        """Fetch posts from all configured subreddits."""
        all_posts = []

        for subreddit_name in self.SUBREDDITS:
            posts = self.fetch_subreddit_posts(
                subreddit_name, sort=sort, limit=limit_per_sub
            )
            all_posts.extend(posts)

        # Sort by score (most upvoted first)
        all_posts.sort(key=lambda x: x.score, reverse=True)

        self.logger.info(f"Fetched {len(all_posts)} total posts from all subreddits")
        return all_posts

    def search_stock_mentions(
        self,
        symbol: str,
        subreddit_name: str | None = None,
        limit: int = 25,
    ) -> list[RedditPostData]:
        """Search for posts mentioning a specific stock."""
        if not self._init_reddit():
            return []

        posts = []
        try:
            if subreddit_name:
                subreddit = self.reddit.subreddit(subreddit_name)
            else:
                # Search across all target subreddits
                subreddit = self.reddit.subreddit("+".join(self.SUBREDDITS))

            # Search for the symbol
            for submission in subreddit.search(symbol, limit=limit, sort="new"):
                post = RedditPostData(
                    post_id=submission.id,
                    subreddit=submission.subreddit.display_name,
                    title=submission.title,
                    content=submission.selftext or "",
                    author=str(submission.author) if submission.author else "[deleted]",
                    score=submission.score,
                    num_comments=submission.num_comments,
                    upvote_ratio=submission.upvote_ratio,
                    url=f"https://reddit.com{submission.permalink}",
                    created_at=datetime.fromtimestamp(submission.created_utc),
                    stocks_mentioned=[symbol],
                )
                posts.append(post)

            self.logger.debug(f"Found {len(posts)} posts mentioning {symbol}")

        except Exception as e:
            self.logger.error(f"Error searching for {symbol}: {e}")

        return posts

    def extract_stock_mentions(self, text: str, known_symbols: list[str]) -> list[str]:
        """Extract stock symbols mentioned in text."""
        mentioned = []
        text_upper = text.upper()

        for symbol in known_symbols:
            # Check for exact symbol mention (with word boundaries)
            if f" {symbol} " in f" {text_upper} " or f"${symbol}" in text_upper:
                mentioned.append(symbol)

        return mentioned

    def fetch_comments(self, post_id: str, limit: int = 50) -> list[dict]:
        """Fetch comments from a post for deeper sentiment analysis."""
        if not self._init_reddit():
            return []

        comments_data = []
        try:
            submission = self.reddit.submission(id=post_id)
            submission.comments.replace_more(limit=0)  # Don't expand "more comments"

            for comment in submission.comments.list()[:limit]:
                comments_data.append({
                    "comment_id": comment.id,
                    "author": str(comment.author) if comment.author else "[deleted]",
                    "body": comment.body,
                    "score": comment.score,
                    "created_at": datetime.fromtimestamp(comment.created_utc),
                })

        except Exception as e:
            self.logger.error(f"Error fetching comments for {post_id}: {e}")

        return comments_data

    def get_trending_stocks(self, limit: int = 10) -> list[dict[str, Any]]:
        """Identify trending stocks based on mention frequency and engagement."""
        posts = self.fetch_all_subreddits(sort="hot", limit_per_sub=50)

        # Count mentions and engagement per stock
        stock_stats: dict[str, dict] = {}

        # Common Indian stock symbols to look for
        common_symbols = [
            "RELIANCE", "TCS", "INFY", "HDFCBANK", "ICICIBANK",
            "SBIN", "BHARTIARTL", "ITC", "KOTAKBANK", "HINDUNILVR",
            "LT", "AXISBANK", "ASIANPAINT", "MARUTI", "BAJFINANCE",
            "TITAN", "TATAMOTORS", "WIPRO", "SUNPHARMA", "HCLTECH",
            "ADANIENT", "ADANIPORTS", "TATASTEEL", "JSWSTEEL", "POWERGRID",
            "ZOMATO", "PAYTM", "NYKAA", "DMART", "IRCTC",
        ]

        for post in posts:
            text = f"{post.title} {post.content}".upper()
            mentions = self.extract_stock_mentions(text, common_symbols)

            for symbol in mentions:
                if symbol not in stock_stats:
                    stock_stats[symbol] = {
                        "symbol": symbol,
                        "mention_count": 0,
                        "total_score": 0,
                        "total_comments": 0,
                        "posts": [],
                    }

                stock_stats[symbol]["mention_count"] += 1
                stock_stats[symbol]["total_score"] += post.score
                stock_stats[symbol]["total_comments"] += post.num_comments
                stock_stats[symbol]["posts"].append(post.post_id)

        # Sort by engagement (mentions * (score + comments))
        trending = sorted(
            stock_stats.values(),
            key=lambda x: x["mention_count"] * (x["total_score"] + x["total_comments"]),
            reverse=True,
        )[:limit]

        return trending
