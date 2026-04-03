"""Telegram Alert System with Deduplication"""
import time
import logging
import httpx
import config

logger = logging.getLogger(__name__)

# Deduplication cache: {signal_key: last_sent_timestamp}
_sent_signals = {}
SIGNAL_COOLDOWN_HOURS = 12


async def send_telegram_alert(message: str):
    """Send alert to Telegram"""
    if not config.TELEGRAM_BOT_TOKEN or not config.TELEGRAM_CHAT_ID:
        logger.info("Telegram not configured - skipping alert")
        return False

    url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": config.TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": "HTML",
    }

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.post(url, json=payload)
            if resp.status_code == 200:
                logger.info(f"Telegram alert sent: {message[:50]}...")
                return True
            else:
                logger.error(f"Telegram failed: {resp.status_code} {resp.text}")
                return False
    except Exception as e:
        logger.error(f"Telegram error: {e}")
        return False


def _signal_key(symbol: str, signal: str) -> str:
    return f"{symbol}:{signal}"


def should_send_alert(symbol: str, signal: str) -> bool:
    """Check if signal hasn't been sent recently (dedup)"""
    key = _signal_key(symbol, signal)
    now = time.time()
    cooldown = SIGNAL_COOLDOWN_HOURS * 3600

    if key in _sent_signals:
        if now - _sent_signals[key] < cooldown:
            return False

    _sent_signals[key] = now
    return True


async def alert_signal(symbol: str, analysis: dict):
    """Format and send signal alert"""
    signal = analysis.get("signal", "UNKNOWN")
    score = analysis.get("score", 0)
    confidence = analysis.get("confidence", 0)
    price = analysis.get("price", {}).get("current", 0)
    change = analysis.get("price", {}).get("change_percent", 0)
    reasons = analysis.get("reasons", [])
    vol_analysis = analysis.get("volume_analysis", {})
    vol_signals = vol_analysis.get("volume_signals", [])
    vol_spike = vol_analysis.get("volume_spike", False)
    mfi = vol_analysis.get("mfi")
    vwap_signal = vol_analysis.get("vwap_signal")

    # Only alert on actionable signals
    if signal in ("HOLD", "NO_DATA", "ERROR"):
        return

    if not should_send_alert(symbol, signal):
        return

    # Emoji based on signal
    emoji_map = {
        "STRONG_BUY": "🟢🟢",
        "BUY": "🟢",
        "SELL": "🔴",
        "STRONG_SELL": "🔴🔴",
    }
    emoji = emoji_map.get(signal, "⚪")

    # Build message
    direction = "LONG" if "BUY" in signal else "SHORT"
    change_str = f"+{change}%" if change >= 0 else f"{change}%"

    msg = f"""{emoji} <b>Stock Signal Alert</b> {emoji}

<b>📊 {symbol}</b> → <b>{signal}</b> ({direction})
💰 Price: ₹{price} ({change_str})
📈 Score: {score}/100 | Confidence: {confidence}%

<b>📋 Key Reasons:</b>"""
    for r in reasons[:5]:
        msg += f"\n  • {r}"

    # Volume section
    if vol_signals or vol_spike:
        msg += f"\n\n<b>📦 Volume Analysis:</b>"
        if vol_spike:
            msg += f"\n  • ⚡ Volume Spike! ({vol_analysis.get('volume_ratio', 0)}x average)"
        if mfi:
            msg += f"\n  • MFI: {mfi} ({vol_analysis.get('mfi_signal', 'N/A')})"
        if vwap_signal and vwap_signal != "neutral":
            msg += f"\n  • VWAP Signal: {vwap_signal.upper()}"
        for vs in vol_signals[:3]:
            if "SPIKE" not in vs:
                msg += f"\n  • {vs.replace('_', ' ')}"

    msg += f"\n\n⏰ {time.strftime('%Y-%m-%d %H:%M:%S IST')}"

    await send_telegram_alert(msg)
