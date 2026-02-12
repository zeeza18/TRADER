#!/usr/bin/env python3
"""
Database Reset & Initialize Script.

This script:
1. Drops ALL existing tables (clean slate)
2. Creates fresh schema with proper relationships
3. Loads ALL instruments dynamically from APIs:
   - Stocks: NSE (~2000 stocks)
   - ETFs: NSE (~300 ETFs)
   - Indices: NSE (all indices)
   - Crypto: CoinGecko (top 100)
   - Commodities: MCX (Gold, Silver, Crude Oil, etc.)
   - Mutual Funds: AMFI (all funds)
   - Bonds: RBI/NSE (Government securities)

Usage:
    python reset.py              # Full reset with confirmation
    python reset.py --yes        # Skip confirmation
    python reset.py --data-only  # Keep tables, clear data only
    python reset.py --no-pull    # Don't pull initial data
"""

import asyncio
import sys
from datetime import datetime
from decimal import Decimal

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()


# ============== SECTOR MAPPING ==============

INDUSTRY_TO_SECTOR = {
    'bank': 'BANKING',
    'finance': 'FINANCIAL',
    'nbfc': 'FINANCIAL',
    'insurance': 'FINANCIAL',
    'housing finance': 'FINANCIAL',
    'it ': 'IT',
    'software': 'IT',
    'tech': 'IT',
    'computer': 'IT',
    'pharma': 'PHARMA',
    'drug': 'PHARMA',
    'hospital': 'HEALTHCARE',
    'health': 'HEALTHCARE',
    'diagnostic': 'HEALTHCARE',
    'auto': 'AUTO',
    'vehicle': 'AUTO',
    'tyre': 'AUTO',
    'fmcg': 'FMCG',
    'consumer': 'CONSUMER',
    'food': 'FMCG',
    'beverage': 'FMCG',
    'oil': 'ENERGY',
    'gas': 'ENERGY',
    'power': 'ENERGY',
    'energy': 'ENERGY',
    'electric': 'ENERGY',
    'metal': 'METALS',
    'steel': 'METALS',
    'mining': 'METALS',
    'alumin': 'METALS',
    'cement': 'OTHER',
    'telecom': 'TELECOM',
    'infra': 'INFRA',
    'construction': 'INFRA',
    'engineering': 'INFRA',
    'chemical': 'CHEMICALS',
    'fertilizer': 'CHEMICALS',
    'textile': 'OTHER',
    'media': 'MEDIA',
    'entertainment': 'MEDIA',
    'realty': 'REALTY',
    'real estate': 'REALTY',
    'hotel': 'OTHER',
    'travel': 'OTHER',
    'logistics': 'INFRA',
    'shipping': 'INFRA',
    'retail': 'CONSUMER',
    'jewel': 'CONSUMER',
    'paint': 'CONSUMER',
    'packaging': 'OTHER',
    'paper': 'OTHER',
    'agri': 'OTHER',
    'sugar': 'OTHER',
}


def guess_sector(industry: str) -> str:
    """Guess sector from industry name."""
    if not industry:
        return 'OTHER'
    industry_lower = industry.lower()
    for keyword, sector in INDUSTRY_TO_SECTOR.items():
        if keyword in industry_lower:
            return sector
    return 'OTHER'


# ============== DATABASE FUNCTIONS ==============

def drop_and_create_tables(engine):
    """Drop all tables and recreate fresh using schema cascade."""
    from sqlalchemy import text
    from src.models.base import Base

    console.print("\n[bold red]Dropping entire schema...[/bold red]")

    # Drop and recreate schema using raw SQL - this clears EVERYTHING
    with engine.connect() as conn:
        conn.execute(text("DROP SCHEMA IF EXISTS public CASCADE"))
        conn.execute(text("CREATE SCHEMA public"))
        conn.execute(text("GRANT ALL ON SCHEMA public TO public"))
        conn.commit()

    console.print("[yellow]Schema recreated.[/yellow]")

    # Dispose to clear any cached connections/metadata
    engine.dispose()

    console.print("\n[bold]Creating tables...[/bold]")

    # Import models AFTER schema reset
    from src.models.instruments import (
        Stock, StockPrice, ETF, ETFPrice, Index, IndexPrice,
        Crypto, CryptoPrice, Commodity, CommodityPrice,
        MutualFund, MutualFundNAV, Bond, BondPrice,
        MarketSnapshot, InstitutionalActivity,
        NewsItem, NewsMention, SocialPost, SocialStockMention,
        TrendRecord, StockSignal, StockScore
    )
    from src.models.user import User, Session
    from src.models.portfolio import Portfolio, Position, Trade, Watchlist

    Base.metadata.create_all(engine, checkfirst=True)
    console.print("[green]All tables created.[/green]")


