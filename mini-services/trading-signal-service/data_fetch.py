"""
Data fetching module. Fetches live NIFTY data from Angel One SmartAPI.
No simulation - only real market data.
"""

import time
import logging
from datetime import datetime
from typing import List, Dict, Optional, Any

from config import config

logger = logging.getLogger(__name__)

try:
    from angel_one_service import get_angel_one_client
    ANGEL_ONE_AVAILABLE = True
except ImportError:
    ANGEL_ONE_AVAILABLE = False
    logger.warning("Angel One service module not available")


class DataFetcher:
    def __init__(self):
        self.cfg = config.default
        self._candle_history: List[Dict] = []
        self.angel_one_client = None
        self._last_candle_refresh = 0  # Timestamp of last refresh
        self._candle_refresh_interval = 300  # Refresh candles every 5 minutes

        if ANGEL_ONE_AVAILABLE and config.angel_one.ENABLED:
            logger.info("Connecting to Angel One SmartAPI...")
            self.angel_one_client = get_angel_one_client(
                api_key=config.angel_one.API_KEY,
                client_code=config.angel_one.CLIENT_CODE,
                password=config.angel_one.PASSWORD,
                totp_secret=config.angel_one.TOTP_SECRET
            )
            if self.angel_one_client and self.angel_one_client.is_authenticated():
                logger.info("✓ Angel One SmartAPI connected successfully")
                self._load_candles()
            else:
                logger.error("✗ Angel One authentication failed - check credentials")
                self.angel_one_client = None
        else:
            logger.error("Angel One not enabled or credentials missing in .env")

    def _load_candles(self):
        """Load historical candles from Angel One."""
        if self.angel_one_client and self.angel_one_client.is_authenticated():
            candles = self.angel_one_client.get_historical_candles(count=100)
            if candles:
                self._candle_history = candles[-200:]
                logger.info(f"✓ Loaded {len(self._candle_history)} historical candles")
            else:
                logger.warning("Failed to load historical candles")

    def get_live_price(self) -> Dict[str, Any]:
        """Get the current live price from Angel One with OHLCV."""
        if not self.angel_one_client:
            return self._error_price("Not connected to Angel One")

        ltp_data = self.angel_one_client.get_ltp()
        if not ltp_data:
            return self._error_price("LTP fetch failed")

        ltp = ltp_data.get("ltp", 0)
        prev_close = ltp_data.get("close", 0)
        change = round(ltp - prev_close, 2) if prev_close else 0
        change_pct = round((change / prev_close) * 100, 2) if prev_close else 0

        # Also refresh candles periodically
        if len(self._candle_history) == 0:
            self._load_candles()

        return {
            "symbol": self.cfg.DEFAULT_SYMBOL,
            "exchange": self.cfg.DEFAULT_EXCHANGE,
            "price": ltp,
            "open": ltp_data.get("open", ltp),
            "high": ltp_data.get("high", ltp),
            "low": ltp_data.get("low", ltp),
            "change": change,
            "change_percent": change_pct,
            "volume": ltp_data.get("volume", 0),
            "timestamp": ltp_data.get("timestamp", int(time.time())),
            "time": ltp_data.get("time", datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        }

    def _error_price(self, reason: str) -> Dict[str, Any]:
        return {
            "symbol": self.cfg.DEFAULT_SYMBOL,
            "exchange": self.cfg.DEFAULT_EXCHANGE,
            "price": 0,
            "open": 0,
            "high": 0,
            "low": 0,
            "change": 0,
            "change_percent": 0,
            "volume": 0,
            "timestamp": int(time.time()),
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "error": reason,
        }

    def get_historical_candles(self, count: int = 100) -> List[Dict]:
        """Get historical candlestick data. Refreshes from Angel One every 5 min."""
        now = time.time()
        if (self.angel_one_client 
            and self.angel_one_client.is_authenticated()
            and (now - self._last_candle_refresh > self._candle_refresh_interval or not self._candle_history)):
            candles = self.angel_one_client.get_historical_candles(count)
            if candles:
                self._candle_history = candles[-200:]
                self._last_candle_refresh = now
                logger.debug(f"Refreshed {len(self._candle_history)} candles from Angel One")

        return self._candle_history[-count:]

    def get_candles_dataframe(self, count: int = 100):
        """Get candles for strategy analysis (returns list of dicts)."""
        return self.get_historical_candles(count)


data_fetcher = DataFetcher()
