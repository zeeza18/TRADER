"""
BSE India Data Scraper.

FREE data source for:
- Insider/Promoter Trading (SAST disclosures)
- Corporate Announcements
- Board Meetings / Earnings Calendar
- Corporate Actions (dividends, splits, bonuses)

Why this matters:
- Promoter buying = STRONGEST bullish signal
- Promoter selling = Warning sign
- Earnings dates = Avoid trading before results
"""

import asyncio
from dataclasses import dataclass
from datetime import datetime, date, timedelta
from decimal import Decimal
from typing import Any, Optional

import aiohttp

from src.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class InsiderTrade:
    """Insider/Promoter trading data."""
    symbol: str
    company_name: str
    person_name: str
    person_category: str  # Promoter, Promoter Group, KMP, Director
    transaction_type: str  # Buy, Sell
    shares_before: int
    shares_acquired: int
    shares_sold: int
    shares_after: int
    value_in_lakhs: Decimal
    transaction_date: date
    disclosure_date: date


@dataclass
class CorporateAnnouncement:
    """Corporate announcement from BSE."""
    symbol: str
    company_name: str
    subject: str
    announcement_type: str
    announcement_date: datetime
    pdf_url: Optional[str] = None


@dataclass
class EarningsDate:
    """Upcoming earnings/board meeting date."""
    symbol: str
    company_name: str
    meeting_date: date
    purpose: str  # Quarterly Results, Annual Results, Dividend