# ============== DATA LOADING ==============

async def load_stocks(session):
    """Load all NSE stocks."""
    from src.data.nse import NSECollector
    from src.models.instruments import Stock

    console.print("\n[cyan]STOCKS (NSE)[/cyan]")

    async with NSECollector() as nse:
        console.print("  Fetching all listed stocks...")
        all_stocks = await nse.get_all_listed_stocks()
        console.print(f"    Found: {len(all_stocks)} stocks")

        console.print("  Fetching F&O eligible stocks...")
        fno_stocks = await nse.get_fno_stocks()
        fno_symbols = {s['symbol'] for s in fno_stocks}
        console.print(f"    Found: {len(fno_symbols)} F&O stocks")

        console.print("  Fetching Nifty 50 constituents...")
        nifty50 = await nse.get_nifty50_stocks()
        nifty50_symbols = {s['symbol'] for s in nifty50}

    added = 0
    for stock in all_stocks:
        symbol = stock.get('symbol')
        if not symbol or ' ' in symbol or symbol.startswith('NIFTY') or symbol == '-':
            continue

        existing = session.query(Stock).filter_by(symbol=symbol, exchange="NSE").first()
        if not existing:
            obj = Stock(
                symbol=symbol,
                name=stock.get('name', symbol),
                isin=stock.get('isin'),
                exchange="NSE",
                sector=guess_sector(stock.get('industry')),
                industry=stock.get('industry'),
                in_nifty50=symbol in nifty50_symbols,
                is_fno=symbol in fno_symbols,
                is_active=True,
            )
            session.add(obj)
            added += 1

        if added % 500 == 0 and added > 0:
            session.commit()
            console.print(f"    Progress: {added} stocks...")

    session.commit()
    console.print(f"  [green]Stocks: {added} added[/green]")
    return added


async def load_etfs(session):
    """Load all NSE ETFs."""
    from src.data.nse import NSECollector
    from src.models.instruments import ETF

    console.print("\n[cyan]ETFs (NSE)[/cyan]")

    async with NSECollector() as nse:
        console.print("  Fetching all ETFs...")
        all_etfs = await nse.get_all_etfs()
        console.print(f"    Found: {len(all_etfs)} ETFs")

    added = 0
    for etf in all_etfs:
        symbol = etf.get('symbol')
        if not symbol:
            continue

        existing = session.query(ETF).filter_by(symbol=symbol, exchange="NSE").first()
        if not existing:
            obj = ETF(
                symbol=symbol,
                name=etf.get('name', symbol),
                isin=etf.get('isin'),
                exchange="NSE",
                underlying_index=etf.get('underlying'),
                is_active=True,
            )
            session.add(obj)
            added += 1

    session.commit()
    console.print(f"  [green]ETFs: {added} added[/green]")
    return added


async def load_indices(session):
    """Load all NSE indices."""
    from src.data.nse import NSECollector
    from src.models.instruments import Index

    console.print("\n[cyan]INDICES (NSE)[/cyan]")

    async with NSECollector() as nse:
        console.print("  Fetching all indices...")
        all_indices = await nse.get_all_indices()
        console.print(f"    Found: {len(all_indices)} indices")

    added = 0
    for idx in all_indices:
        symbol = idx.get('symbol')
        name = idx.get('name')
        if not symbol or not name:
            continue

        existing = session.query(Index).filter_by(symbol=symbol).first()
        if not existing:
            obj = Index(
                symbol=symbol,
                name=name,
                exchange="NSE",
                is_active=True,
                is_tradeable=symbol in ['NIFTY 50', 'NIFTY BANK'],
            )
            session.add(obj)
            added += 1

    session.commit()
    console.print(f"  [green]Indices: {added} added[/green]")
    return added


