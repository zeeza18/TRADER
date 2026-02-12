"""
Agentic Trader - Main Entry Point

Run with: python -m src.main [command]
Or: trader [command] (after pip install -e .)
"""

import asyncio
from datetime import datetime
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

from src.core.config import settings
from src.core.logging import get_logger, setup_logging
from src.core.scheduler import trading_scheduler, IST

# Initialize
setup_logging()
logger = get_logger(__name__)
console = Console()
app = typer.Typer(
    name="trader",
    help="Agentic Trader - AI-powered autonomous trading system",
    add_completion=False,
)


@app.command()
def run(
    paper: bool = typer.Option(True, "--paper/--live", help="Paper trading mode"),
    symbols: Optional[str] = typer.Option(None, "--symbols", "-s", help="Comma-separated symbols"),
):
    """Run the trading system."""
    console.print(Panel.fit(
        "[bold blue]AGENTIC TRADER[/bold blue]\n"
        f"Mode: {'[yellow]Paper Trading[/yellow]' if paper else '[red]LIVE TRADING[/red]'}\n"
        f"Time: {datetime.now(IST).strftime('%Y-%m-%d %H:%M:%S')} IST",
        title="Starting",
    ))

    if not paper and settings.paper_trading:
        console.print("[yellow]Warning: Live trading requested but PAPER_TRADING=true in .env[/yellow]")

    asyncio.run(_run_trading_loop(paper, symbols))


async def _run_trading_loop(paper: bool, symbols: Optional[str]):
    """Main trading loop."""
    from src.data.market import MarketDataCollector
    from src.data.news import NewsCollector
    from src.analysis.technical import TechnicalAnalyzer
    from src.agents.openai_agent import NewsAnalystAgent, TechnicalAgent
    from src.agents.coordinator import MetaCoordinator
    from src.strategies.news_momentum import NewsMomentumStrategy
    from src.risk.manager import RiskManager
    from src.execution.paper import PaperTrader

    # Initialize components
    market_data = MarketDataCollector()
    news_collector = NewsCollector()
    technical_analyzer = TechnicalAnalyzer()
    news_agent = NewsAnalystAgent()
    tech_agent = TechnicalAgent()
    coordinator = MetaCoordinator()
    strategy = NewsMomentumStrategy()
    risk_manager = RiskManager()
    paper_trader = PaperTrader() if paper else None

    # Default symbols
    if symbols:
        watch_list = [s.strip().upper() for s in symbols.split(",")]
    else:
        watch_list = ["RELIANCE", "TCS", "INFY", "HDFCBANK", "ICICIBANK"]

    console.print(f"\n[cyan]Watching:[/cyan] {', '.join(watch_list)}")

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Analyzing markets...", total=None)

        for symbol in watch_list:
            progress.update(task, description=f"Analyzing {symbol}...")

            try:
                # 1. Fetch market data
                df = await market_data.get_stock_data(symbol, period="3mo")
                if df.empty:
                    console.print(f"[yellow]No data for {symbol}[/yellow]")
                    continue

                stock_info = await market_data.get_realtime_price(symbol)

                # 2. Calculate technical indicators
                indicators = technical_analyzer.calculate_all_indicators(df)

                # 3. Fetch news (async context manager)
                async with news_collector:
                    news = await news_collector.search_stock_news(
                        symbol, stock_info.get("name", "")
                    )

                # 4. Run AI agents
                context = {
                    "stock": {
                        "symbol": symbol,
                        "name": stock_info.get("name"),
                        "sector": stock_info.get("sector"),
                        "current_price": stock_info.get("current_price"),
                    },
                    "news": [{"title": n.title, "summary": n.summary, "source": n.source} for n in news[:5]],
                    "technical_indicators": indicators,
                    "price_data": df.tail(10).to_dict("records"),
                }

                news_response = await news_agent.analyze(context)
                tech_response = await tech_agent.analyze(context)

                # 5. Coordinator makes final decision
                portfolio = paper_trader.get_portfolio_summary() if paper_trader else {}
                final_decision = await coordinator.synthesize(
                    stock=context["stock"],
                    news_response=news_response,
                    technical_response=tech_response,
                    visual_response=None,
                    risk_response=None,
                    portfolio=portfolio,
                    strategy="news_momentum",
                )

                # 6. Display results
                _display_analysis(symbol, stock_info, indicators, final_decision)

                # 7. Execute if actionable
                if final_decision.signal == "buy" and final_decision.confidence >= 75:
                    trade_params = final_decision.data.get("trade_params", {})
                    if trade_params and paper_trader:
                        risk_result = risk_manager.assess_trade(
                            symbol=symbol,
                            entry_price=trade_params.get("entry_price", stock_info["current_price"]),
                            stop_loss=trade_params.get("stop_loss", stock_info["current_price"] * 0.95),
                            target_price=trade_params.get("target_1", stock_info["current_price"] * 1.15),
                            sector=stock_info.get("sector", "Unknown"),
                            portfolio=portfolio,
                        )

                        if risk_result.approved:
                            result = paper_trader.buy(
                                symbol=symbol,
                                quantity=risk_result.position_size,
                                price=float(stock_info["current_price"]),
                                stop_loss=float(risk_result.stop_loss_price),
                                strategy="news_momentum",
                            )
                            if result["success"]:
                                console.print(f"[green]Bought {result['quantity']} {symbol}[/green]")
                        else:
                            console.print(f"[yellow]Risk rejected: {risk_result.concerns}[/yellow]")

            except Exception as e:
                console.print(f"[red]Error analyzing {symbol}: {e}[/red]")
                logger.exception(f"Error analyzing {symbol}")

    # Show portfolio summary
    if paper_trader:
        _display_portfolio(paper_trader.get_portfolio_summary())