class BSECollector:
    """
    Scrapes data from BSE India.

    API endpoints discovered by analyzing BSE website.
    """

    BASE_URL = "https://api.bseindia.com"

    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate, br",
        "Origin": "https://www.bseindia.com",
        "Referer": "https://www.bseindia.com/",
        "Connection": "keep-alive",
    }

    def __init__(self):
        self.logger = logger
        self.session: aiohttp.ClientSession = None

    async def __aenter__(self):
        self.session = aiohttp.ClientSession(
            headers=self.HEADERS,
            timeout=aiohttp.ClientTimeout(total=30),
        )
        return self

    async def __aexit__(self, *args):
        if self.session:
            await self.session.close()

    async def _get(self, url: str, params: dict = None) -> dict | list | None:
        """Make GET request."""
        try:
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    self.logger.warning(f"BSE API returned {response.status}")
                    return None
        except Exception as e:
            self.logger.error(f"BSE API error: {e}")
            return None

    async def get_insider_trading(
        self,
        from_date: date = None,
        to_date: date = None,
    ) -> list[InsiderTrade]:
        """
        Get insider/promoter trading disclosures (SAST).

        This is the MOST VALUABLE data for Indian markets.
        Promoter buying = Very strong bullish signal.
        """
        if not from_date:
            from_date = date.today() - timedelta(days=30)
        if not to_date:
            to_date = date.today()

        # BSE Insider Trading API
        url = f"{self.BASE_URL}/BseIndiaAPI/api/InsiderTrading/w"
        params = {
            "fromdate": from_date.strftime("%Y%m%d"),
            "todate": to_date.strftime("%Y%m%d"),
        }

        data = await self._get(url, params)

        if not data:
            # Fallback: Try scraping the webpage
            return await self._get_insider_trading_fallback(from_date, to_date)

        trades = []
        try:
            for item in data:
                trades.append(InsiderTrade(
                    symbol=item.get('SCRIP_CD', ''),
                    company_name=item.get('SLONGNAME', ''),
                    person_name=item.get('ACQNAME', ''),
                    person_category=item.get('PERSONCAT', ''),
                    transaction_type=item.get('TDPTTRANSTYPE', ''),
                    shares_before=int(item.get('BEFAQSHAR', 0) or 0),
                    shares_acquired=int(item.get('SECACQ', 0) or 0),
                    shares_sold=int(item.get('SECDIS', 0) or 0),
                    shares_after=int(item.get('AFTAQSHAR', 0) or 0),
                    value_in_lakhs=Decimal(str(item.get('VALUE', 0) or 0)),
                    transaction_date=datetime.strptime(
                        item.get('ACQUPTO', ''), '%d-%b-%Y'
                    ).date() if item.get('ACQUPTO') else date.today(),
                    disclosure_date=datetime.strptime(
                        item.get('INTIMDT', ''), '%d-%b-%Y'
                    ).date() if item.get('INTIMDT') else date.today(),
                ))

            self.logger.info(f"Fetched {len(trades)} insider trades")
            return trades

        except Exception as e:
            self.logger.error(f"Error parsing insider trades: {e}")
            return []

    async def _get_insider_trading_fallback(
        self,
        from_date: date,
        to_date: date,
    ) -> list[InsiderTrade]:
        """Fallback method using alternative endpoint."""
        # Try alternative BSE API
        url = "https://www.bseindia.com/corporates/Insider_Trading_new.aspx"
        # This requires form submission - skip for now
        self.logger.warning("Insider trading fallback not implemented")
        return []

    async def get_announcements(
        self,
        symbol: str = None,
        days: int = 7,
    ) -> list[CorporateAnnouncement]:
        """
        Get corporate announcements.

        Types: Results, Dividend, Board Meeting, AGM, etc.
        """
        from_date = date.today() - timedelta(days=days)

        url = f"{self.BASE_URL}/BseIndiaAPI/api/AnnGetData/w"
        params = {
            "strCat": "-1",  # All categories
            "strPrevDate": from_date.strftime("%Y%m%d"),
            "strScrip": symbol or "",
            "strSearch": "P",
            "strToDate": date.today().strftime("%Y%m%d"),
            "strType": "C",
        }

        data = await self._get(url, params)

        if not data:
            return []

        announcements = []
        try:
            table = data.get('Table', [])
            for item in table:
                announcements.append(CorporateAnnouncement(
                    symbol=item.get('SCRIP_CD', ''),
                    company_name=item.get('SLONGNAME', ''),
                    subject=item.get('NEWSSUB', ''),
                    announcement_type=item.get('CATEGORYNAME', ''),
                    announcement_date=datetime.strptime(
                        item.get('NEWS_DT', ''), '%Y-%m-%dT%H:%M:%S'
                    ) if item.get('NEWS_DT') else datetime.now(),
                    pdf_url=item.get('ATTACHMENT', ''),
                ))

            self.logger.info(f"Fetched {len(announcements)} announcements")
            return announcements

        except Exception as e:
            self.logger.error(f"Error parsing announcements: {e}")
            return []

    async def get_board_meetings(
        self,
        days_ahead: int = 30,
    ) -> list[EarningsDate]:
        """
        Get upcoming board meetings (earnings dates).

        CRITICAL: Never trade before earnings unless you know results.
        """
        from_date = date.today()
        to_date = date.today() + timedelta(days=days_ahead)

        url = f"{self.BASE_URL}/BseIndiaAPI/api/GetBoardMeeting/w"
        params = {
            "fromdate": from_date.strftime("%Y%m%d"),
            "todate": to_date.strftime("%Y%m%d"),
        }

        data = await self._get(url, params)

        if not data:
            return []

        meetings = []
        try:
            for item in data:
                # Parse meeting date
                meeting_date_str = item.get('MEETING_DATE', '')
                if meeting_date_str:
                    try:
                        meeting_date = datetime.strptime(
                            meeting_date_str, '%d-%b-%Y'
                        ).date()
                    except:
                        continue
                else:
                    continue

                meetings.append(EarningsDate(
                    symbol=item.get('SCRIP_CD', ''),
                    company_name=item.get('SLONGNAME', ''),
                    meeting_date=meeting_date,
                    purpose=item.get('PURPOSE', ''),
                ))

            # Sort by date
            meetings.sort(key=lambda x: x.meeting_date)

            self.logger.info(f"Fetched {len(meetings)} upcoming board meetings")
            return meetings

        except Exception as e:
            self.logger.error(f"Error parsing board meetings: {e}")
            return []

    async def get_corporate_actions(
        self,
        symbol: str = None,
        days: int = 30,
    ) -> list[dict]:
        """
        Get corporate actions (dividends, splits, bonuses).
        """
        from_date = date.today() - timedelta(days=days)

        url = f"{self.BASE_URL}/BseIndiaAPI/api/DefaultData/w"
        params = {
            "Atea": "0",
            "Atea1": "0",
            "ddlVal1": symbol or "",
            "fdate": from_date.strftime("%Y%m%d"),
            "tdate": date.today().strftime("%Y%m%d"),
        }

        data = await self._get(url, params)

        if not data:
            return []

        actions = []
        try:
            for item in data:
                actions.append({
                    'symbol': item.get('SCRIP_CD', ''),
                    'company': item.get('SLONGNAME', ''),
                    'action_type': item.get('PURPOSE', ''),
                    'ex_date': item.get('EX_DT', ''),
                    'record_date': item.get('RECORD_DT', ''),
                    'details': item.get('DETAILS', ''),
                })

            self.logger.info(f"Fetched {len(actions)} corporate actions")
            return actions

        except Exception as e:
            self.logger.error(f"Error parsing corporate actions: {e}")
            return []


# ============== CONVENIENCE FUNCTIONS ==============

async def get_promoter_buying(days: int = 30) -> list[InsiderTrade]:
    """Get recent promoter buying activity - STRONGEST signal."""
    async with BSECollector() as bse:
        trades = await bse.get_insider_trading(
            from_date=date.today() - timedelta(days=days)
        )

        # Filter for promoter buys only
        promoter_buys = [
            t for t in trades
            if 'promoter' in t.person_category.lower()
            and t.transaction_type.lower() == 'buy'
            and t.shares_acquired > 0
        ]

        # Sort by value (biggest first)
        promoter_buys.sort(key=lambda x: x.value_in_lakhs, reverse=True)

        return promoter_buys


async def get_upcoming_results(days: int = 14) -> list[EarningsDate]:
    """Get stocks with results coming up - AVOID trading these."""
    async with BSECollector() as bse:
        meetings = await bse.get_board_meetings(days_ahead=days)

        # Filter for result-related meetings
        results = [
            m for m in meetings
            if any(kw in m.purpose.lower() for kw in ['result', 'quarterly', 'annual', 'financial'])
        ]

        return results
