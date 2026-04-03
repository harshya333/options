"""
Angel One SmartAPI integration module.
Handles authentication and market data fetching from Angel One.
"""

import logging
import time
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List

import pyotp
from SmartApi import SmartConnect

logger = logging.getLogger(__name__)


class AngelOneAPI:
    def __init__(self, api_key: str, client_code: str, password: str, totp_secret: str):
        self.api_key = api_key
        self.client_code = client_code
        self.password = password
        self.totp_secret = totp_secret
        self.smart_api = None
        self.access_token = None
        self.refresh_token = None
        self.feed_token = None
        self._last_auth_attempt = 0
        self._auth_retry_interval = 60  # Wait 60s between auth retries

        self.nifty_exchange = "NSE"
        self.nifty_symbol = "NIFTY"
        self.nifty_ltp_token = "26000"          # Token for LTP endpoint (has OHLCV)
        self.nifty_candle_token = "99926000"     # Token for candle data (NIFTY 50 index)

    def authenticate(self) -> bool:
        """Authenticate with Angel One SmartAPI using TOTP."""
        # Rate-limit auth attempts
        now = time.time()
        if now - self._last_auth_attempt < self._auth_retry_interval:
            logger.warning("Auth retry rate limited, waiting...")
            return self.is_authenticated()

        self._last_auth_attempt = now

        try:
            logger.info("Attempting Angel One authentication...")
            self.smart_api = SmartConnect(api_key=self.api_key)

            totp = pyotp.TOTP(self.totp_secret)
            otp = totp.now()

            session_data = self.smart_api.generateSession(self.client_code, self.password, otp)

            if session_data and session_data.get("status"):
                data = session_data.get("data", {})
                self.access_token = data.get("jwtToken")
                self.refresh_token = data.get("refreshToken")
                self.feed_token = data.get("feedToken")
                logger.info("✓ Angel One authentication successful")
                logger.info(f"  Client: {self.client_code}")
                logger.info(f"  Feed Token: {self.feed_token[:10]}..." if self.feed_token else "  No feed token")
                return True
            else:
                error_msg = session_data.get("message", "Unknown error") if session_data else "No response"
                logger.error(f"✗ Authentication failed: {error_msg}")
                self.smart_api = None
                return False
        except Exception as e:
            logger.error(f"✗ Angel One authentication error: {e}")
            self.smart_api = None
            return False

    def _ensure_authenticated(self) -> bool:
        """Ensure we have a valid session, re-authenticate if needed."""
        if self.is_authenticated():
            return True
        return self.authenticate()

    def get_ltp(self) -> Optional[Dict[str, Any]]:
        """Get Last Traded Price for NIFTY with full OHLCV."""
        if not self._ensure_authenticated():
            return None
        try:
            # Use LTP token (26000) which has OHLCV data
            res = self.smart_api.ltpData(
                exchange=self.nifty_exchange,
                tradingsymbol="NIFTY 50",
                symboltoken=self.nifty_ltp_token
            )
            if res and res.get("status"):
                data = res.get("data", {})
                ltp = data.get("ltp", 0)
                logger.debug(f"LTP: {ltp}")
                return {
                    "symbol": self.nifty_symbol,
                    "exchange": self.nifty_exchange,
                    "token": self.nifty_ltp_token,
                    "ltp": float(ltp) if ltp else 0,
                    "open": float(data.get("open", 0)) if data.get("open") else 0,
                    "high": float(data.get("high", 0)) if data.get("high") else 0,
                    "low": float(data.get("low", 0)) if data.get("low") else 0,
                    "close": float(data.get("close", 0)) if data.get("close") else 0,
                    "bid": float(data.get("bid", 0)) if data.get("bid") else 0,
                    "ask": float(data.get("ask", 0)) if data.get("ask") else 0,
                    "volume": int(data.get("volume", 0)) if data.get("volume") else 0,
                    "timestamp": int(time.time()),
                    "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }
            else:
                logger.warning(f"LTP data fetch returned: {res}")
                return None
        except Exception as e:
            logger.error(f"Error fetching LTP: {e}")
            # Reset session on error
            self.smart_api = None
            self.access_token = None
            return None

    def get_historical_candles(self, count: int = 100) -> Optional[List[Dict[str, Any]]]:
        """Get historical candlestick data for NIFTY 5min interval."""
        if not self._ensure_authenticated():
            return None
        try:
            interval_map = {
                "1minute": "ONE_MINUTE",
                "5minute": "FIVE_MINUTE",
                "15minute": "FIFTEEN_MINUTE",
                "30minute": "THIRTY_MINUTE",
                "60minute": "SIXTY_MINUTE",
                "daily": "ONE_DAY"
            }

            # Use candle token (99926000 - NIFTY 50 index) for candle data
            # Fetch more days to ensure we get enough candles (volume is 0 from index)
            historicParam = {
                "exchange": self.nifty_exchange,
                "symboltoken": self.nifty_candle_token,
                "interval": interval_map.get("FIVE_MINUTE", "FIVE_MINUTE"),
                "fromdate": (datetime.now() - timedelta(days=10)).strftime("%Y-%m-%d %H:%M"),
                "todate": datetime.now().strftime("%Y-%m-%d %H:%M")
            }

            res = self.smart_api.getCandleData(historicParam)

            if res and res.get("status"):
                data_list = res.get("data", [])
                candles = []

                for item in data_list:
                    try:
                        time_str = item[0]
                        # Handle format: 2023-11-23T09:15:00+05:30
                        dt = datetime.fromisoformat(time_str)
                        candles.append({
                            "time": dt.strftime("%Y-%m-%d %H:%M"),
                            "timestamp": int(dt.timestamp()),
                            "open": float(item[1]),
                            "high": float(item[2]),
                            "low": float(item[3]),
                            "close": float(item[4]),
                            "volume": int(item[5])
                        })
                    except Exception:
                        pass

                if candles:
                    result = candles[-count:]
                    logger.info(f"✓ Fetched {len(result)} candles from Angel One")
                    return result

            logger.warning(f"Historical data fetch returned: {res}")
            return None
        except Exception as e:
            logger.error(f"Error fetching candles: {e}")
            # Reset session on error
            self.smart_api = None
            self.access_token = None
            return None

    def is_authenticated(self) -> bool:
        return self.smart_api is not None and self.access_token is not None


_angel_one_instance = None


def get_angel_one_client(api_key="", client_code="", password="", totp_secret="") -> Optional[AngelOneAPI]:
    """Get or create the global Angel One API client."""
    global _angel_one_instance
    if _angel_one_instance and _angel_one_instance.is_authenticated():
        return _angel_one_instance
    if not all([api_key, client_code, password, totp_secret]):
        return None
    _angel_one_instance = AngelOneAPI(api_key, client_code, password, totp_secret)
    if _angel_one_instance.authenticate():
        return _angel_one_instance
    return None