def _display_analysis(symbol: str, info: dict, indicators: dict, decision):
    """Display analysis results in a nice format."""
    table = Table(title=f"\n{symbol} Analysis", show_header=True)
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="white")

    # Price info
    price = info.get("current_price", "N/A")
    prev_close = info.get("previous_close", price)
    change = ((price - prev_close) / prev_close * 100) if prev_close else 0

    table.add_row("Price", f"Rs.{price:,.2f}" if price else "N/A")
    table.add_row("Change", f"{change:+.2f}%" if change else "N/A")
    table.add_row("RSI", f"{indicators.get('rsi', 'N/A'):.1f}" if indicators.get('rsi') else "N/A")
    table.add_row("MACD", "Bullish" if indicators.get('macd_bullish') else "Bearish")

    # Decision
    signal_color = {"buy": "green", "sell": "red", "hold": "yellow", "watch": "blue"}.get(decision.signal, "white")
    table.add_row("Signal", f"[{signal_color}]{decision.signal.upper()}[/{signal_color}]")
    table.add_row("Conviction", f"{decision.confidence}%")

    console.print(table)

    if decision.reasoning:
        console.print(f"[dim]Reasoning: {decision.reasoning[:200]}...[/dim]\n")


def _display_portfolio(summary: dict):
    """Display portfolio summary."""
    console.print(Panel.fit(
        f"[bold]Portfolio Summary[/bold]\n\n"
        f"Cash: Rs.{summary['cash']:,.2f}\n"
        f"Positions: Rs.{summary['positions_value']:,.2f}\n"
        f"Total: Rs.{summary['total_value']:,.2f}\n"
        f"P&L: Rs.{summary['total_pnl']:,.2f} ({summary['total_pnl_pct']:+.2f}%)\n"
        f"Open Positions: {summary['position_count']}",
        title="Portfolio",
        border_style="green" if summary['total_pnl'] >= 0 else "red",
    ))


@app.command()
def analyze(
    symbol: str = typer.Argument(..., help="Stock symbol to analyze"),
):
    """Analyze a single stock."""
    console.print(f"\n[bold]Analyzing {symbol.upper()}...[/bold]\n")
    asyncio.run(_analyze_single(symbol.upper()))


