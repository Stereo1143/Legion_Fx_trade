
import os
import hmac
from pathlib import Path
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from google import genai

app = FastAPI(title="LEGION_FX AI ADVISOR")

BASE_DIR = Path(__file__).resolve().parent

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
WEBHOOK_SECRET = os.getenv("TRADINGVIEW_WEBHOOK_SECRET")

# Temporary market data storage.
# Data is cleared when the service restarts.
latest_market = {}


class MarketData(BaseModel):
    symbol: str = "XAUUSD"
    timeframe: str = "M5"
    price: float = Field(gt=0)
    trend_h1: str = "unknown"
    trend_m15: str = "unknown"
    structure: str = "unknown"
    liquidity: str = "unknown"
    extra: str = ""


class TradingViewData(BaseModel):
    secret: str
    symbol: str
    timeframe: str
    timestamp: str = ""
    open: float = Field(gt=0)
    high: float = Field(gt=0)
    low: float = Field(gt=0)
    close: float = Field(gt=0)
    volume: float = Field(default=0, ge=0)
    trend: str = "unknown"
    structure: str = "unknown"
    liquidity: str = "unknown"
    event: str = "none"


@app.get("/", include_in_schema=False)
def dashboard():
    return FileResponse(BASE_DIR / "static" / "index.html")


@app.get("/health")
def health():
    return {
        "status": "ok",
        "project": "LEGION_FX"
    }


@app.post("/webhook/tradingview")
def tradingview_webhook(data: TradingViewData):

    if not WEBHOOK_SECRET:
        raise HTTPException(
            status_code=503,
            detail="TRADINGVIEW_WEBHOOK_SECRET is not configured"
        )

    if not hmac.compare_digest(data.secret, WEBHOOK_SECRET):
        raise HTTPException(
            status_code=401,
            detail="Invalid webhook authorization"
        )

    if data.timeframe not in ["M5", "M15", "H1"]:
        raise HTTPException(
            status_code=400,
            detail="Unsupported timeframe"
        )

    if data.high < max(data.open, data.close, data.low):
        raise HTTPException(
            status_code=400,
            detail="Invalid candle high"
        )

    if data.low > min(data.open, data.close, data.high):
        raise HTTPException(
            status_code=400,
            detail="Invalid candle low"
        )

    key = f"{data.symbol}_{data.timeframe}"

    latest_market[key] = {
        "symbol": data.symbol,
        "timeframe": data.timeframe,
        "timestamp": data.timestamp,
        "open": data.open,
        "high": data.high,
        "low": data.low,
        "close": data.close,
        "volume": data.volume,
        "trend": data.trend,
        "structure": data.structure,
        "liquidity": data.liquidity,
        "event": data.event,
        "received_at": datetime.now(timezone.utc).isoformat()
    }

    return {
        "status": "received",
        "project": "LEGION_FX",
        "symbol": data.symbol,
        "timeframe": data.timeframe
    }


@app.get("/market/latest")
def get_latest_market():

    return {
        "project": "LEGION_FX",
        "market_data": latest_market
    }


@app.post("/analyze")
def analyze(data: MarketData):

    if not API_KEY:
        raise HTTPException(
            status_code=503,
            detail="GEMINI_API_KEY is not configured"
        )

    client = genai.Client(api_key=API_KEY)

    prompt = f"""
Ты аналитический помощник LEGION_FX.

Проведи образовательный анализ предоставленных данных.
Не выдумывай отсутствующие подтверждения.
Если данных недостаточно, верни WAIT.

Используй понятия:
BOS, MSS, CHoCH, Liquidity Sweep,
FVG, Order Blocks, Premium и Discount.

Инструмент: {data.symbol}
Таймфрейм: {data.timeframe}
Цена: {data.price}
Тренд H1: {data.trend_h1}
Тренд M15: {data.trend_m15}
Структура: {data.structure}
Ликвидность: {data.liquidity}
Дополнительно: {data.extra}

Ответь на русском языке:
РЕШЕНИЕ: BUY / SELL / WAIT
НАПРАВЛЕНИЕ:
ВХОД:
STOP LOSS:
TAKE PROFIT 1:
TAKE PROFIT 2:
ОБОСНОВАНИЕ:
РИСКИ:

Не гарантируй прибыль.
Не придумывай точные уровни без достаточных данных.
"""

    try:
        response = client.models.generate_content(
            model=MODEL,
            contents=prompt
        )

        return {
            "project": "LEGION_FX",
            "analysis": response.text or "WAIT"
        }

    except Exception:
        raise HTTPException(
            status_code=502,
            detail="Gemini analysis request failed. Check Render logs."
        )
