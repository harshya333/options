"""Configuration for Stock Signal Backend"""
import os
from dotenv import load_dotenv

load_dotenv()

# Angel One API Credentials
ANGEL_ONE_API_KEY = os.getenv("ANGEL_ONE_API_KEY", "")
ANGEL_ONE_CLIENT_CODE = os.getenv("ANGEL_ONE_CLIENT_CODE", "")
ANGEL_ONE_PASSWORD = os.getenv("ANGEL_ONE_PASSWORD", "")
ANGEL_ONE_TOTP_SECRET = os.getenv("ANGEL_ONE_TOTP_SECRET", "")

# Telegram Alerts
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

# Server
HOST = "0.0.0.0"
PORT = 8000

# Strategy Parameters
RSI_PERIOD = 14
RSI_OVERBOUGHT = 70
RSI_OVERSOLD = 30
EMA_SHORT = 20
EMA_LONG = 50
EMA_TREND = 200
VOLUME_AVG_PERIOD = 20
VOLUME_SPIKE_MULTIPLIER = 2.0
SUPPORT_RESISTANCE_LOOKBACK = 60

# Instruments to monitor (Angel One token format)
INSTRUMENTS = {
    "NIFTY": {"symbol": "NIFTY", "token": "99926000", "exchange": "NSE"},
    "BANKNIFTY": {"symbol": "BANKNIFTY", "token": "99926009", "exchange": "NSE"},
    "RELIANCE": {"symbol": "RELIANCE", "token": "2885", "exchange": "NSE"},
    "TCS": {"symbol": "TCS", "token": "11536", "exchange": "NSE"},
    "INFY": {"symbol": "INFY", "token": "1594", "exchange": "NSE"},
    "HDFCBANK": {"symbol": "HDFCBANK", "token": "1333", "exchange": "NSE"},
    "ICICIBANK": {"symbol": "ICICIBANK", "token": "4963", "exchange": "NSE"},
    "SBIN": {"symbol": "SBIN", "token": "3045", "exchange": "NSE"},
    "TATAMOTORS": {"symbol": "TATAMOTORS", "token": "3456", "exchange": "NSE"},
    "ITC": {"symbol": "ITC", "token": "1660", "exchange": "NSE"},
    "HINDUNILVR": {"symbol": "HINDUNILVR", "token": "1494", "exchange": "NSE"},
    "BAJFINANCE": {"symbol": "BAJFINANCE", "token": "317", "exchange": "NSE"},
}

# Option Tokens for NIFTY/BANKNIFTY (Nearest Weekly Expiry)
# These are needed to fetch REAL option prices from Angel One
# Format: "SYMBOL26APR<STRIKE>CE/PE": "token"
# Fetched from Angel One Master Contract: 2026-04-02

OPTION_TOKENS = {
    # NIFTY 07-APR-2026 (Nearest Expiry)
    # ATM Strike: 22700 (Current Price: 22713.1)
    "NIFTY07APR2622700CE": "40742",  # Real token from Angel One
    "NIFTY07APR2622700PE": "40745",  # Real token from Angel One
    
    # BANKNIFTY 28-APR-2026 (Nearest Expiry - Monday)
    # ATM Strike: 51500 (Current Price: 51548.75)
    "BANKNIFTY28APR2651500CE": "67424",  # Real token from Angel One
    "BANKNIFTY28APR2651500PE": "67425",  # Real token from Angel One
}

# Data settings
HISTORICAL_DAYS = 90
CACHE_TTL_SECONDS = 60