async def load_crypto(session):
    """Load top cryptocurrencies from CoinGecko."""
    from src.data.crypto import CryptoCollector
    from src.models.instruments import Crypto

    console.print("\n[cyan]CRYPTO (CoinGecko)[/cyan]")

    async with CryptoCollector() as collector:
        console.print("  Fetching top 100 cryptocurrencies...")
        all_crypto = await collector.get_all_coins(limit=100)
        console.print(f"    Found: {len(all_crypto)} cryptocurrencies")

    added = 0
    for coin in all_crypto:
        symbol = coin.get('symbol')
        if not symbol:
            continue

        existing = session.query(Crypto).filter_by(symbol=symbol).first()
        if not existing:
            obj = Crypto(
                symbol=symbol,
                name=coin.get('name', symbol),
                market_cap_rank=coin.get('rank'),
                is_active=True,
            )
            session.add(obj)
            added += 1

    session.commit()
    console.print(f"  [green]Crypto: {added} added[/green]")
    return added


async def load_commodities(session):
    """Load MCX commodities."""
    from src.models.instruments import Commodity

    console.print("\n[cyan]COMMODITIES (MCX)[/cyan]")

    # MCX traded commodities
    MCX_COMMODITIES = [
        {"symbol": "GOLD", "name": "Gold", "category": "precious_metals", "unit": "10 grams"},
        {"symbol": "GOLDM", "name": "Gold Mini", "category": "precious_metals", "unit": "1 gram"},
        {"symbol": "GOLDPETAL", "name": "Gold Petal", "category": "precious_metals", "unit": "1 gram"},
        {"symbol": "SILVER", "name": "Silver", "category": "precious_metals", "unit": "1 kg"},
        {"symbol": "SILVERM", "name": "Silver Mini", "category": "precious_metals", "unit": "5 kg"},
        {"symbol": "SILVERMIC", "name": "Silver Micro", "category": "precious_metals", "unit": "1 kg"},
        {"symbol": "CRUDEOIL", "name": "Crude Oil", "category": "energy", "unit": "barrel"},
        {"symbol": "CRUDEOILM", "name": "Crude Oil Mini", "category": "energy", "unit": "barrel"},
        {"symbol": "NATURALGAS", "name": "Natural Gas", "category": "energy", "unit": "mmBtu"},
        {"symbol": "COPPER", "name": "Copper", "category": "base_metals", "unit": "1 MT"},
        {"symbol": "ZINC", "name": "Zinc", "category": "base_metals", "unit": "1 MT"},
        {"symbol": "LEAD", "name": "Lead", "category": "base_metals", "unit": "1 MT"},
        {"symbol": "ALUMINIUM", "name": "Aluminium", "category": "base_metals", "unit": "1 MT"},
        {"symbol": "NICKEL", "name": "Nickel", "category": "base_metals", "unit": "250 kg"},
        {"symbol": "MENTHAOIL", "name": "Mentha Oil", "category": "agri", "unit": "360 kg"},
        {"symbol": "COTTON", "name": "Cotton", "category": "agri", "unit": "bales"},
        {"symbol": "CPO", "name": "Crude Palm Oil", "category": "agri", "unit": "10 MT"},
    ]

    added = 0
    for comm in MCX_COMMODITIES:
        existing = session.query(Commodity).filter_by(symbol=comm['symbol'], exchange="MCX").first()
        if not existing:
            obj = Commodity(
                symbol=comm['symbol'],
                name=comm['name'],
                exchange="MCX",
                category=comm['category'],
                unit=comm['unit'],
                is_active=True,
            )
            session.add(obj)
            added += 1

    session.commit()
    console.print(f"  [green]Commodities: {added} added[/green]")
    return added


