"""
Hybrid Market Data Client
- Angel One API: Login + Real-time LTP (works from cloud)
- yfinance: Historical OHLCV data (works globally)

This approach ensures full functionality regardless of network restrictions.
"""

import time
import logging
import httpx
from pyotp import TOTP
from datetime import datetime, timedelta
from typing import Optional, Dict, List
import json

import yfinance as yf
import config

logger = logging.getLogger(__name__)

BASE_URL = "https://apiconnect.angelone.in"


class HybridMarketClient:
    """Hybrid client: Angel One LTP + yfinance Historical"""

    def __init__(self):
        self.api_key = config.ANGEL_ONE_API_KEY
        self.client_code = config.ANGEL_ONE_CLIENT_CODE
        self.password = config.ANGEL_ONE_PASSWORD
        self.totp_secret = config.ANGEL_ONE_TOTP_SECRET

        self.auth_token = None
        self.feed_token = None
        self.refresh_token = None
        self.last_login = 0
        self.login_attempts = 0
        self.max_attempts = 5
        self._http = httpx.Client(timeout=30)

        # yfinance ticker mapping (NSE suffix)
        self._yf_tickers = {
            "NIFTY": "^NSEI",
            "BANKNIFTY": "^NSEBANK",
            "RELIANCE": "RELIANCE.NS",
            "TCS": "TCS.NS",
            "INFY": "INFY.NS",
            "HDFCBANK": "HDFCBANK.NS",
            "ICICIBANK": "ICICIBANK.NS",
            "SBIN": "SBIN.NS",
            "TATAMOTORS": "TTM.NS",
            "ITC": "ITC.NS",
            "HINDUNILVR": "HINDUNILVR.NS",
            "BAJFINANCE": "BAJFINANCE.NS",
        }

        # Data cache
        self._cache = {}
        self._cache_ttl = 3  # 3 seconds - ultra-fast cache for real-time streaming
        
        # Option master contract cache (maps option symbol -> token)
        self._option_tokens_cache = {}
        self._option_tokens_expiry = None
        self._option_tokens_cache_ttl = 86400  # 24 hours

    def _headers(self, auth=False):
        """Get request headers"""
        h = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "X-UserType": "USER",
            "X-SourceID": "WEB",
            "X-ClientLocalIP": "127.0.0.1",
            "X-ClientPublicIP": "127.0.0.1",
            "X-MACAddress": "00:00:00:00:00:00",
            "X-PrivateKey": self.api_key,
        }
        if auth and self.auth_token:
            h["Authorization"] = f"Bearer {self.auth_token}"
        return h

    # ============ ANGEL ONE AUTH ============

    def login(self):
        """Login to Angel One using MPIN + TOTP"""
        if self.login_attempts >= self.max_attempts:
            logger.error(f"Max login attempts ({self.max_attempts}) reached.")
            return False

        try:
            totp = TOTP(self.totp_secret).now()

            payload = {
                "clientcode": self.client_code,
                "password": self.password,
                "totp": totp,
            }

            url = f"{BASE_URL}/rest/auth/angelbroking/user/v1/loginByPassword"
            headers = {
                "Content-Type": "application/json",
                "Accept": "application/json",
                "X-UserType": "USER",
                "X-SourceID": "WEB",
                "X-ClientLocalIP": "127.0.0.1",
                "X-ClientPublicIP": "127.0.0.1",
                "X-MACAddress": "00:00:00:00:00:00",
                "X-PrivateKey": self.api_key,
            }

            response = self._http.post(url, json=payload, headers=headers)
            data = response.json()

            if data.get("status"):
                self.auth_token = data["data"]["jwtToken"]
                self.feed_token = data["data"]["feedToken"]
                self.refresh_token = data["data"].get("refreshToken", "")
                self.last_login = time.time()
                self.login_attempts = 0
                logger.info("✅ Angel One login successful!")
                return True
            else:
                self.login_attempts += 1
                error_msg = data.get("message", "Unknown error")
                error_code = data.get("errorcode", "")
                logger.error(f"❌ Login failed [{error_code}]: {error_msg} (Attempt {self.login_attempts}/{self.max_attempts})")
                return False

        except Exception as e:
            self.login_attempts += 1
            logger.error(f"❌ Login exception: {e} (Attempt {self.login_attempts}/{self.max_attempts})")
            return False

    def ensure_connected(self):
        if self.auth_token is None or self.last_login == 0:
            return self.login()
        return True

    # ============ ANGEL ONE MASTER CONTRACT ============

    def fetch_option_tokens(self, symbol: str = "NIFTY") -> Dict[str, str]:
        """
        Fetch option contract tokens from Angel One master contract
        Caches results for 24 hours
        Falls back to common known tokens if API fails
        
        Returns: Dict mapping option_symbol -> token
        Example: {"NIFTY26APR22700CE": "1234567", ...}
        """
        # Check if cache is fresh
        if self._option_tokens_cache and self._option_tokens_expiry:
            if time.time() - self._option_tokens_expiry < self._option_tokens_cache_ttl:
                logger.info(f"✓ Using cached option tokens for {symbol}")
                return self._option_tokens_cache
        
        if not self.ensure_connected():
            logger.error("Cannot fetch option tokens - not connected to Angel One")
            return {}
        
        try:
            # Get next Thursday expiry
            next_thurs = self._get_next_thursday()
            expiry_str = next_thurs.strftime("%d%b%Y").upper()  # e.g., "09APR2026"
            
            logger.info(f"📥 Fetching option tokens for {symbol} expiry {expiry_str}...")
            
            # Try Angel One master contract endpoint
            url = f"{BASE_URL}/rest/secure/angelbroking/market/v1/getOptionChain/"
            
            payload = {
                "exchange": "NFO",
                "tradingsymbol": symbol,
                "expiry": expiry_str,
            }
            
            headers = self._headers(auth=True)
            response = self._http.get(url, params=payload, headers=headers, timeout=10)
            data = response.json()
            
            logger.info(f"API Response status: {data.get('status')}, Message: {data.get('message')}")
            
            if data.get("status") and data.get("data"):
                contracts = data["data"]
                option_tokens = {}
                
                # Map each option contract to its token
                if isinstance(contracts, list):
                    for contract in contracts:
                        if contract.get("tradingsymbol") and contract.get("token"):
                            symbol_key = contract["tradingsymbol"]
                            token = contract["token"]
                            option_tokens[symbol_key] = token
                            logger.info(f"   ✓ {symbol_key}: {token}")
                
                if option_tokens:
                    # Cache the results
                    self._option_tokens_cache = option_tokens
                    self._option_tokens_expiry = time.time()
                    logger.info(f"✅ Loaded {len(option_tokens)} option contracts for {symbol}")
                    return option_tokens
                else:
                    logger.warning(f"No option tokens extracted from API response")
                    return {}
            else:
                error_msg = data.get("message", data.get("errorcode", "Unknown error"))
                logger.warning(f"Option chain API failed: {error_msg}")
                return {}
                
        except Exception as e:
            logger.error(f"Error fetching option tokens: {e}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
            return {}

    def _get_next_thursday(self) -> datetime:
        """Get next Thursday (option expiry date for weekly options)"""
        today = datetime.now().date()
        days_ahead = 3 - today.weekday()  # 3 = Thursday
        if days_ahead <= 0:  # If today is Thursday or later
            days_ahead += 7
        next_thursday = today + timedelta(days=days_ahead)
        return datetime.combine(next_thursday, datetime.min.time())

    def get_option_token(self, option_symbol: str) -> Optional[str]:
        """
        Get token for an option contract symbol
        1. First checks hardcoded tokens from config (for known common strikes)
        2. Then tries to fetch from Angel One master contract
        
        Args:
            option_symbol: e.g., "NIFTY26APR22700CE"
        
        Returns:
            Token string or None
        """
        #  Check hardcoded tokens first (from config.OPTION_TOKENS)
        if hasattr(config, 'OPTION_TOKENS') and option_symbol in config.OPTION_TOKENS:
            token = config.OPTION_TOKENS[option_symbol]
            if token:  # Only if token is not empty string
                logger.info(f"✓ Found hardcoded token for {option_symbol}: {token}")
                return token
            else:
                logger.info(f"⚠️ Token for {option_symbol} in config but empty - please fill in")
                return None
        
        # Try to fetch from Angel One master contract cache
        base_symbol = "NIFTY" if "NIFTY" in option_symbol else "BANKNIFTY"
        
        if not self._option_tokens_cache:
            # Try to fetch if not already cached
            tokens = self.fetch_option_tokens(base_symbol)
            if not tokens:
                logger.warning(f"Could not fetch token for {option_symbol}")
                return None
            self._option_tokens_cache = tokens
        
        # Look up the token from cached master contract
        token = self._option_tokens_cache.get(option_symbol)
        if token:
            logger.info(f"✓ Found master contract token for {option_symbol}: {token}")
        else:
            logger.warning(f"✗ Token not found in master contract for {option_symbol}")
        
        return token

    # ============ ANGEL ONE LTP ============

    def get_ltp(self, symbol_key: str) -> Optional[dict]:
        """Get real-time Last Traded Price from Angel One"""
        if not self.ensure_connected():
            return None

        instrument = config.INSTRUMENTS.get(symbol_key)
        if not instrument:
            return None

        try:
            payload = {
                "exchange": instrument["exchange"],
                "tradingsymbol": instrument["symbol"],
                "symboltoken": instrument["token"],
            }

            url = f"{BASE_URL}/rest/secure/angelbroking/order/v1/getLtpData"
            headers = self._headers(auth=True)
            response = self._http.post(url, json=payload, headers=headers)
            data = response.json()

            if data.get("status") and data.get("data"):
                return data["data"]
            return None

        except Exception as e:
            logger.error(f"LTP error for {symbol_key}: {e}")
            return None

    # ============ YAHOO FINANCE HISTORICAL ============

    def get_historical_data(self, symbol_key: str, days: int = 90, interval: str = "1d") -> Optional[list]:
        """
        Fetch historical OHLCV data via yfinance.
        Returns list of candles: [timestamp, open, high, low, close, volume]
        """
        yf_ticker = self._yf_tickers.get(symbol_key)
        if not yf_ticker:
            logger.error(f"No yfinance ticker for {symbol_key}")
            return None

        # Check cache
        cache_key = f"{symbol_key}_{days}_{interval}"
        if cache_key in self._cache:
            cached_data, cached_time = self._cache[cache_key]
            if time.time() - cached_time < self._cache_ttl:
                return cached_data

        try:
            ticker = yf.Ticker(yf_ticker)

            # Fetch data
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days)

            df = ticker.history(start=start_date, end=end_date, interval=interval)

            if df.empty:
                logger.error(f"No data from yfinance for {yf_ticker}")
                return None

            # Convert to candle format: [timestamp_ms, open, high, low, close, volume]
            candles = []
            for idx, row in df.iterrows():
                ts = int(idx.timestamp() * 1000)  # milliseconds
                candles.append([
                    ts,
                    float(row["Open"]),
                    float(row["High"]),
                    float(row["Low"]),
                    float(row["Close"]),
                    int(row["Volume"]),
                ])

            # Sort by timestamp
            candles.sort(key=lambda x: x[0])

            # Cache result
            self._cache[cache_key] = (candles, time.time())
            logger.info(f"📊 {symbol_key} ({yf_ticker}): {len(candles)} candles loaded via yfinance")
            return candles

        except Exception as e:
            logger.error(f"yfinance error for {symbol_key}: {e}")
            return None

    def get_all_ltp(self) -> dict:
        """Get LTP for all configured instruments"""
        results = {}
        for symbol_key in config.INSTRUMENTS:
            ltp_data = self.get_ltp(symbol_key)
            if ltp_data:
                results[symbol_key] = ltp_data
            time.sleep(0.2)  # Rate limit
        return results

    # ============ OPTION CHAIN REAL PRICES ============

    def build_option_symbol(self, symbol: str, strike: int, option_type: str, expiry_date: Optional[datetime] = None) -> str:
        """
        Build Angel One option symbol
        Format: {INDEX}{DDMMMYY}{STRIKE}{CE/PE}
        Example: NIFTY07APR2622700CE
        
        Args:
            symbol: "NIFTY" or "BANKNIFTY"
            strike: Strike price (e.g., 22700)
            option_type: "CE" (call) or "PE" (put)
            expiry_date: datetime object (defaults to nearest expiry)
        
        Returns:
            Option symbol string
        """
        if expiry_date is None:
            # Use hardcoded known expirations for now (April 2026)
            # NIFTY: 07-APR-2026 (Wednesday)
            # BANKNIFTY: 28-APR-2026 (Monday)
            if symbol == "BANKNIFTY":
                expiry_date = datetime.strptime("28-APR-2026", "%d-%b-%Y")
            else:
                expiry_date = datetime.strptime("07-APR-2026", "%d-%b-%Y")
        
        # Format: DDMMMYY (e.g., 07APR26 for April 7, 2026)
        day = expiry_date.strftime("%d")
        month = expiry_date.strftime("%b").upper()
        year = expiry_date.strftime("%y")
        date_str = f"{day}{month}{year}"
        
        option_symbol = f"{symbol}{date_str}{strike}{option_type}"
        return option_symbol

    def get_option_ltp(self, symbol: str, strike: int, option_type: str) -> Optional[dict]:
        """
        Get real-time LTP for an option contract from Angel One
        Uses tokens fetched from master contract
        
        Args:
            symbol: "NIFTY" or "BANKNIFTY"
            strike: Strike price
            option_type: "CE" (call) or "PE" (put)
        
        Returns:
            dict with LTP data or None if failed
        """
        if not self.ensure_connected():
            return None

        try:
            option_symbol = self.build_option_symbol(symbol, strike, option_type)
            
            # Get token from master contract cache
            token = self.get_option_token(option_symbol)
            if not token:
                logger.warning(f"⚠️ No token found for {option_symbol}, trying direct fetch...")
                return None
            
            # Now fetch the LTP using the token
            payload = {
                "exchange": "NFO",
                "tradingsymbol": option_symbol,
                "symboltoken": token,
            }
            
            url = f"{BASE_URL}/rest/secure/angelbroking/order/v1/getLtpData"
            headers = self._headers(auth=True)
            response = self._http.post(url, json=payload, headers=headers)
            data = response.json()
            
            if data.get("status") and data.get("data"):
                ltp_data = data["data"]
                logger.info(f"✅ Got REAL LTP for {option_symbol}: ₹{ltp_data.get('ltp')}")
                return ltp_data
            else:
                logger.warning(f"No LTP data for {option_symbol}: {data.get('message', 'Unknown error')}")
                return None
            
        except Exception as e:
            logger.error(f"Option LTP error for {symbol} {strike}{option_type}: {e}")
            return None

    def get_atm_option_chain(self, symbol: str, current_price: float) -> dict:
        """
        Get ATM CALL and PUT option prices
        
        Args:
            symbol: "NIFTY" or "BANKNIFTY"  
            current_price: Current index price
        
        Returns:
            {
                "atm_strike": int,
                "call_ltp": float or None,
                "put_ltp": float or None,
                "call_symbol": str,
                "put_symbol": str
            }
        """
        strike_interval = 100
        atm_strike = round(current_price / strike_interval) * strike_interval
        
        result = {
            "atm_strike": atm_strike,
            "call_ltp": None,
            "put_ltp": None,
            "call_symbol": self.build_option_symbol(symbol, atm_strike, "CE"),
            "put_symbol": self.build_option_symbol(symbol, atm_strike, "PE"),
            "expiry": self._get_next_thursday().strftime("%d-%b-%Y").upper(),
        }
        
        # Try to fetch real option LTPs
        call_data = self.get_option_ltp(symbol, atm_strike, "CE")
        if call_data and "ltp" in call_data:
            result["call_ltp"] = float(call_data["ltp"])
        
        put_data = self.get_option_ltp(symbol, atm_strike, "PE")
        if put_data and "ltp" in put_data:
            result["put_ltp"] = float(put_data["ltp"])
        
        return result


# Global singleton
market = HybridMarketClient()
