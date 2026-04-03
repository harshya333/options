"""
Strategy Engine for the Algo Trading Signal System.
Implements early trend detection using multiple technical indicators.

Strategy Logic:
- BUY Signal: RSI > 55 + Price breaks resistance + Volume increasing
- SELL Signal: RSI < 45 + Price breaks support + Volume increasing
- WAIT: No clear signal
"""

import logging
import math
from typing import Dict, List, Any
from datetime import datetime

from config import config

logger = logging.getLogger(__name__)


class StrategyEngine:
    def __init__(self):
        self.cfg = config.strategy
        self._last_signal = "WAIT"
        self._signal_history: List[Dict] = []
        self._max_history = 50

    def calculate_rsi(self, close_prices: List[float], period: int = None) -> List[float]:
        """Calculate Relative Strength Index (RSI)."""
        period = period or self.cfg.RSI_PERIOD
        if len(close_prices) < period + 1:
            return [50.0] * len(close_prices)

        rsi = []
        gains = []
        losses = []

        for i in range(1, len(close_prices)):
            delta = close_prices[i] - close_prices[i - 1]
            gains.append(delta if delta > 0 else 0)
            losses.append(abs(delta) if delta < 0 else 0)

        # First average
        avg_gain = sum(gains[:period]) / period
        avg_loss = sum(losses[:period]) / period

        for _ in range(period):
            rsi.append(50.0)

        for i in range(period, len(gains)):
            avg_gain = (avg_gain * (period - 1) + gains[i]) / period
            avg_loss = (avg_loss * (period - 1) + losses[i]) / period

            if avg_loss == 0:
                rsi.append(100.0)
            else:
                rs = avg_gain / avg_loss
                rsi.append(100.0 - (100.0 / (1.0 + rs)))

        return rsi

    def calculate_ema(self, close_prices: List[float], period: int) -> List[float]:
        """Calculate Exponential Moving Average (EMA)."""
        if not close_prices:
            return []
        ema = []
        multiplier = 2.0 / (period + 1)

        # Start with SMA
        sma_sum = sum(close_prices[:min(period, len(close_prices))]) / min(period, len(close_prices))
        ema.append(sma_sum)

        for i in range(1, len(close_prices)):
            val = (close_prices[i] - ema[i - 1]) * multiplier + ema[i - 1]
            ema.append(val)

        return ema

    def calculate_support_resistance(self, candles: List[Dict], lookback: int = None) -> Dict[str, float]:
        """Calculate support/resistance using Donchian channel + std dev."""
        lookback = lookback or self.cfg.SR_LOOKBACK
        recent = candles[-lookback:]

        if len(recent) < 3:
            return {"support": 0, "resistance": 0, "pivot": 0, "tight_support": 0, "tight_resistance": 0}

        resistance = max(c["high"] for c in recent)
        support = min(c["low"] for c in recent)
        last_close = recent[-1]["close"]
        pivot = (resistance + support + last_close) / 3

        closes = [c["close"] for c in recent]
        avg_close = sum(closes) / len(closes)
        variance = sum((v - avg_close) ** 2 for v in closes) / len(closes)
        std_close = math.sqrt(variance)

        return {
            "support": round(support, 2),
            "resistance": round(resistance, 2),
            "pivot": round(pivot, 2),
            "tight_support": round(avg_close - std_close, 2),
            "tight_resistance": round(avg_close + std_close, 2),
        }

    def detect_volume_spike(self, volumes: List[float], period: int = None) -> Dict[str, Any]:
        """Detect volume spike compared to average."""
        period = period or self.cfg.VOL_AVG_PERIOD
        recent = volumes[-period:]
        avg_vol = sum(recent) / len(recent)
        current_vol = volumes[-1]
        spike_ratio = current_vol / avg_vol if avg_vol > 0 else 0
        is_spike = spike_ratio >= self.cfg.VOL_SPIKE_MULTIPLIER

        return {
            "is_spike": is_spike,
            "current_volume": int(current_vol),
            "avg_volume": int(avg_vol),
            "spike_ratio": round(spike_ratio, 2),
        }

    def generate_signal(self, candles: List[Dict]) -> Dict[str, Any]:
        """Generate trading signal from candle data."""
        if len(candles) < self.cfg.MIN_CANDLES:
            return self._build_wait(candles, "Insufficient historical data")

        closes = [c["close"] for c in candles]
        volumes = [c["volume"] for c in candles]

        # RSI
        rsi_series = self.calculate_rsi(closes, self.cfg.RSI_PERIOD)
        current_rsi = round(rsi_series[-1], 2)
        prev_rsi = round(rsi_series[-2], 2) if len(rsi_series) > 1 else current_rsi

        # EMA
        ema_short = self.calculate_ema(closes, self.cfg.EMA_SHORT_PERIOD)
        ema_long = self.calculate_ema(closes, self.cfg.EMA_LONG_PERIOD)
        current_ema_short = round(ema_short[-1], 2)
        current_ema_long = round(ema_long[-1], 2)
        prev_ema_short = round(ema_short[-2], 2) if len(ema_short) > 1 else current_ema_short
        prev_ema_long = round(ema_long[-2], 2) if len(ema_long) > 1 else current_ema_long

        golden_cross = prev_ema_short <= prev_ema_long and current_ema_short > current_ema_long
        death_cross = prev_ema_short >= prev_ema_long and current_ema_short < current_ema_long

        # S/R
        sr_levels = self.calculate_support_resistance(candles, self.cfg.SR_LOOKBACK)
        current_price = round(closes[-1], 2)
        prev_close = round(closes[-2], 2)

        resistance_break = current_price > sr_levels["tight_resistance"] and prev_close <= sr_levels["tight_resistance"]
        support_break = current_price < sr_levels["tight_support"] and prev_close >= sr_levels["tight_support"]
        approaching_resistance = current_price > sr_levels["pivot"] and current_price < sr_levels["tight_resistance"]
        approaching_support = current_price < sr_levels["pivot"] and current_price > sr_levels["tight_support"]

        # Volume
        volume_info = self.detect_volume_spike(volumes, self.cfg.VOL_AVG_PERIOD)
        volume_increasing = volumes[-1] > volumes[-2] if len(volumes) > 1 else False

        # Signal scoring
        buy_score = 0
        buy_reasons = []
        sell_score = 0
        sell_reasons = []

        if current_rsi > self.cfg.RSI_BUY_THRESHOLD:
            buy_score += 1
            buy_reasons.append(f"RSI bullish ({current_rsi})")
        if resistance_break or approaching_resistance:
            buy_score += 1
            buy_reasons.append(f"Price {'broke' if resistance_break else 'approaching'} resistance ({sr_levels['tight_resistance']})")
        if volume_increasing or volume_info["is_spike"]:
            buy_score += 1
            buy_reasons.append(f"Volume {'spike' if volume_info['is_spike'] else 'increasing'} ({volume_info['spike_ratio']}x)")
        if golden_cross:
            buy_score += 1
            buy_reasons.append("Golden cross (EMA20 > EMA50)")

        if current_rsi < self.cfg.RSI_SELL_THRESHOLD:
            sell_score += 1
            sell_reasons.append(f"RSI bearish ({current_rsi})")
        if support_break or approaching_support:
            sell_score += 1
            sell_reasons.append(f"Price {'broke' if support_break else 'approaching'} support ({sr_levels['tight_support']})")
        if volume_increasing or volume_info["is_spike"]:
            sell_score += 1
            sell_reasons.append(f"Volume {'spike' if volume_info['is_spike'] else 'increasing'} ({volume_info['spike_ratio']}x)")
        if death_cross:
            sell_score += 1
            sell_reasons.append("Death cross (EMA20 < EMA50)")

        signal = "WAIT"
        if buy_score >= 2 and buy_score > sell_score:
            signal = "BUY"
        elif sell_score >= 2 and sell_score > buy_score:
            signal = "SELL"

        is_new = signal != self._last_signal
        now = datetime.now()

        response = {
            "signal": signal,
            "is_new": is_new,
            "price": current_price,
            "timestamp": int(now.timestamp()),
            "time": now.strftime("%Y-%m-%d %H:%M:%S"),
            "indicators": {
                "rsi": current_rsi,
                "rsi_prev": prev_rsi,
                "ema_short": current_ema_short,
                "ema_long": current_ema_long,
                "golden_cross": golden_cross,
                "death_cross": death_cross,
            },
            "support_resistance": sr_levels,
            "volume": volume_info,
            "strength": max(buy_score, sell_score),
            "reasons": buy_reasons if signal == "BUY" else sell_reasons if signal == "SELL" else ["No clear pattern detected"],
            "buy_score": buy_score,
            "sell_score": sell_score,
        }

        if is_new and signal != "WAIT":
            self._signal_history.insert(0, response)
            if len(self._signal_history) > self._max_history:
                self._signal_history = self._signal_history[:self._max_history]
            logger.info(f"NEW SIGNAL: {signal} @ ₹{current_price} | RSI={current_rsi} | {response['reasons']}")

        self._last_signal = signal
        return response

    def _build_wait(self, candles, reason):
        now = datetime.now()
        return {
            "signal": "WAIT",
            "is_new": False,
            "price": round(candles[-1]["close"], 2) if candles else 0,
            "timestamp": int(now.timestamp()),
            "time": now.strftime("%Y-%m-%d %H:%M:%S"),
            "indicators": {"rsi": 50, "rsi_prev": 50, "ema_short": 0, "ema_long": 0, "golden_cross": False, "death_cross": False},
            "support_resistance": {"support": 0, "resistance": 0, "pivot": 0, "tight_support": 0, "tight_resistance": 0},
            "volume": {"is_spike": False, "current_volume": 0, "avg_volume": 0, "spike_ratio": 0},
            "strength": 0,
            "reasons": [reason],
            "buy_score": 0,
            "sell_score": 0,
        }

    def get_signal_history(self) -> List[Dict]:
        return self._signal_history


strategy_engine = StrategyEngine()
