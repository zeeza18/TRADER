"""Google Trends data collector - retail interest indicator."""

from datetime import datetime, timedelta
from typing import Any

import pandas as pd

from src.core.logging import get_logger

logger = get_logger(__name__)

# Check if pytrends is installed
try:
    from pytrends.request import TrendReq
    PYTRENDS_AVAILABLE = True
except ImportError:
    PYTRENDS_AVAILABLE = False
    logger.warning("pytrends not installed. Run: pip install pytrends")


class TrendsCollector:
    """
    Google Trends data collector.

    Why this matters:
    - Spike in searches = retail FOMO building
    - Can detect interest BEFORE price moves
    - Free, no API key needed
    - Works for stock names, sectors, market terms

    Usage:
    - Track "Reliance stock" searches
    - Compare multiple stocks
    - Detect when retail is getting excited/scared
    """

    def __init__(self, language: str = "en-IN", timezone: int = 330):
        """
        Initialize trends collector.

        Args:
            language: Language code (en-IN for India)
            timezone: Timezone offset in minutes (330 = IST)
        """
        self.logger = logger

        if not PYTRENDS_AVAILABLE:
            self.pytrends = None
            return

        self.pytrends = TrendReq(
            hl=language,
            tz=timezone,
            timeout=(10, 25),
            retries=2,
            backoff_factor=0.1,
        )

    def get_interest_over_time(
        self,
        keywords: list[str],
        timeframe: str = "today 3-m",
        geo: str = "IN",
    ) -> pd.DataFrame:
        """
        Get search interest over time for keywords.

        Args:
            keywords: List of search terms (max 5)
            timeframe: Time range
                - "now 1-H" = last hour
                - "now 4-H" = last 4 hours
                - "now 1-d" = last day
                - "now 7-d" = last 7 days
                - "today 1-m" = last 30 days
                - "today 3-m" = last 90 days
                - "today 12-m" = last 12 months
            geo: Geography code (IN = India)

        Returns:
            DataFrame with interest values (0-100) over time
        """
        if not self.pytrends:
            self.logger.error("pytrends not available")
            return pd.DataFrame()

        try:
            # Build payload
            self.pytrends.build_payload(
                kw_list=keywords[:5],  # Max 5 keywords
                cat=0,  # All categories
                timeframe=timeframe,
                geo=geo,
            )

            # Get interest over time
            df = self.pytrends.interest_over_time()

            if df.empty:
                self.logger.warning(f"No trends data for {keywords}")
                return df

            # Remove isPartial column if present
            if 'isPartial' in df.columns:
                df = df.drop('isPartial', axis=1)

            self.logger.info(f"Got trends data: {len(df)} points for {keywords}")
            return df

        except Exception as e:
            self.logger.error(f"Error fetching trends: {e}")
            return pd.DataFrame()

    def get_interest_by_region(
        self,
        keywords: list[str],
        geo: str = "IN",
        resolution: str = "REGION",
    ) -> pd.DataFrame:
        """
        Get search interest by region/state.

        Args:
            keywords: Search terms
            geo: Geography (IN = India)
            resolution: COUNTRY, REGION, CITY, DMA

        Returns:
            DataFrame with interest by region
        """
        if not self.pytrends:
            return pd.DataFrame()

        try:
            self.pytrends.build_payload(kw_list=keywords[:5], geo=geo)
            df = self.pytrends.interest_by_region(resolution=resolution)
            return df
        except Exception as e:
            self.logger.error(f"Error fetching regional trends: {e}")
            return pd.DataFrame()

    def get_related_queries(self, keyword: str, geo: str = "IN") -> dict:
        """
        Get related search queries.

        Returns:
            Dict with 'top' and 'rising' queries
        """
        if not self.pytrends:
            return {}

        try:
            self.pytrends.build_payload(kw_list=[keyword], geo=geo)
            related = self.pytrends.related_queries()

            return {
                'top': related.get(keyword, {}).get('top', pd.DataFrame()),
                'rising': related.get(keyword, {}).get('rising', pd.DataFrame()),
            }
        except Exception as e:
            self.logger.error(f"Error fetching related queries: {e}")
            return {}

    def get_trending_searches(self, country: str = "india") -> pd.DataFrame:
        """Get today's trending searches in India."""
        if not self.pytrends:
            return pd.DataFrame()

        try:
            df = self.pytrends.trending_searches(pn=country)
            return df
        except Exception as e:
            self.logger.error(f"Error fetching trending searches: {e}")
            return pd.DataFrame()

    def compare_stocks(
        self,
        symbols: list[str],
        timeframe: str = "today 3-m",
    ) -> dict[str, Any]:
        """
        Compare search interest for multiple stocks.

        Args:
            symbols: Stock symbols to compare
            timeframe: Time range

        Returns:
            Dict with comparison data and analysis
        """
        # Convert symbols to search terms
        search_terms = [f"{s} stock" for s in symbols]

        df = self.get_interest_over_time(search_terms, timeframe=timeframe)

        if df.empty:
            return {"error": "No data available"}

        # Analyze
        analysis = {}
        for term in df.columns:
            symbol = term.replace(" stock", "")
            series = df[term]

            analysis[symbol] = {
                "current": int(series.iloc[-1]),
                "average": round(series.mean(), 1),
                "max": int(series.max()),
                "min": int(series.min()),
                "trend": "up" if series.iloc[-1] > series.iloc[-7] else "down",
                "change_7d": round(series.iloc[-1] - series.iloc[-7], 1) if len(series) > 7 else 0,
            }

        return {
            "data": df.to_dict(),
            "analysis": analysis,
            "most_searched": max(analysis, key=lambda x: analysis[x]["current"]),
            "trending_up": [s for s, a in analysis.items() if a["trend"] == "up"],
        }

    def detect_fomo(
        self,
        symbol: str,
        threshold: float = 50.0,
    ) -> dict:
        """
        Detect if there's FOMO (Fear Of Missing Out) for a stock.

        FOMO indicators:
        - Sudden spike in searches (>50% above average)
        - Rising trend in last 7 days
        - High absolute interest (>70)

        Args:
            symbol: Stock symbol
            threshold: Percentage above average to trigger FOMO alert

        Returns:
            Dict with FOMO analysis
        """
        df = self.get_interest_over_time([f"{symbol} stock"], timeframe="today 1-m")

        if df.empty:
            return {"error": "No data", "fomo_detected": False}

        series = df.iloc[:, 0]
        current = series.iloc[-1]
        average = series.mean()
        max_val = series.max()

        # Calculate metrics
        above_avg_pct = ((current - average) / average * 100) if average > 0 else 0
        recent_trend = series.iloc[-7:].mean() - series.iloc[-14:-7].mean() if len(series) > 14 else 0

        # FOMO detection
        fomo_detected = (
            above_avg_pct > threshold or  # Spike above average
            current > 70 or  # High absolute interest
            (recent_trend > 10 and current > 50)  # Rising trend with decent interest
        )

        return {
            "symbol": symbol,
            "current_interest": int(current),
            "average_interest": round(average, 1),
            "above_average_pct": round(above_avg_pct, 1),
            "recent_trend": round(recent_trend, 1),
            "fomo_detected": fomo_detected,
            "fomo_level": "high" if above_avg_pct > 100 else "medium" if above_avg_pct > 50 else "low",
            "recommendation": "Wait for pullback" if fomo_detected else "Normal interest",
        }