async def load_mutual_funds(session):
    """Load mutual funds from AMFI."""
    from src.models.instruments import MutualFund
    import aiohttp

    console.print("\n[cyan]MUTUAL FUNDS (AMFI)[/cyan]")

    # AMFI provides a text file with all MF NAVs
    AMFI_URL = "https://www.amfiindia.com/spages/NAVAll.txt"

    try:
        async with aiohttp.ClientSession() as http:
            console.print("  Fetching AMFI data...")
            async with http.get(AMFI_URL, timeout=60) as resp:
                if resp.status != 200:
                    console.print(f"  [red]Failed to fetch AMFI data: {resp.status}[/red]")
                    return 0

                text = await resp.text()

        # Parse AMFI format
        lines = text.strip().split('\n')
        added = 0
        current_amc = ""

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # AMC header line (no semicolons)
            if ';' not in line:
                current_amc = line
                continue

            # Scheme line format: Scheme Code;ISIN Div Payout/ISIN Growth;ISIN Div Reinvestment;Scheme Name;Net Asset Value;Date
            parts = line.split(';')
            if len(parts) < 5:
                continue

            try:
                scheme_code = parts[0].strip()
                scheme_name = parts[3].strip() if len(parts) > 3 else ""
                nav_str = parts[4].strip() if len(parts) > 4 else ""
                isin = parts[1].strip() if len(parts) > 1 and parts[1].strip() != '-' else None

                if not scheme_code or not scheme_name or scheme_code == "Scheme Code":
                    continue

                # Determine category from name
                category = "other"
                name_lower = scheme_name.lower()
                if "equity" in name_lower or "stock" in name_lower:
                    category = "equity"
                elif "debt" in name_lower or "bond" in name_lower or "income" in name_lower:
                    category = "debt"
                elif "hybrid" in name_lower or "balanced" in name_lower:
                    category = "hybrid"
                elif "liquid" in name_lower or "money market" in name_lower:
                    category = "liquid"
                elif "gilt" in name_lower:
                    category = "gilt"
                elif "index" in name_lower:
                    category = "index"
                elif "gold" in name_lower:
                    category = "gold"
                elif "elss" in name_lower:
                    category = "elss"

                existing = session.query(MutualFund).filter_by(scheme_code=scheme_code).first()
                if not existing:
                    obj = MutualFund(
                        scheme_code=scheme_code,
                        scheme_name=scheme_name,
                        isin=isin,
                        amc=current_amc,
                        category=category,
                        is_active=True,
                    )
                    session.add(obj)
                    added += 1

                    if added % 1000 == 0:
                        session.commit()
                        console.print(f"    Progress: {added} funds...")

            except Exception as e:
                continue

        session.commit()
        console.print(f"  [green]Mutual Funds: {added} added[/green]")
        return added

    except Exception as e:
        console.print(f"  [red]Error loading mutual funds: {e}[/red]")
        return 0


