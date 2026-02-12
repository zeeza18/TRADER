# 🚀 Agentic Trader

AI-powered autonomous trading system for the Indian stock market.

## Features

- **Multi-Agent AI System**: OpenAI GPT-4 + Google Gemini working together
- **News Analysis**: Real-time news scraping and sentiment analysis
- **Technical Analysis**: TA-Lib indicators with AI interpretation
- **Risk Management**: Position sizing, stop-losses, circuit breakers
- **Paper Trading**: Test strategies without real money
- **Single Command**: Run everything with `python -m src.main run`

## Quick Start

```bash
# 1. Clone and enter directory
cd TRADING

# 2. Run setup
python scripts/setup.py

# 3. Add your API keys to .env
# OPENAI_API_KEY=sk-...
# GEMINI_API_KEY=...

# 4. Test the system
python -m src.main test

# 5. Run paper trading
python -m src.main run --paper
```

## Commands

```bash
# Run trading system (paper mode)
python -m src.main run --paper

# Analyze a single stock
python -m src.main analyze RELIANCE

# View portfolio
python -m src.main portfolio

# Fetch news for a stock
python -m src.main news TCS --limit 10

# Show configuration
python -m src.main config

# Run system tests
python -m src.main test
```

## Project Structure

```
TRADING/
├── src/
│   ├── main.py              # CLI entry point
│   ├── core/                # Config, logging, database, scheduler
│   ├── agents/              # AI agents (OpenAI, Gemini, Coordinator)
│   ├── data/                # Market data, news, Reddit collectors
│   ├── analysis/            # Technical & sentiment analysis
│   ├── strategies/          # Trading strategies
│   ├── risk/                # Risk management
│   ├── execution/           # Broker integration, paper trading
│   ├── models/              # Database models
│   └── utils/               # Helper functions
├── tests/                   # Unit and integration tests
├── scripts/                 # Setup and utility scripts
├── alembic/                 # Database migrations
├── .env.example             # Environment template
├── pyproject.toml           # Dependencies and config
└── README.md
```

## Configuration

Copy `.env.example` to `.env` and configure:

```env
# Required
OPENAI_API_KEY=sk-your-key
GEMINI_API_KEY=your-key

# Trading Settings
INITIAL_CAPITAL=500000
PAPER_TRADING=true
MAX_RISK_PER_TRADE_PCT=0.02
MAX_POSITION_PCT=0.15
```

## Strategies

1. **News Momentum** (40% allocation) - Ride news-driven trends
2. **Institutional Following** - Follow FII/DII flows
3. **Sector Rotation** - Catch sector momentum
4. **Earnings Surprise** - Pre-earnings positioning
5. **Contrarian Value** - Buy quality at discount

## Risk Management

- 2% max risk per trade
- 15% max position size
- 7 max concurrent positions
- 30% max sector concentration
- Daily/weekly circuit breakers

## Development

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest tests/ -v

# Lint code
ruff check src/

# Type check
mypy src/
```

## License

MIT
