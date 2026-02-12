"""
Cryptocurrency Data Collector.

Uses free CoinGecko API for crypto prices and market data.
"""

import asyncio
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Optional

import aiohttp

from src.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class CryptoData:
    """Cryptocurrency market data."""
    symbol: str
    name: str
    price_inr: Decimal
    market_cap: int
    volume_24h: int
    change_24h: float
    change_7d: Optional[float] = None
    rank: int = 0


class CryptoCollector:
    """
    Collects cryptocurrency data from CoinGecko.

    Free API - no key required.
    Rate limit: 10-30 calls/minute
    """

    BASE_URL = "https://api.coingecko.com/api/v3"

    def __init__(self):
        self.logger = logger
        self.session: aiohttp.ClientSession = None
        self.headers = {"User-Agent": "TradingBot/1.0"}

    async def __aenter__(self):
        self.session = aiohttp.ClientSession(headers=self.headers)
        return self

    async def __aexit__(self, *args):
        if self.session:
            await self.session.close()

    async def get_all_coins(self, limit: int = 100) -> list[dict]:
        """
        Get top cryptocurrencies by market cap.

        Returns list of coins with symbol, name, price, etc.
        """
        url = f"{self.BASE_URL}/coins/markets"
        params = {
            "vs_currency": "inr",
            "order": "market_cap_desc",
            "per_page": limit,
            "page": 1,
            "sparkline": "false",
        }

        try:
            async with self.session.get(url, params=params) as resp:
                if resp.status == 200:
                    data = await resp.json()

                    coins = []
                    for coin in data:
                        coins.append({
                            'symbol': coin.get('symbol', '').upper(),
                            'name': coin.get('name'),
                            'price': coin.get('current_price'),
                            'market_cap': coin.get('market_cap'),
                            'volume_24h': coin.get('total_volume'),
                            'change_24h': coin.get('price_change_percentage_24h'),
                            'change_7d': coin.get('price_change_percentage_7d_in_currency'),
                            'rank': coin.get('market_cap_rank'),
                            'image': coin.get('image'),
                        })

                    self.logger.info(f"Fetched {len(coins)} cryptocurrencies")
                    return coins
                else:
                    self.logger.error(f"CoinGecko error: {resp.status}")
                    return []
        except Exception as e:
            self.logger.error(f"Error fetching crypto: {e}")
            return []

    async def get_coin_history(self, coin_id: str, days: int = 365) -> list[dict]:
        """Get historical price data for a coin."""
        url = f"{self.BASE_URL}/coins/{coin_id}/market_chart"
        params = {
            "vs_currency": "inr",
            "days": days,
        }

        try:
            async with self.session.get(url, params=params) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    prices = data.get('prices', [])

                    history = []
                    for ts, price in prices:
                        history.append({
                            'timestamp': datetime.fromtimestamp(ts / 1000),
                            'price': price,
                        })

                    return history
                return []
        except Exception as e:
            self.logger.error(f"Error fetching history for {coin_id}: {e}")
            return []


# Convenience function
async def fetch_top_crypto(limit: int = 100) -> list[dict]:
    """Fetch top cryptocurrencies."""
    async with CryptoCollector() as collector:
        return await collector.get_all_coins(limit=limit)