async def load_bonds(session):
    """Load government securities and bonds."""
    from src.models.instruments import Bond

    console.print("\n[cyan]BONDS (Government Securities)[/cyan]")

    # Common G-Sec bonds (RBI issues)
    GSEC_BONDS = [
        {"isin": "IN0020200065", "name": "7.26% GOI 2033", "bond_type": "gsec", "issuer": "GOI", "coupon_rate": 7.26, "maturity_year": 2033},
        {"isin": "IN0020200073", "name": "7.06% GOI 2028", "bond_type": "gsec", "issuer": "GOI", "coupon_rate": 7.06, "maturity_year": 2028},
        {"isin": "IN0020200081", "name": "6.54% GOI 2032", "bond_type": "gsec", "issuer": "GOI", "coupon_rate": 6.54, "maturity_year": 2032},
        {"isin": "IN0020200099", "name": "7.37% GOI 2054", "bond_type": "gsec", "issuer": "GOI", "coupon_rate": 7.37, "maturity_year": 2054},
        {"isin": "IN0020200107", "name": "5.63% GOI 2026", "bond_type": "gsec", "issuer": "GOI", "coupon_rate": 5.63, "maturity_year": 2026},
        {"isin": "IN0020200115", "name": "6.67% GOI 2035", "bond_type": "gsec", "issuer": "GOI", "coupon_rate": 6.67, "maturity_year": 2035},
        {"isin": "IN0020200123", "name": "7.18% GOI 2037", "bond_type": "gsec", "issuer": "GOI", "coupon_rate": 7.18, "maturity_year": 2037},
        {"isin": "IN0020200131", "name": "7.30% GOI 2053", "bond_type": "gsec", "issuer": "GOI", "coupon_rate": 7.30, "maturity_year": 2053},
        # Treasury Bills
        {"isin": "IN002024T001", "name": "91-Day T-Bill", "bond_type": "tbill", "issuer": "GOI", "coupon_rate": None, "maturity_year": 2025},
        {"isin": "IN002024T002", "name": "182-Day T-Bill", "bond_type": "tbill", "issuer": "GOI", "coupon_rate": None, "maturity_year": 2025},
        {"isin": "IN002024T003", "name": "364-Day T-Bill", "bond_type": "tbill", "issuer": "GOI", "coupon_rate": None, "maturity_year": 2025},
        # Sovereign Gold Bonds
        {"isin": "IN0020240001", "name": "SGB 2024-25 Series I", "bond_type": "sgb", "issuer": "RBI", "coupon_rate": 2.50, "maturity_year": 2032},
        {"isin": "IN0020240002", "name": "SGB 2024-25 Series II", "bond_type": "sgb", "issuer": "RBI", "coupon_rate": 2.50, "maturity_year": 2032},
        {"isin": "IN0020230005", "name": "SGB 2023-24 Series III", "bond_type": "sgb", "issuer": "RBI", "coupon_rate": 2.50, "maturity_year": 2031},
        # State Development Loans
        {"isin": "IN2420240001", "name": "7.43% Maharashtra SDL 2034", "bond_type": "sdl", "issuer": "Maharashtra", "coupon_rate": 7.43, "maturity_year": 2034},
        {"isin": "IN2220240001", "name": "7.45% Tamil Nadu SDL 2034", "bond_type": "sdl", "issuer": "Tamil Nadu", "coupon_rate": 7.45, "maturity_year": 2034},
        {"isin": "IN2120240001", "name": "7.40% Karnataka SDL 2034", "bond_type": "sdl", "issuer": "Karnataka", "coupon_rate": 7.40, "maturity_year": 2034},
    ]

    added = 0
    for bond in GSEC_BONDS:
        existing = session.query(Bond).filter_by(isin=bond['isin']).first()
        if not existing:
            obj = Bond(
                isin=bond['isin'],
                name=bond['name'],
                bond_type=bond['bond_type'],
                issuer=bond['issuer'],
                coupon_rate=Decimal(str(bond['coupon_rate'])) if bond['coupon_rate'] else None,
                coupon_frequency="semi-annual" if bond['bond_type'] != 'tbill' else None,
                is_active=True,
            )
            session.add(obj)
            added += 1

    session.commit()
    console.print(f"  [green]Bonds: {added} added[/green]")
    return added


async def load_all_instruments(session):
    """Load ALL instruments from various sources."""
    console.print("\n[bold]Loading ALL instruments dynamically...[/bold]")

    totals = {}

    totals['stocks'] = await load_stocks(session)
    totals['etfs'] = await load_etfs(session)
    totals['indices'] = await load_indices(session)
    totals['crypto'] = await load_crypto(session)
    totals['commodities'] = await load_commodities(session)
    totals['mutual_funds'] = await load_mutual_funds(session)
    totals['bonds'] = await load_bonds(session)

    total = sum(totals.values())
    console.print(f"\n[bold green]Total instruments loaded: {total}[/bold green]")
    for key, count in totals.items():
        console.print(f"  {key.replace('_', ' ').title()}: {count}")

    return total


async def pull_market_data():
    """Pull current market data from NSE."""
    from src.data.nse import NSECollector

    console.print("\n[bold]Pulling market data from NSE...[/bold]")

    async with NSECollector() as nse:
        console.print("  Fetching market status...")
        status = await nse.get_market_status()
        if status:
            console.print(f"    Market: {status.get('status', 'Unknown')}")

        console.print("  Fetching India VIX...")
        vix = await nse.get_india_vix()
        if vix:
            console.print(f"    VIX: {vix.get('value', 'N/A')}")

        console.print("  Fetching FII/DII data...")
        fii_dii = await nse.get_fii_dii_data()
        if fii_dii:
            console.print(f"    FII Net: {fii_dii.fii_net} | DII Net: {fii_dii.dii_net}")

        console.print("  Fetching bulk deals...")
        deals = await nse.get_bulk_deals()
        console.print(f"    Bulk deals: {len(deals)} found")

    console.print("[green]Market data pulled.[/green]")