async def _analyze_single(symbol: str):
    """Analyze a single stock."""
    from src.data.market import MarketDataCollector
    from src.analysis.technical import TechnicalAnalyzer

    market_data = MarketDataCollector()
    analyzer = TechnicalAnalyzer()

    # Fetch data
    info = await market_data.get_realtime_price(symbol)
    df = await market_data.get_stock_data(symbol, period="3mo")

    if df.empty:
        console.print(f"[red]No data found for {symbol}[/red]")
        return

    # Calculate indicators
    indicators = analyzer.calculate_all_indicators(df)
    signal = analyzer.get_signal_from_indicators(indicators)

    # Display
    table = Table(title=f"{symbol} - {info.get('name', 'Unknown')}")
    table.add_column("Indicator", style="cyan")
    table.add_column("Value")
    table.add_column("Signal")

    for key, value in indicators.items():
        if key not in ["error", "current_price", "current_volume"]:
            table.add_row(key, str(value)[:20] if value else "N/A", "")

    console.print(table)
    console.print(f"\n[bold]Signal:[/bold] {signal['signal'].upper()} (Score: {signal['score']})")
    console.print(f"[dim]{signal['reasoning']}[/dim]")


@app.command()
def portfolio():
    """Show paper trading portfolio."""
    from src.execution.paper import PaperTrader

    trader = PaperTrader()
    summary = trader.get_portfolio_summary()
    _display_portfolio(summary)

    if summary["positions"]:
        table = Table(title="Open Positions")
        table.add_column("Symbol")
        table.add_column("Qty")
        table.add_column("Entry")
        table.add_column("Current")
        table.add_column("P&L")
        table.add_column("P&L %")

        for pos in summary["positions"]:
            pnl_color = "green" if pos["unrealized_pnl"] >= 0 else "red"
            table.add_row(
                pos["symbol"],
                str(pos["quantity"]),
                f"Rs.{pos['entry_price']:,.2f}",
                f"Rs.{pos['current_price']:,.2f}",
                f"[{pnl_color}]Rs.{pos['unrealized_pnl']:,.2f}[/{pnl_color}]",
                f"[{pnl_color}]{pos['unrealized_pnl_pct']:+.2f}%[/{pnl_color}]",
            )

        console.print(table)


@app.command()
def news(
    symbol: str = typer.Argument(..., help="Stock symbol"),
    limit: int = typer.Option(10, "--limit", "-l", help="Number of articles"),
):
    """Fetch news for a stock."""
    asyncio.run(_fetch_news(symbol.upper(), limit))


async def _fetch_news(symbol: str, limit: int):
    """Fetch and display news."""
    from src.data.news import NewsCollector

    async with NewsCollector() as collector:
        articles = await collector.search_stock_news(symbol)

    console.print(f"\n[bold]News for {symbol}[/bold]\n")

    for i, article in enumerate(articles[:limit], 1):
        console.print(f"[cyan]{i}.[/cyan] {article.title}")
        console.print(f"   [dim]{article.source} | {article.published_at}[/dim]")
        if article.summary:
            console.print(f"   {article.summary[:150]}...")
        console.print()


@app.command()
def config():
    """Show current configuration."""
    table = Table(title="Configuration")
    table.add_column("Setting", style="cyan")
    table.add_column("Value")

    table.add_row("Environment", settings.app_env)
    table.add_row("Paper Trading", str(settings.paper_trading))
    table.add_row("Initial Capital", f"Rs.{settings.initial_capital:,.0f}")
    table.add_row("Max Risk/Trade", f"{settings.max_risk_per_trade_pct * 100}%")
    table.add_row("Max Position", f"{settings.max_position_pct * 100}%")
    table.add_row("Max Positions", str(settings.max_positions))
    table.add_row("OpenAI Key", "Set" if settings.openai_api_key.get_secret_value() else "Not set")
    table.add_row("Gemini Key", "Set" if settings.gemini_api_key.get_secret_value() else "Not set")

    console.print(table)


