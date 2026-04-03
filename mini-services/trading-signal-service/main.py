"""
FastAPI Main Application for the Algo Trading Signal System.

API Endpoints:
  GET /              -> API info
  GET /signal        -> Latest trading signal with indicators
  GET /data          -> Historical candlestick data
  GET /status        -> System health and running status
  GET /history       -> Signal generation history
  GET /alert-stats   -> Telegram alert statistics

Uses Angel One SmartAPI for LIVE market data.
"""

import asyncio
import json
import logging
import time
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from config import config
from data_fetch import data_fetcher
from strategy import strategy_engine
from alert import telegram_alert

# ── LOGGING ──
logging.basicConfig(
    level=config.server.LOG_LEVEL,
    format="%(asctime)s | %(levelname)-8s | %(name)-20s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("main")


# ── JSON ENCODER ──
class NumpyEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, (int, float, bool, str)):
            return obj
        try:
            return float(obj)
        except (TypeError, ValueError):
            return str(obj)


def json_response(data, status_code=200):
    return JSONResponse(
        content=data,
        status_code=status_code,
    )


# ── LIFESPAN ──
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("=" * 50)
    logger.info(f"  {config.APP_NAME} v{config.VERSION}")
    logger.info(f"  Symbol: {config.default.DEFAULT_SYMBOL}")
    logger.info(f"  Strategy: RSI({config.strategy.RSI_PERIOD}) + EMA({config.strategy.EMA_SHORT_PERIOD}/{config.strategy.EMA_LONG_PERIOD})")
    logger.info(f"  Angel One: {'Enabled' if config.angel_one.ENABLED else 'Disabled'}")
    logger.info(f"  Telegram: {'Enabled' if config.telegram.ENABLED else 'Disabled'}")
    logger.info("=" * 50)

    run_analysis()
    logger.info("Initial analysis complete")
    task = asyncio.create_task(analysis_loop())

    yield

    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass


# ── APP ──
app = FastAPI(
    title=config.APP_NAME,
    version=config.VERSION,
    description="Algorithmic Trading Signal System with Angel One SmartAPI",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── STATE ──
start_time = time.time()
latest_signal = None
analysis_count = 0


def run_analysis():
    """Run a single analysis: fetch live data -> calculate indicators -> generate signal."""
    global latest_signal, analysis_count

    try:
        price_data = data_fetcher.get_live_price()
        df = data_fetcher.get_candles_dataframe(count=100)

        if not df or len(df) < config.strategy.MIN_CANDLES:
            logger.warning(f"Not enough candles ({len(df) if df else 0}), skipping analysis")
            return None

        signal = strategy_engine.generate_signal(df)
        signal["live_price"] = price_data
        telegram_alert.send_alert(signal)

        latest_signal = signal
        analysis_count += 1

        logger.info(
            f"Analysis #{analysis_count}: {signal['signal']} @ ₹{signal['price']:.2f} "
            f"| RSI={signal['indicators']['rsi']:.1f} "
            f"| Source: Angel One"
        )
        return signal

    except Exception as e:
        logger.error(f"Analysis error: {e}", exc_info=True)
        return None


async def analysis_loop():
    """Continuous analysis at configured interval."""
    await asyncio.sleep(2)
    logger.info(f"Starting analysis loop (every {config.server.ANALYSIS_INTERVAL}s)")
    while True:
        try:
            # Run blocking I/O in thread pool to avoid blocking event loop
            await asyncio.to_thread(run_analysis)
        except Exception as e:
            logger.error(f"Analysis loop error: {e}")
        await asyncio.sleep(config.server.ANALYSIS_INTERVAL)


# ── ENDPOINTS ──

@app.get("/")
async def root():
    connected = (hasattr(data_fetcher, 'angel_one_client') and
                 data_fetcher.angel_one_client and
                 data_fetcher.angel_one_client.is_authenticated())
    return json_response({
        "name": config.APP_NAME,
        "version": config.VERSION,
        "data_source": "Angel One SmartAPI (LIVE)" if connected else "Disconnected",
        "angel_one_connected": connected,
        "endpoints": ["/signal", "/data", "/status", "/history", "/alert-stats"],
    })


@app.get("/signal")
async def get_signal():
    if latest_signal is None:
        run_analysis()
    if latest_signal is None:
        raise HTTPException(status_code=503, detail="Signal not available - check Angel One connection")
    return json_response(latest_signal)


@app.get("/data")
async def get_data(count: int = 100):
    count = max(10, min(count, 200))
    # Run blocking I/O in thread pool
    candles = await asyncio.to_thread(data_fetcher.get_historical_candles, count)
    closes = [c["close"] for c in candles] if candles else []
    volumes = [c["volume"] for c in candles] if candles else []

    rsi = strategy_engine.calculate_rsi(closes, config.strategy.RSI_PERIOD) if closes else []
    ema_short = strategy_engine.calculate_ema(closes, config.strategy.EMA_SHORT_PERIOD) if closes else []
    ema_long = strategy_engine.calculate_ema(closes, config.strategy.EMA_LONG_PERIOD) if closes else []

    enriched = []
    for i, candle in enumerate(candles):
        c = dict(candle)
        c["rsi"] = round(rsi[i], 2) if i < len(rsi) else None
        c["ema_short"] = round(ema_short[i], 2) if i < len(ema_short) else None
        c["ema_long"] = round(ema_long[i], 2) if i < len(ema_long) else None
        enriched.append(c)

    return json_response({
        "symbol": config.default.DEFAULT_SYMBOL,
        "exchange": config.default.DEFAULT_EXCHANGE,
        "interval": config.default.CANDLE_INTERVAL,
        "count": len(enriched),
        "candles": enriched,
    })


@app.get("/status")
async def get_status():
    uptime_seconds = round(time.time() - start_time, 1)
    hours = int(uptime_seconds // 3600)
    minutes = int((uptime_seconds % 3600) // 60)
    seconds = int(uptime_seconds % 60)

    connected = (hasattr(data_fetcher, 'angel_one_client') and
                 data_fetcher.angel_one_client and
                 data_fetcher.angel_one_client.is_authenticated())

    return json_response({
        "status": "running" if connected else "degraded",
        "uptime": f"{hours}h {minutes}m {seconds}s",
        "uptime_seconds": uptime_seconds,
        "version": config.VERSION,
        "analysis_count": analysis_count,
        "last_signal": latest_signal["signal"] if latest_signal else "N/A",
        "last_price": latest_signal["price"] if latest_signal else None,
        "last_analysis": latest_signal["time"] if latest_signal else None,
        "angel_one_connected": connected,
        "configuration": {
            "symbol": config.default.DEFAULT_SYMBOL,
            "exchange": config.default.DEFAULT_EXCHANGE,
            "rsi_period": config.strategy.RSI_PERIOD,
            "ema_short": config.strategy.EMA_SHORT_PERIOD,
            "ema_long": config.strategy.EMA_LONG_PERIOD,
            "analysis_interval": config.server.ANALYSIS_INTERVAL,
            "angel_one_enabled": config.angel_one.ENABLED,
            "telegram_enabled": config.telegram.ENABLED,
        },
    })


@app.get("/history")
async def get_signal_history():
    history = strategy_engine.get_signal_history()
    return json_response({"total": len(history), "signals": history})


@app.get("/alert-stats")
async def get_alert_stats():
    return json_response(telegram_alert.get_stats())


# ── SERVER ──
if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=config.server.HOST,
        port=config.server.PORT,
        reload=False,
        log_level=config.server.LOG_LEVEL.lower(),
    )