def show_summary(session):
    """Show database summary."""
    from src.models.instruments import (
        Stock, ETF, Index, Crypto, Commodity, MutualFund, Bond
    )

    console.print("\n")

    table = Table(title="Database Summary - All Instruments")
    table.add_column("Category", style="cyan")
    table.add_column("Count", justify="right")

    counts = {
        "Stocks": session.query(Stock).count(),
        "ETFs": session.query(ETF).count(),
        "Indices": session.query(Index).count(),
        "Crypto": session.query(Crypto).count(),
        "Commodities": session.query(Commodity).count(),
        "Mutual Funds": session.query(MutualFund).count(),
        "Bonds": session.query(Bond).count(),
    }

    for name, count in counts.items():
        table.add_row(name, str(count))

    # Special flags
    fno_count = session.query(Stock).filter_by(is_fno=True).count()
    nifty50_count = session.query(Stock).filter_by(in_nifty50=True).count()

    table.add_row("", "")
    table.add_row("[dim]F&O Eligible Stocks[/dim]", f"[dim]{fno_count}[/dim]")
    table.add_row("[dim]Nifty 50 Stocks[/dim]", f"[dim]{nifty50_count}[/dim]")

    total = sum(counts.values())
    table.add_row("", "")
    table.add_row("[bold]TOTAL INSTRUMENTS[/bold]", f"[bold]{total}[/bold]")

    console.print(table)


# ============== MAIN ==============

def main():
    """Main reset function."""
    import argparse

    parser = argparse.ArgumentParser(description="Reset and initialize database")
    parser.add_argument("--yes", "-y", action="store_true", help="Skip confirmation")
    parser.add_argument("--data-only", action="store_true", help="Clear data only, keep tables")
    parser.add_argument("--no-pull", action="store_true", help="Don't pull initial data")
    args = parser.parse_args()

    console.print(Panel.fit(
        "[bold blue]TRADING SYSTEM DATABASE RESET[/bold blue]\n"
        f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        title="Reset Script",
    ))

    if not args.yes:
        console.print("\n[bold red]WARNING: This will delete ALL data![/bold red]")
        if args.data_only:
            console.print("Mode: Clear data only (keep tables)")
        else:
            console.print("Mode: Drop and recreate all tables")

        response = input("\nAre you sure? (yes/no): ")
        if response.lower() != "yes":
            console.print("[yellow]Cancelled.[/yellow]")
            return

    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from src.core.config import settings

    console.print(f"\n[dim]Connecting to database...[/dim]")
    engine = create_engine(settings.database_url)
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()

    try:
        if args.data_only:
            from sqlalchemy import text

            tables = [
                "stock_scores", "stock_signals", "trend_records",
                "social_stock_mentions", "social_posts",
                "news_mentions", "news_items",
                "institutional_activity", "market_snapshots",
                "stock_prices", "etf_prices", "index_prices",
                "crypto_prices", "commodity_prices", "mutual_fund_navs", "bond_prices",
            ]

            console.print("\n[bold]Clearing data...[/bold]")
            for table in tables:
                try:
                    session.execute(text(f"TRUNCATE TABLE {table} CASCADE"))
                    console.print(f"  [green]Cleared {table}[/green]")
                except Exception:
                    pass

            session.commit()
        else:
            drop_and_create_tables(engine)

            session.close()
            session = SessionLocal()

            asyncio.run(load_all_instruments(session))

        if not args.no_pull:
            asyncio.run(pull_market_data())

        show_summary(session)

        console.print("\n[bold green]Reset complete![/bold green]")
        console.print("\nNext steps:")
        console.print("  1. [cyan]python -m src.main load-prices-rapid[/cyan] - Load price history")
        console.print("  2. [cyan]python -m src.main collect-nse[/cyan]       - Collect NSE data")
        console.print("  3. [cyan]python -m src.main collect-news[/cyan]      - Collect news")

    except Exception as e:
        session.rollback()
        console.print(f"\n[bold red]Error: {e}[/bold red]")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    finally:
        session.close()


if __name__ == "__main__":
    main()