@app.command()
def test():
    """Run a quick system test."""
    console.print("\n[bold]Running system tests...[/bold]\n")

    tests = [
        ("Config loads", lambda: settings.app_env is not None),
        ("OpenAI API key", lambda: bool(settings.openai_api_key.get_secret_value())),
        ("Gemini API key", lambda: bool(settings.gemini_api_key.get_secret_value())),
    ]

    # Test imports
    try:
        from src.data.market import MarketDataCollector
        tests.append(("Market data module", lambda: True))
    except ImportError as e:
        tests.append(("Market data module", lambda: False))

    try:
        from src.agents.openai_agent import NewsAnalystAgent
        tests.append(("AI agents module", lambda: True))
    except ImportError as e:
        tests.append(("AI agents module", lambda: False))

    try:
        import pandas
        import numpy
        tests.append(("Data libraries", lambda: True))
    except ImportError:
        tests.append(("Data libraries", lambda: False))

    # Run tests
    passed = 0
    for name, test_fn in tests:
        try:
            result = test_fn()
            status = "[green]PASS[/green]" if result else "[red]FAIL[/red]"
            if result:
                passed += 1
        except Exception as e:
            status = f"[red]ERROR: {e}[/red]"

        console.print(f"  {status} {name}")

    console.print(f"\n[bold]Results: {passed}/{len(tests)} tests passed[/bold]")


# ============== DATA COMMANDS ==============

@app.command()
def db_stats():
    """Show database statistics."""
    from src.services.stock_service import StockService

    svc = StockService()
    stats = svc.get_data_stats()

    console.print("\n[bold]Database Statistics[/bold]\n")
    console.print(f"  Stocks in DB: {stats['stocks']}")
    console.print(f"  Stocks with price data: {stats['stocks_with_data']}")
    console.print(f"  Total price records: {stats['price_records']:,}")
    if stats['date_range']['from']:
        console.print(f"  Date range: {stats['date_range']['from']} to {stats['date_range']['to']}")
    else:
        console.print("  Date range: No data yet")


@app.command()
def load_stocks():
    """Populate stocks table with Nifty 50 stocks."""
    from src.services.stock_service import StockService

    console.print("\n[bold]Loading Nifty 50 stocks...[/bold]")
    svc = StockService()
    result = svc.populate_stocks()

    if result["success"]:
        console.print(f"[green]Done! Added: {result['added']}, Updated: {result['updated']}[/green]")
    else:
        console.print(f"[red]Error: {result['error']}[/red]")


@app.command()
def load_prices(
    symbol: str = typer.Option(None, "--symbol", "-s", help="Single symbol to load"),
    period: str = typer.Option("2y", "--period", "-p", help="Period: 1mo, 3mo, 6mo, 1y, 2y"),
    delay: float = typer.Option(2.0, "--delay", "-d", help="Delay between requests (seconds)"),
):
    """Load historical prices from Yahoo Finance."""
    from src.services.stock_service import StockService

    svc = StockService()

    if symbol:
        console.print(f"\n[bold]Loading prices for {symbol}...[/bold]")
        df = svc.fetch_historical_prices(symbol, period=period)
        if not df.empty:
            result = svc.store_price_history(symbol, df)
            if result["success"]:
                console.print(f"[green]Stored {result['rows']} price records[/green]")
            else:
                console.print(f"[red]Error: {result['error']}[/red]")
        else:
            console.print("[red]No data returned (Yahoo Finance may be rate limiting)[/red]")
    else:
        console.print(f"\n[bold]Loading prices for ALL stocks (period={period}, delay={delay}s)...[/bold]")
        console.print("[yellow]This will take a while. Press Ctrl+C to cancel.[/yellow]\n")

        result = svc.load_all_historical(period=period, delay=delay)

        console.print(f"\n[bold]Results:[/bold]")
        console.print(f"  Total: {result['total']}")
        console.print(f"  [green]Success: {result['success']}[/green]")
        console.print(f"  [red]Failed: {result['failed']}[/red]")

        if result['errors']:
            console.print("\n[yellow]Errors:[/yellow]")
            for err in result['errors'][:10]:
                console.print(f"  - {err}")


