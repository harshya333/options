"""
Telegram Alert System. Sends trading signals via Telegram Bot API.
"""

import logging
import hashlib
import requests as http_requests
from datetime import datetime
from typing import Optional

from config import config

logger = logging.getLogger(__name__)


class TelegramAlert:
    def __init__(self):
        self.cfg = config.telegram
        self._sent_alerts: dict = {}
        self._cooldown_seconds = 300
        self._total_sent = 0

    def _build_message(self, signal_data: dict) -> str:
        signal = signal_data["signal"]
        price = signal_data["price"]
        indicators = signal_data["indicators"]
        sr = signal_data["support_resistance"]
        volume = signal_data["volume"]
        strength = signal_data.get("strength", 0)
        reasons = signal_data.get("reasons", [])

        emoji_map = {"BUY": "🟢", "SELL": "🔴", "WAIT": "⚪"}
        emoji = emoji_map.get(signal, "⚪")
        bars = "█" * strength + "░" * (4 - strength)

        message = (
            f"{'━' * 30}\n"
            f"{emoji} *ALGO SIGNAL: {signal}*\n"
            f"{'━' * 30}\n\n"
            f"📊 *Price:* ₹{price:,.2f}\n"
            f"⏰ *Time:* {signal_data['time']}\n\n"
            f"📈 *Indicators:*\n"
            f"  RSI (14): {indicators['rsi']:.1f}\n"
            f"  EMA (20):  ₹{indicators['ema_short']:,.2f}\n"
            f"  EMA (50):  ₹{indicators['ema_long']:,.2f}\n\n"
            f"📐 *Levels:*\n"
            f"  Resistance: ₹{sr.get('resistance', 0):,.2f}\n"
            f"  Support:    ₹{sr.get('support', 0):,.2f}\n"
            f"  Pivot:      ₹{sr.get('pivot', 0):,.2f}\n\n"
            f"📊 *Volume:*\n"
            f"  Current: {volume['current_volume']:,}\n"
            f"  Average: {volume['avg_volume']:,}\n"
            f"  Ratio:   {volume['spike_ratio']}x\n\n"
            f"💪 *Strength:* [{bars}] {strength}/4\n\n"
            f"📝 *Reasons:*\n"
        )

        for i, reason in enumerate(reasons[:4], 1):
            message += f"  {i}. {reason}\n"

        if indicators.get("golden_cross"):
            message += "\n⚡ *Golden Cross detected!*"
        elif indicators.get("death_cross"):
            message += "\n⚠️ *Death Cross detected!*"

        message += f"\n{'━' * 30}"
        message += "\n⚠️ *Signal only - NOT a trading recommendation*"
        return message

    def _get_signal_hash(self, signal: str, price: float) -> str:
        content = f"{signal}_{price:.2f}_{datetime.now().strftime('%Y-%m-%d %H')}"
        return hashlib.md5(content.encode()).hexdigest()

    def _is_duplicate(self, signal: str, price: float) -> bool:
        sig_hash = self._get_signal_hash(signal, price)
        if sig_hash in self._sent_alerts:
            elapsed = (datetime.now() - self._sent_alerts[sig_hash]).total_seconds()
            if elapsed < self._cooldown_seconds:
                return True
        return False

    def _mark_sent(self, signal: str, price: float):
        sig_hash = self._get_signal_hash(signal, price)
        self._sent_alerts[sig_hash] = datetime.now()
        cutoff = datetime.now().timestamp() - 3600
        self._sent_alerts = {k: v for k, v in self._sent_alerts.items() if v.timestamp() > cutoff}

    def send_alert(self, signal_data: dict) -> bool:
        signal = signal_data["signal"]
        if signal == "WAIT":
            return False
        if not signal_data.get("is_new", False):
            return False
        if not self.cfg.ENABLED:
            return False
        if not self.cfg.BOT_TOKEN or not self.cfg.CHAT_ID:
            return False
        if self._is_duplicate(signal, signal_data["price"]):
            return False

        message = self._build_message(signal_data)
        url = f"https://api.telegram.org/bot{self.cfg.BOT_TOKEN}/sendMessage"

        try:
            response = http_requests.post(url, json={
                "chat_id": self.cfg.CHAT_ID,
                "text": message,
                "parse_mode": "Markdown",
            }, timeout=10)
            response.raise_for_status()
            result = response.json()
            if result.get("ok"):
                self._mark_sent(signal, signal_data["price"])
                self._total_sent += 1
                logger.info(f"✅ Telegram alert sent: {signal} @ ₹{signal_data['price']}")
                return True
            return False
        except Exception as e:
            logger.error(f"Telegram send failed: {e}")
            return False

    def get_stats(self) -> dict:
        return {
            "enabled": self.cfg.ENABLED,
            "configured": bool(self.cfg.BOT_TOKEN and self.cfg.CHAT_ID),
            "total_sent": self._total_sent,
            "pending_unique": len(self._sent_alerts),
        }


telegram_alert = TelegramAlert()
