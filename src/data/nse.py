"""NSE India official data scraper - FII/DII flows, bulk deals, etc."""

import asyncio
from dataclasses import dataclass
from datetime import datetime, date
from decimal import Decimal
from typing import Any

import aiohttp
import pandas as pd

from src.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class FIIDIIData:
    """FII/DII trading data."""
    date: date
    fii_buy: Decimal
    fii_sell: Decimal
    fii_net: Decimal
    dii_buy: Decimal
    dii_sell: Decimal
    dii_net: Decimal


@dataclass
class BulkDeal:
    """Bulk deal data."""
    date: date
    symbol: str
    client_name: str
    deal_type: str  # BUY or SELL
    quantity: int
    price: Decimal
    remarks: str | None = None


class NSECollector:
    """
    Scrapes data from NSE India website.

    Data available (all FREE):
    - FII/DII daily activity (institutional money flow)
    - Bulk deals (>0.5% stake changes)
    - Block deals
    - Corporate actions
    - Market holidays
    """

    BASE_URL = "https://www.nseindia.com"

    # NSE requires these headers to not block requests
    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "Referer": "https://www.nseindia.com/",
    }

    def __init__(self):
        self.logger = logger
        self.session: aiohttp.ClientSession | None = None
        self._cookies = None

    async def __aenter__(self):
        await self._init_session()
        return self

    async def __aexit__(self, *args):
        if self.session:
            await self.session.close()

    async def _init_session(self):
        """Initialize session and get cookies from NSE homepage."""
        self.session = aiohttp.ClientSession(
            headers=self.HEADERS,
            timeout=aiohttp.ClientTimeout(total=30),
        )

        # Visit homepage first to get cookies (NSE requires this)
        try:
            async with self.session.get(self.BASE_URL) as response:
                self._cookies = response.cookies
                self.logger.debug("NSE session initialized")
        except Exception as e:
            self.logger.error(f"Failed to initialize NSE session: {e}")

    async def _get_json(self, endpoint: str) -> dict | None:
        """Make authenticated request to NSE API."""
        if not self.session:
            await self._init_session()

        url = f"{self.BASE_URL}{endpoint}"

        try:
            async with self.session.get(url, cookies=self._cookies) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    self.logger.warning(f"NSE API returned {response.status} for {endpoint}")
                    return None
        except Exception as e:
            self.logger.error(f"Error fetching {endpoint}: {e}")
            return None

    async def get_fii_dii_data(self) -> FIIDIIData | None:
        """
        Get today's FII/DII activity data.

        FII = Foreign Institutional Investors (smart money from abroad)
        DII = Domestic Institutional Investors (mutual funds, insurance, etc.)

        When FII buys consistently, market usually goes up.
        When FII sells, market often falls.
        """
        data = await self._get_json("/api/fiidiiTradeReact")

        if not data:
            return None

        try:
            # Parse FII data
            fii = next((d for d in data if d.get('category') == 'FII/FPI'), None)
            dii = next((d for d in data if d.get('category') == 'DII'), None)

            if not fii or not dii:
                return None

            return FIIDIIData(
                date=date.today(),
                fii_buy=Decimal(str(fii.get('buyValue', 0))),
                fii_sell=Decimal(str(fii.get('sellValue', 0))),
                fii_net=Decimal(str(fii.get('netValue', 0))),
                dii_buy=Decimal(str(dii.get('buyValue', 0))),
                dii_sell=Decimal(str(dii.get('sellValue', 0))),
                dii_net=Decimal(str(dii.get('netValue', 0))),
            )
        except Exception as e:
            self.logger.error(f"Error parsing FII/DII data: {e}")
            return None

    async def get_bulk_deals(self, for_date: date | None = None) -> list[BulkDeal]:
        """
        Get bulk deals for a date.

        Bulk deals = trades >0.5% of equity shares.
        Shows when big players are accumulating or distributing.
        """
        data = await self._get_json("/api/snapshot-capital-market-largedeal")

        if not data or 'BULK_DEALS_DATA' not in data:
            return []

        deals = []
        target_date = for_date or date.today()

        try:
            for deal in data.get('BULK_DEALS_DATA', []):
                date_str = deal.get('date', '')
                if not date_str:
                    continue

                deal_date = datetime.strptime(date_str, '%d-%b-%Y').date()

                if deal_date == target_date or for_date is None:
                    qty_str = deal.get('qty', '0').replace(',', '')
                    deals.append(BulkDeal(
                        date=deal_date,
                        symbol=deal.get('symbol', ''),
                        client_name=deal.get('clientName', ''),
                        deal_type=deal.get('buySell', ''),
                        quantity=int(qty_str) if qty_str else 0,
                        price=Decimal(str(deal.get('watp', 0))),
                        remarks=deal.get('remarks') if deal.get('remarks') != '-' else None,
                    ))

            self.logger.info(f"Found {len(deals)} bulk deals")
            return deals

        except Exception as e:
            self.logger.error(f"Error parsing bulk deals: {e}")
            return []

    async def get_market_status(self) -> dict:
        """Check if market is open."""
        data = await self._get_json("/api/marketStatus")

        if not data:
            return {"status": "unknown"}

        try:
            market_state = data.get('marketState', [{}])[0]
            return {
                "market": market_state.get('market', 'unknown'),
                "status": market_state.get('marketStatus', 'unknown'),
                "trade_date": market_state.get('tradeDate'),
                "index": market_state.get('index'),
                "last_price": market_state.get('last'),
                "variation": market_state.get('variation'),
                "percent_change": market_state.get('percentChange'),
            }
        except Exception as e:
            self.logger.error(f"Error parsing market status: {e}")
            return {"status": "error", "error": str(e)}

    async def get_nifty50_stocks(self) -> list[dict]:
        """Get current Nifty 50 constituents with live prices."""
        data = await self._get_json("/api/equity-stockIndices?index=NIFTY%2050")

        if not data or 'data' not in data:
            return []

        stocks = []
        for stock in data.get('data', []):
            if stock.get('symbol') == 'NIFTY 50':
                continue  # Skip index itself

            stocks.append({
                'symbol': stock.get('symbol'),
                'name': stock.get('companyName'),
                'open': stock.get('open'),
                'high': stock.get('dayHigh'),
                'low': stock.get('dayLow'),
                'close': stock.get('ltP'),  # Last traded price
                'prev_close': stock.get('previousClose'),
                'change': stock.get('change'),
                'change_pct': stock.get('pChange'),
                'volume': stock.get('totalTradedVolume'),
                'value': stock.get('totalTradedValue'),
            })

        self.logger.info(f"Got {len(stocks)} Nifty 50 stocks")
        return stocks

    async def get_stock_quote(self, symbol: str) -> dict | None:
        """Get detailed quote for a single stock."""
        data = await self._get_json(f"/api/quote-equity?symbol={symbol}")

        if not data:
            return None

        try:
            info = data.get('info', {})
            price_info = data.get('priceInfo', {})

            return {
                'symbol': info.get('symbol'),
                'name': info.get('companyName'),
                'series': info.get('series'),
                'industry': info.get('industry'),
                'isin': info.get('isin'),
                'current_price': price_info.get('lastPrice'),
                'open': price_info.get('open'),
                'high': price_info.get('intraDayHighLow', {}).get('max'),
                'low': price_info.get('intraDayHighLow', {}).get('min'),
                'prev_close': price_info.get('previousClose'),
                'change': price_info.get('change'),
                'change_pct': price_info.get('pChange'),
                'vwap': price_info.get('vwap'),
                'week_high_52': price_info.get('weekHighLow', {}).get('max'),
                'week_low_52': price_info.get('weekHighLow', {}).get('min'),
            }
        except Exception as e:
            self.logger.error(f"Error parsing quote for {symbol}: {e}")
            return None

    async def get_advances_declines(self) -> dict:
        """Get market breadth (advances vs declines)."""
        data = await self._get_json("/api/equity-stockIndices?index=SECURITIES%20IN%20F%26O")

        if not data:
            return {}

        try:
            advance = data.get('advance', {})
            return {
                'advances': advance.get('advances', 0),
                'declines': advance.get('declines', 0),
                'unchanged': advance.get('unchanged', 0),
            }
        except Exception as e:
            self.logger.error(f"Error parsing advances/declines: {e}")
            return {}

    async def get_india_vix(self) -> dict:
        """
        Get India VIX (Volatility Index).

        VIX > 20: High fear, market nervous
        VIX < 15: Low fear, complacency
        VIX spike: Usually means market crash incoming
        """
        data = await self._get_json("/api/allIndices")

        if not data or 'data' not in data:
            return {}

        try:
            for index in data.get('data', []):
                if index.get('index') == 'INDIA VIX':
                    return {
                        'value': index.get('last'),
                        'change': index.get('variation'),
                        'change_pct': index.get('percentChange'),
                        'high': index.get('high'),
                        'low': index.get('low'),
                    }
            return {}
        except Exception as e:
            self.logger.error(f"Error parsing India VIX: {e}")
            return {}

    async def get_sector_indices(self) -> list[dict]:
        """
        Get all sector indices (Nifty Bank, IT, Pharma, etc.)

        Useful for sector rotation strategy.
        """
        data = await self._get_json("/api/allIndices")

        if not data or 'data' not in data:
            return []

        sectors = []
        sector_names = [
            'NIFTY BANK', 'NIFTY IT', 'NIFTY PHARMA', 'NIFTY AUTO',
            'NIFTY FMCG', 'NIFTY METAL', 'NIFTY REALTY', 'NIFTY ENERGY',
            'NIFTY INFRA', 'NIFTY PSE', 'NIFTY MEDIA', 'NIFTY PRIVATE BANK',
            'NIFTY PSU BANK', 'NIFTY FIN SERVICE',
        ]

        try:
            for index in data.get('data', []):
                if index.get('index') in sector_names:
                    sectors.append({
                        'name': index.get('index'),
                        'value': index.get('last'),
                        'change': index.get('variation'),
                        'change_pct': index.get('percentChange'),
                        'open': index.get('open'),
                        'high': index.get('high'),
                        'low': index.get('low'),
                    })

            # Sort by performance
            sectors.sort(key=lambda x: x.get('change_pct', 0) or 0, reverse=True)
            return sectors
        except Exception as e:
            self.logger.error(f"Error parsing sector indices: {e}")
            return []

    async def get_stock_delivery_data(self, symbol: str) -> dict:
        """
        Get delivery percentage for a stock.

        High delivery % (>50%) = genuine buying, not just speculation
        Low delivery % (<30%) = mostly intraday traders, no conviction
        """
        data = await self._get_json(f"/api/quote-equity?symbol={symbol}&section=trade_info")

        if not data:
            return {}

        try:
            trade_info = data.get('tradeInfo', {}) or data.get('securityWiseDP', {})
            return {
                'symbol': symbol,
                'delivery_qty': trade_info.get('deliveryQuantity'),
                'delivery_pct': trade_info.get('deliveryToTradedQuantity'),
                'traded_qty': trade_info.get('tradedVolume'),
            }
        except Exception as e:
            self.logger.error(f"Error parsing delivery data for {symbol}: {e}")
            return {}

    async def get_insider_trading(self, symbol: str = None) -> list[dict]:
        """
        Get insider/promoter trading data (SAST disclosures).

        Promoter buying = STRONGEST bullish signal
        Promoter selling = Warning sign
        """
        # NSE SAST endpoint
        if symbol:
            data = await self._get_json(f"/api/corporates/insiderTrading?symbol={symbol}")
        else:
            data = await self._get_json("/api/corporates/insiderTrading")

        if not data or 'data' not in data:
            return []

        trades = []
        try:
            for item in data.get('data', []):
                trades.append({
                    'symbol': item.get('symbol', ''),
                    'company': item.get('company', ''),
                    'person_name': item.get('acquirerDisposerName', ''),
                    'person_category': item.get('personCategory', ''),
                    'transaction_type': item.get('acqMode', ''),
                    'shares_acquired': item.get('secAcq', 0),
                    'shares_sold': item.get('secSold', 0),
                    'value': item.get('value', 0),
                    'transaction_date': item.get('acqfromDt', ''),
                    'to_date': item.get('acqtoDt', ''),
                })

            self.logger.info(f"Fetched {len(trades)} insider trades")
            return trades

        except Exception as e:
            self.logger.error(f"Error parsing insider trades: {e}")
            return []

    async def get_upcoming_board_meetings(self) -> list[dict]:
        """
        Get upcoming board meetings (earnings dates).

        CRITICAL: Avoid trading before results unless you have conviction.
        """
        data = await self._get_json("/api/corporates/boardMeetings")

        if not data or 'data' not in data:
            return []

        meetings = []
        try:
            for item in data.get('data', []):
                meetings.append({
                    'symbol': item.get('symbol', ''),
                    'company': item.get('company', ''),
                    'meeting_date': item.get('meetingDate', ''),
                    'purpose': item.get('purpose', ''),
                })

            self.logger.info(f"Fetched {len(meetings)} board meetings")
            return meetings

        except Exception as e:
            self.logger.error(f"Error parsing board meetings: {e}")
            return []

    async def get_option_chain(self, symbol: str = "NIFTY") -> dict:
        """
        Get option chain data.

        Put/Call Ratio (PCR):
        - PCR > 1.2: Bullish (more puts = hedging)
        - PCR < 0.8: Bearish (more calls = retail FOMO)

        Max Pain: Price where maximum options expire worthless
        """
        endpoint = f"/api/option-chain-indices?symbol={symbol}"
        if symbol not in ['NIFTY', 'BANKNIFTY', 'FINNIFTY']:
            endpoint = f"/api/option-chain-equities?symbol={symbol}"

        data = await self._get_json(endpoint)

        if not data or 'records' not in data:
            return {}

        try:
            records = data.get('records', {})

            # Calculate PCR
            total_ce_oi = sum(
                r.get('CE', {}).get('openInterest', 0) or 0
                for r in records.get('data', [])
            )
            total_pe_oi = sum(
                r.get('PE', {}).get('openInterest', 0) or 0
                for r in records.get('data', [])
            )

            pcr = total_pe_oi / total_ce_oi if total_ce_oi > 0 else 0

            return {
                'symbol': symbol,
                'spot_price': records.get('underlyingValue'),
                'total_ce_oi': total_ce_oi,
                'total_pe_oi': total_pe_oi,
                'pcr': round(pcr, 2),
                'pcr_signal': 'bullish' if pcr > 1.2 else 'bearish' if pcr < 0.8 else 'neutral',
                'timestamp': records.get('timestamp'),
            }
        except Exception as e:
            self.logger.error(f"Error parsing option chain for {symbol}: {e}")
            return {}

    async def get_all_listed_stocks(self) -> list[dict]:
        """
        Get ALL listed stocks on NSE (~2000 stocks).

        This fetches the complete list of equities traded on NSE,
        not just Nifty 50 or F&O stocks.
        """
        data = await self._get_json("/api/market-data-pre-open?key=ALL")

        if not data or 'data' not in data:
            # Fallback: try equity master
            data = await self._get_json("/api/equity-master")
            if not data:
                return []

        stocks = []
        try:
            for item in data.get('data', []):
                metadata = item.get('metadata', {}) or item
                detail = item.get('detail', {}) or {}

                symbol = metadata.get('symbol') or item.get('symbol')
                if not symbol:
                    continue

                stocks.append({
                    'symbol': symbol,
                    'name': metadata.get('companyName') or detail.get('companyName') or symbol,
                    'series': metadata.get('series', 'EQ'),
                    'industry': metadata.get('industry'),
                    'isin': metadata.get('isin'),
                    'price': detail.get('lastPrice') or metadata.get('lastPrice'),
                    'change_pct': detail.get('pChange') or metadata.get('pChange'),
                    'market_cap': detail.get('marketCap'),
                })

            self.logger.info(f"Fetched {len(stocks)} total listed stocks")
            return stocks

        except Exception as e:
            self.logger.error(f"Error parsing all stocks: {e}")
            return []

    async def get_fno_stocks(self) -> list[dict]:
        """Get all F&O eligible stocks."""
        data = await self._get_json("/api/equity-stockIndices?index=SECURITIES%20IN%20F%26O")

        if not data or 'data' not in data:
            return []

        stocks = []
        for item in data.get('data', []):
            symbol = item.get('symbol')
            if not symbol or symbol == 'SECURITIES IN F&O':
                continue

            stocks.append({
                'symbol': symbol,
                'name': item.get('companyName'),
                'open': item.get('open'),
                'high': item.get('dayHigh'),
                'low': item.get('dayLow'),
                'price': item.get('ltP'),
                'prev_close': item.get('previousClose'),
                'change_pct': item.get('pChange'),
                'volume': item.get('totalTradedVolume'),
                'is_fno': True,
            })

        self.logger.info(f"Fetched {len(stocks)} F&O stocks")
        return stocks

    async def get_all_etfs(self) -> list[dict]:
        """Get ALL ETFs listed on NSE."""
        data = await self._get_json("/api/etf")

        if not data or 'data' not in data:
            return []

        etfs = []
        for item in data.get('data', []):
            symbol = item.get('symbol')
            if not symbol:
                continue

            meta = item.get('meta', {})
            etfs.append({
                'symbol': symbol,
                'name': meta.get('companyName', symbol),
                'isin': meta.get('isin'),
                'underlying': item.get('underlying'),
                'price': item.get('ltP'),
                'change_pct': item.get('pChange'),
                'nav': item.get('nav'),
            })

        self.logger.info(f"Fetched {len(etfs)} ETFs")
        return etfs

    async def get_all_indices(self) -> list[dict]:
        """Get ALL indices from NSE."""
        data = await self._get_json("/api/allIndices")

        if not data or 'data' not in data:
            return []

        indices = []
        for item in data.get('data', []):
            name = item.get('index')
            if not name:
                continue

            # Create symbol from name
            symbol = name.replace(' ', '_').replace('&', 'AND').upper()

            indices.append({
                'symbol': symbol,
                'name': name,
                'price': item.get('last'),
                'change': item.get('variation'),
                'change_pct': item.get('percentChange'),
                'open': item.get('open'),
                'high': item.get('high'),
                'low': item.get('low'),
            })

        self.logger.info(f"Fetched {len(indices)} indices")
        return indices