@app.command()
def list_stocks():
    """List all stocks in database."""
    from src.services.stock_service import StockService

    svc = StockService()
    stocks = svc.get_all_stocks()

    table = Table(title=f"Stocks ({len(stocks)} total)")
    table.add_column("Symbol", style="cyan")
    table.add_column("Name")
    table.add_column("Sector")
    table.add_column("Price", justify="right")

    for s in stocks:
        price = f"Rs.{s['current_price']:,.2f}" if s['current_price'] else "-"
        table.add_row(s['symbol'], s['name'][:30], s['sector'], price)

    console.print(table)


@app.command()
def signup(
    name: str = typer.Option(..., prompt=True),
    email: str = typer.Option(..., prompt=True),
    phone: str = typer.Option(..., prompt=True),
    username: str = typer.Option(..., prompt=True),
    password: str = typer.Option(..., prompt=True, hide_input=True),
    invite_code: str = typer.Option(..., prompt="Invite Code"),
):
    """Create a new user account (requires invite code)."""
    from src.services.auth import AuthService

    auth = AuthService()
    result = auth.signup(name, email, phone, username, password, invite_code)

    if result["success"]:
        console.print(f"\n[green]Account created successfully![/green]")
        console.print(f"Username: {result['username']}")
        console.print(f"User ID: {result['user_id']}")
    else:
        console.print(f"\n[red]Error: {result['error']}[/red]")


@app.command()
def login(
    username: str = typer.Argument(..., help="Username or email"),
    password: str = typer.Option(..., prompt=True, hide_input=True),
):
    """Login and get JWT token."""
    import warnings
    warnings.filterwarnings('ignore')

    from src.services.auth import AuthService

    auth = AuthService()
    result = auth.login(username, password)

    if result["success"]:
        console.print(f"\n[green]Login successful![/green]")
        console.print(f"User: {result['user']['username']}")
        console.print(f"Token: {result['token'][:50]}...")
        console.print(f"Expires: {result['expires_at']}")
    else:
        console.print(f"\n[red]Error: {result['error']}[/red]")


# ============== DATA COLLECTION COMMANDS ==============

@app.command()
def collect_news():
    """Collect news from all RSS sources."""
    from src.services.data_collector import DataCollector

    console.print("\n[bold]Collecting news from RSS feeds...[/bold]")
    dc = DataCollector()
    result = asyncio.run(dc.collect_news())

    if result["success"]:
        console.print(f"[green]Done! Saved: {result['saved']}, Skipped: {result['skipped']}[/green]")
    else:
        console.print(f"[red]Error: {result['error']}[/red]")


@app.command()
def collect_nse():
    """Collect NSE data (FII/DII, bulk deals)."""
    from src.services.data_collector import DataCollector

    console.print("\n[bold]Collecting NSE data...[/bold]")
    dc = DataCollector()

    # FII/DII
    console.print("  Fetching FII/DII activity...")
    result = asyncio.run(dc.collect_fii_dii())
    if result["success"]:
        console.print(f"  [green]FII/DII: FII Net={result['fii_net']}, DII Net={result['dii_net']}[/green]")
    else:
        console.print(f"  [red]FII/DII Error: {result.get('error', 'Unknown')}[/red]")

    # Bulk deals
    console.print("  Fetching bulk deals...")
    result = asyncio.run(dc.collect_bulk_deals())
    if result["success"]:
        console.print(f"  [green]Bulk deals saved: {result['saved']}[/green]")
    else:
        console.print(f"  [red]Bulk deals Error: {result.get('error', 'Unknown')}[/red]")


@app.command()
def collect_reddit():
    """Collect posts from Indian stock subreddits."""
    from src.services.data_collector import DataCollector

    console.print("\n[bold]Collecting Reddit posts...[/bold]")
    console.print("[yellow]Note: Requires REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET in .env[/yellow]\n")

    dc = DataCollector()
    result = dc.collect_reddit()

    if result["success"]:
        console.print(f"[green]Done! Saved: {result['saved']}, Total fetched: {result['total_fetched']}[/green]")
    else:
        console.print(f"[red]Error: {result['error']}[/red]")


