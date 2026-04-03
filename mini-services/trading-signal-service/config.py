"""
Configuration module for the Algo Trading Signal System.
All settings are loaded from environment variables with sensible defaults.
"""

import os
from dataclasses import dataclass, field
from pathlib import Path


def _load_env_file() -> None:
    env_path = Path(__file__).resolve().parent / ".env"
    if not env_path.exists():
        return

    for line in env_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_env_file()


@dataclass
class DefaultConfig:
    DEFAULT_SYMBOL: str = os.getenv("DEFAULT_SYMBOL", "NIFTY")
    DEFAULT_EXCHANGE: str = os.getenv("DEFAULT_EXCHANGE", "NSE")
    CANDLE_INTERVAL: str = os.getenv("CANDLE_INTERVAL", "5minute")


@dataclass
class StrategyConfig:
    RSI_PERIOD: int = int(os.getenv("RSI_PERIOD", "14"))
    RSI_OVERBOUGHT: float = float(os.getenv("RSI_OVERBOUGHT", "70"))
    RSI_OVERSOLD: float = float(os.getenv("RSI_OVERSOLD", "30"))
    RSI_BUY_THRESHOLD: float = float(os.getenv("RSI_BUY_THRESHOLD", "55"))
    RSI_SELL_THRESHOLD: float = float(os.getenv("RSI_SELL_THRESHOLD", "45"))
    EMA_SHORT_PERIOD: int = int(os.getenv("EMA_SHORT_PERIOD", "20"))
    EMA_LONG_PERIOD: int = int(os.getenv("EMA_LONG_PERIOD", "50"))
    SR_LOOKBACK: int = int(os.getenv("SR_LOOKBACK", "20"))
    SR_TOUCH_THRESHOLD: float = float(os.getenv("SR_TOUCH_THRESHOLD", "0.5"))
    VOL_AVG_PERIOD: int = int(os.getenv("VOL_AVG_PERIOD", "20"))
    VOL_SPIKE_MULTIPLIER: float = float(os.getenv("VOL_SPIKE_MULTIPLIER", "1.5"))
    MIN_CANDLES: int = 50


@dataclass
class TelegramConfig:
    BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    CHAT_ID: str = os.getenv("TELEGRAM_CHAT_ID", "")
    ENABLED: bool = os.getenv("TELEGRAM_ENABLED", "false").lower() == "true"


@dataclass
class AngelOneConfig:
    API_KEY: str = os.getenv("ANGEL_ONE_API_KEY", "")
    CLIENT_CODE: str = os.getenv("ANGEL_ONE_CLIENT_CODE", "")
    PASSWORD: str = os.getenv("ANGEL_ONE_PASSWORD", "")
    TOTP_SECRET: str = os.getenv("ANGEL_ONE_TOTP_SECRET", "")
    ENABLED: bool = os.getenv("ANGEL_ONE_ENABLED", "false").lower() == "true"


@dataclass
class ServerConfig:
    HOST: str = os.getenv("SERVER_HOST", "0.0.0.0")
    PORT: int = int(os.getenv("SERVER_PORT", "8000"))
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    ANALYSIS_INTERVAL: int = int(os.getenv("ANALYSIS_INTERVAL", "5"))


@dataclass
class AppConfig:
    default: DefaultConfig = field(default_factory=DefaultConfig)
    angel_one: AngelOneConfig = field(default_factory=AngelOneConfig)
    strategy: StrategyConfig = field(default_factory=StrategyConfig)
    telegram: TelegramConfig = field(default_factory=TelegramConfig)
    server: ServerConfig = field(default_factory=ServerConfig)
    APP_NAME: str = "Algo Trading Signal System"
    VERSION: str = "1.0.0"


config = AppConfig()
