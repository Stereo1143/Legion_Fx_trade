
import os
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path
from pydantic import BaseModel
from google import genai

app = FastAPI(title="LEGION_FX AI ADVISOR")
BASE_DIR = Path(__file__).resolve().parent

@app.get("/", include_in_schema=False)
async def dashboard():
    return FileResponse(BASE_DIR / "static" / "index.html")

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

class MarketData(BaseModel):
    symbol: str = "XAUUSD"
    timeframe: str = "M5"
    price: float
    trend_h1: str = "unknown"
    trend_m15: str = "unknown"
    structure: str = "unknown"
    liquidity: str = "unknown"
    extra: str = ""

@app.get("/")
def home():
    return FileResponse(BASE_DIR / "static" / "index.html")

@app.get("/health")
def health():
    return {"status": "ok"}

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
Анализируй только предоставленные рыночные данные.
Не выдумывай отсутствующие подтверждения.
Если данных недостаточно, верни WAIT.

Инструменты: Smart Money Concepts, BOS, MSS, CHoCH,
ликвидность, FVG, Order Blocks.

Данные:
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

Не гарантируй прибыль. Не придумывай точные уровни,
если предоставленных данных недостаточно.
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
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc))