@app.command()
def load_prices_rapid(
    symbol: str = typer.Option(None, "--symbol", "-s", help="Single symbol to load"),
    period: str = typer.Option("1y", "--period", "-p", help="Period: 1mo, 3mo, 6mo, 1y, 2y"),
):
    """Load prices using RapidAPI (requires RAPIDAPI_KEY in .env)."""

    if not settings.rapidapi_key:
        console.print("[red]Error: RAPIDAPI_KEY not set in .env[/red]")
        console.print("\nTo get a key:")
        console.print("  1. Go to https://rapidapi.com/sparior/api/yahoo-finance15")
        console.print("  2. Subscribe to Basic plan ($10/month)")
        console.print("  3. Copy your API key")
        console.print("  4. Add to .env: RAPIDAPI_KEY=your_key_here")
        return

    asyncio.run(_load_prices_rapid(symbol, period))


async def _load_prices_rapid(symbol: str, period: str):
    """Load prices from RapidAPI."""
    from src.data.rapidapi import YahooFinanceAPI
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from src.models.instruments import Instrument, InstrumentPrice
    from decimal import Decimal

    engine = create_engine(settings.database_url)
    Session = sessionmaker(bind=engine)
    db = Session()

    try:
        async with YahooFinanceAPI() as api:
            if symbol:
                # Single stock
                symbols = [symbol.upper()]
            else:
                # All Nifty 50 stocks
                stocks = db.query(Instrument).filter(
                    Instrument.in_nifty50 == True
                ).all()
                symbols = [s.symbol for s in stocks]

            console.print(f"\n[bold]Loading prices for {len(symbols)} stocks (RapidAPI)...[/bold]")

            success = 0
            failed = 0

            for sym in symbols:
                console.print(f"  Fetching {sym}...", end=" ")

                prices = await api.get_historical_prices(sym, range_period=period)

                if prices:
                    # Get instrument ID
                    inst = db.query(Instrument).filter(Instrument.symbol == sym).first()
                    if not inst:
                        console.print("[yellow]not in DB[/yellow]")
                        continue

                    # Store prices
                    for p in prices:
                        existing = db.query(InstrumentPrice).filter(
                            InstrumentPrice.instrument_id == inst.id,
                            InstrumentPrice.date == p.date,
                        ).first()

                        if not existing:
                            db.add(InstrumentPrice(
                                instrument_id=inst.id,
                                date=p.date,
                                open=p.open,
                                high=p.high,
                                low=p.low,
                                close=p.close,
                                volume=p.volume,
                            ))

                    db.commit()
                    console.print(f"[green]{len(prices)} records[/green]")
                    success += 1
                else:
                    console.print("[red]failed[/red]")
                    failed += 1

                await asyncio.sleep(0.3)  # Rate limit

            console.print(f"\n[bold]Results: {success} success, {failed} failed[/bold]")

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
    finally:
        db.close()


@app.command()
def collect_reddit_rapid():
    """Collect Reddit posts using RapidAPI."""

    if not settings.rapidapi_key:
        console.print("[red]Error: RAPIDAPI_KEY not set in .env[/red]")
        console.print("\nTo get a key:")
        console.print("  1. Go to https://rapidapi.com/socialminer/api/reddit34")
        console.print("  2. Subscribe to a plan")
        console.print("  3. Copy your API key")
        console.print("  4. Add to .env: RAPIDAPI_KEY=your_key_here")
        return

    asyncio.run(_collect_reddit_rapid())


async def _collect_reddit_rapid():
    """Collect Reddit posts from RapidAPI."""
    from src.data.rapidapi import RedditAPI
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from src.models.instruments import SocialPost

    engine = create_engine(settings.database_url)
    Session = sessionmaker(bind=engine)
    db = Session()

    try:
        async with RedditAPI() as api:
            console.print("\n[bold]Collecting Reddit posts (RapidAPI)...[/bold]")

            posts = await api.fetch_all_subreddits(limit_per_sub=25)

            saved = 0
            for post in posts:
                existing = db.query(SocialPost).filter(
                    SocialPost.post_id == post.post_id
                ).first()

                if not existing:
                    db.add(SocialPost(
                        platform="reddit",
                        post_id=post.post_id,
                        subreddit=post.subreddit,
                        title=post.title,
                        content=post.content[:5000] if post.content else None,
                        author=post.author,
                        url=post.url,
                        score=post.score,
                        comments=post.num_comments,
                        posted_at=post.created_at,
                    ))
                    saved += 1

            db.commit()
            console.print(f"[green]Done! Saved: {saved}, Total fetched: {len(posts)}[/green]")

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
    finally:
        db.close()


