"""
TradeZee API Server - Serves data to React frontend.
Run: uvicorn api:app --host 127.0.0.1 --port 8000 --reload
"""

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, text, desc, func
from sqlalchemy.orm import sessionmaker

from src.core.config import settings
from src.models import Stock, ETF, Index, Crypto, Commodity, Bond
from src.models.instruments import StockPrice, CryptoPrice, CommodityPrice

app = FastAPI(title="TradeZee API", version="1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

engine = create_engine(settings.database_url)
Session = sessionmaker(bind=engine)


@app.get("/api/stats")
def get_stats():
    db = Session()
    try:
        stats = {
            "stocks": db.query(Stock).count(),
            "etfs": db.query(ETF).count(),
            "indices": db.query(Index).count(),
            "crypto": db.query(Crypto).count(),
            "commodities": db.query(Commodity).count(),
            "bonds": db.query(Bond).count(),
        }
        stats["total_instruments"] = sum(stats.values())
        stats["nifty50_stocks"] = db.query(Stock).filter_by(in_nifty50=True).count()
        stats["fno_stocks"] = db.query(Stock).filter_by(is_fno=True).count()
        return stats
    finally:
        db.close()


@app.get("/api/stocks")
def get_stocks(
    limit: int = Query(50, le=500),
    offset: int = 0,
    nifty50_only: bool = False,
    fno_only: bool = False,
    search: str = None,
    sector: str = None,
):
    db = Session()
    try:
        query = db.query(Stock).filter(Stock.is_active == True)
        if nifty50_only:
            query = query.filter(Stock.in_nifty50 == True)
        if fno_only:
            query = query.filter(Stock.is_fno == True)
        if search:
            query = query.filter(
                (Stock.symbol.ilike(f"%{search}%")) | (Stock.name.ilike(f"%{search}%"))
            )
        if sector:
            query = query.filter(Stock.sector == sector)

        total = query.count()
        stocks = query.order_by(Stock.symbol).offset(offset).limit(limit).all()

        # Get latest prices for these stocks
        stock_ids = [s.id for s in stocks]

        # Subquery to get the latest date for each stock
        latest_date_subq = db.query(
            StockPrice.stock_id,
            func.max(StockPrice.date).label('max_date')
        ).filter(StockPrice.stock_id.in_(stock_ids)).group_by(StockPrice.stock_id).subquery()

        # Get latest prices
        latest_prices = db.query(StockPrice).join(
            latest_date_subq,
            (StockPrice.stock_id == latest_date_subq.c.stock_id) &
            (StockPrice.date == latest_date_subq.c.max_date)
        ).all()

        # Get previous day prices for calculating change
        prev_date_subq = db.query(
            StockPrice.stock_id,
            func.max(StockPrice.date).label('prev_date')
        ).join(
            latest_date_subq,
            StockPrice.stock_id == latest_date_subq.c.stock_id
        ).filter(
            StockPrice.date < latest_date_subq.c.max_date
        ).group_by(StockPrice.stock_id).subquery()

        prev_prices = db.query(StockPrice).join(
            prev_date_subq,
            (StockPrice.stock_id == prev_date_subq.c.stock_id) &
            (StockPrice.date == prev_date_subq.c.prev_date)
        ).all()

        # Create lookup dictionaries
        price_map = {p.stock_id: float(p.close) for p in latest_prices}
        prev_price_map = {p.stock_id: float(p.close) for p in prev_prices}

        data = []
        for s in stocks:
            current_price = price_map.get(s.id)
            prev_price = prev_price_map.get(s.id)
            change_percent = None
            if current_price and prev_price and prev_price > 0:
                change_percent = round(((current_price - prev_price) / prev_price) * 100, 2)

            data.append({
                "id": s.id,
                "symbol": s.symbol,
                "name": s.name,
                "sector": s.sector,
                "industry": s.industry,
                "exchange": s.exchange,
                "is_fno": s.is_fno,
                "in_nifty50": s.in_nifty50,
                "current_price": current_price,
                "change_percent": change_percent,
            })

        return {"total": total, "data": data}
    finally:
        db.close()


@app.get("/api/crypto")
def get_crypto(limit: int = Query(50, le=200), offset: int = 0):
    db = Session()
    try:
        query = db.query(Crypto).filter(Crypto.is_active == True)
        total = query.count()
        cryptos = query.order_by(Crypto.market_cap_rank).offset(offset).limit(limit).all()

        # Get latest prices for these cryptos
        crypto_ids = [c.id for c in cryptos]

        # Subquery to get the latest date for each crypto
        latest_date_subq = db.query(
            CryptoPrice.crypto_id,
            func.max(CryptoPrice.date).label('max_date')
        ).filter(CryptoPrice.crypto_id.in_(crypto_ids)).group_by(CryptoPrice.crypto_id).subquery()

        # Get latest prices
        latest_prices = db.query(CryptoPrice).join(
            latest_date_subq,
            (CryptoPrice.crypto_id == latest_date_subq.c.crypto_id) &
            (CryptoPrice.date == latest_date_subq.c.max_date)
        ).all()

        # Create lookup dictionary
        price_map = {p.crypto_id: {
            "price_usd": float(p.price_usd) if p.price_usd else None,
            "price_inr": float(p.price_inr) if p.price_inr else None,
            "change_24h": float(p.change_24h) if p.change_24h else None,
            "market_cap": float(p.market_cap) if p.market_cap else None,
        } for p in latest_prices}

        data = []
        for c in cryptos:
            price_data = price_map.get(c.id, {})
            data.append({
                "id": c.id,
                "symbol": c.symbol,
                "name": c.name,
                "rank": c.market_cap_rank,
                "current_price": price_data.get("price_usd"),
                "price_inr": price_data.get("price_inr"),
                "change_24h": price_data.get("change_24h"),
                "market_cap": price_data.get("market_cap"),
            })

        return {"total": total, "data": data}
    finally:
        db.close()


@app.get("/api/commodities")
def get_commodities():
    db = Session()
    try:
        commodities = db.query(Commodity).filter(Commodity.is_active == True).all()

        # Get latest prices for these commodities
        commodity_ids = [c.id for c in commodities]

        # Subquery to get the latest date for each commodity
        latest_date_subq = db.query(
            CommodityPrice.commodity_id,
            func.max(CommodityPrice.date).label('max_date')
        ).filter(CommodityPrice.commodity_id.in_(commodity_ids)).group_by(CommodityPrice.commodity_id).subquery()

        # Get latest prices
        latest_prices = db.query(CommodityPrice).join(
            latest_date_subq,
            (CommodityPrice.commodity_id == latest_date_subq.c.commodity_id) &
            (CommodityPrice.date == latest_date_subq.c.max_date)
        ).all()

        # Get previous day prices for calculating change
        prev_date_subq = db.query(
            CommodityPrice.commodity_id,
            func.max(CommodityPrice.date).label('prev_date')
        ).join(
            latest_date_subq,
            CommodityPrice.commodity_id == latest_date_subq.c.commodity_id
        ).filter(
            CommodityPrice.date < latest_date_subq.c.max_date
        ).group_by(CommodityPrice.commodity_id).subquery()

        prev_prices = db.query(CommodityPrice).join(
            prev_date_subq,
            (CommodityPrice.commodity_id == prev_date_subq.c.commodity_id) &
            (CommodityPrice.date == prev_date_subq.c.prev_date)
        ).all()

        # Create lookup dictionaries
        price_map = {p.commodity_id: float(p.close) for p in latest_prices}
        prev_price_map = {p.commodity_id: float(p.close) for p in prev_prices}

        data = []
        for c in commodities:
            current_price = price_map.get(c.id)
            prev_price = prev_price_map.get(c.id)
            change_percent = None
            if current_price and prev_price and prev_price > 0:
                change_percent = round(((current_price - prev_price) / prev_price) * 100, 2)

            data.append({
                "id": c.id,
                "symbol": c.symbol,
                "name": c.name,
                "category": c.category,
                "unit": c.unit,
                "exchange": c.exchange,
                "current_price": current_price,
                "change_percent": change_percent,
            })

        return {"total": len(commodities), "data": data}
    finally:
        db.close()


@app.get("/api/bonds")
def get_bonds():
    db = Session()
    try:
        data = db.query(Bond).filter(Bond.is_active == True).all()
        return {
            "total": len(data),
            "data": [
                {"id": b.id, "isin": b.isin, "name": b.name, "bond_type": b.bond_type, "issuer": b.issuer, "coupon_rate": float(b.coupon_rate) if b.coupon_rate else None}
                for b in data
            ],
        }
    finally:
        db.close()


@app.get("/api/sectors")
def get_sectors():
    db = Session()
    try:
        result = db.execute(text("SELECT sector, COUNT(*) as count FROM stocks WHERE is_active = true AND sector IS NOT NULL GROUP BY sector ORDER BY count DESC"))
        return {"sectors": [{"name": row[0], "count": row[1]} for row in result]}
    finally:
        db.close()