@app.command()
def data_stats():
    """Show data collection statistics."""
    from src.services.data_collector import DataCollector

    dc = DataCollector()
    stats = dc.get_collection_stats()

    console.print("\n[bold]Data Collection Statistics[/bold]\n")

    table = Table()
    table.add_column("Source", style="cyan")
    table.add_column("Count")
    table.add_column("Details")

    table.add_row(
        "News",
        str(stats["news"]["total"]),
        f"Today: {stats['news']['today']}"
    )
    table.add_row(
        "FII/DII",
        str(stats["fii_dii"]["total_days"]),
        f"Latest: {stats['fii_dii']['latest_date'] or 'N/A'}"
    )
    table.add_row(
        "Bulk Deals",
        str(stats["bulk_deals"]["total"]),
        ""
    )
    table.add_row(
        "Social",
        str(stats["social"]["total"]),
        ""
    )
    table.add_row(
        "Trends",
        str(stats["trends"]["total"]),
        ""
    )

    console.print(table)


# ============== RESET COMMAND ==============

@app.command()
def reset(
    data_only: bool = typer.Option(False, "--data-only", help="Only clear data, keep tables"),
    confirm: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation"),
):
    """Reset the database (clear all data or recreate tables)."""
    from sqlalchemy import create_engine, text
    from src.models import Base

    if not confirm:
        console.print("\n[bold red]WARNING: This will delete all data![/bold red]")
        if data_only:
            console.print("Mode: Clear all data (keep tables)")
        else:
            console.print("Mode: Drop and recreate all tables")

        response = typer.confirm("\nAre you sure you want to continue?")
        if not response:
            console.print("[yellow]Cancelled.[/yellow]")
            return

    engine = create_engine(settings.database_url)

    if data_only:
        # Clear all data but keep tables
        console.print("\n[bold]Clearing all data...[/bold]")

        tables = [
            "trend_data",
            "social_mentions",
            "bulk_deals",
            "fii_dii_activity",
            "news_articles",
            "signals",
            "watchlists",
            "trades",
            "positions",
            "portfolios",
            "price_history",
            "stock_scores",
            "sessions",
        ]

        with engine.connect() as conn:
            for table in tables:
                try:
                    conn.execute(text(f"TRUNCATE TABLE {table} CASCADE"))
                    console.print(f"  [green]Cleared {table}[/green]")
                except Exception as e:
                    console.print(f"  [yellow]Skip {table}: {e}[/yellow]")
            conn.commit()

        console.print("\n[green]Data cleared successfully![/green]")
        console.print("[yellow]Note: stocks and users tables preserved.[/yellow]")
    else:
        # Drop and recreate all tables
        console.print("\n[bold]Dropping all tables...[/bold]")
        Base.metadata.drop_all(engine)
        console.print("[yellow]Tables dropped.[/yellow]")

        console.print("[bold]Creating tables...[/bold]")
        Base.metadata.create_all(engine)
        console.print("[green]Tables created.[/green]")

        console.print("\n[green]Database reset complete![/green]")
        console.print("[yellow]Run 'trader load-stocks' to re-populate stocks.[/yellow]")


@app.command()
def init_db():
    """Initialize database tables (safe - won't drop existing)."""
    from sqlalchemy import create_engine
    from src.models import Base

    console.print("\n[bold]Initializing database...[/bold]")

    engine = create_engine(settings.database_url)
    Base.metadata.create_all(engine)

    console.print("[green]Database initialized![/green]")


if __name__ == "__main__":
    app()
