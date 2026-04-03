/**
 * Telegram Alert System for the Algo Trading Signal System.
 * Sends real-time alerts via Telegram Bot API when new signals are detected.
 */

import { config } from "./config";

interface SignalData {
  signal: string;
  price: number;
  time: string;
  indicators: {
    rsi: number;
    ema_short: number;
    ema_long: number;
    golden_cross: boolean;
    death_cross: boolean;
  };
  support_resistance: {
    support: number;
    resistance: number;
    pivot: number;
  };
  volume: {
    current_volume: number;
    avg_volume: number;
    spike_ratio: number;
  };
  strength: number;
  reasons: string[];
  is_new: boolean;
}

class TelegramAlert {
  private _sentAlerts: Map<string, number> = new Map();
  private _cooldownSeconds = 300;
  private _totalSent = 0;

  private buildMessage(signalData: SignalData): string {
    const { signal, price, indicators, support_resistance: sr, volume, strength, reasons } = signalData;
    const emojiMap: Record<string, string> = { BUY: "🟢", SELL: "🔴", WAIT: "⚪" };
    const emoji = emojiMap[signal] || "⚪";
    const bars = "█".repeat(strength) + "░".repeat(4 - strength);

    let message = `${"━".repeat(30)}\n`;
    message += `${emoji} *ALGO SIGNAL: ${signal}*\n`;
    message += `${"━".repeat(30)}\n\n`;
    message += `📊 *Price:* ₹${price.toLocaleString()}\n`;
    message += `⏰ *Time:* ${signalData.time}\n\n`;
    message += `📈 *Indicators:*\n`;
    message += `  RSI (14): ${indicators.rsi.toFixed(1)}\n`;
    message += `  EMA (20):  ₹${indicators.ema_short.toLocaleString()}\n`;
    message += `  EMA (50):  ₹${indicators.ema_long.toLocaleString()}\n\n`;
    message += `📐 *Levels:*\n`;
    message += `  Resistance: ₹${sr.resistance.toLocaleString()}\n`;
    message += `  Support:    ₹${sr.support.toLocaleString()}\n`;
    message += `  Pivot:      ₹${sr.pivot.toLocaleString()}\n\n`;
    message += `📊 *Volume:*\n`;
    message += `  Current: ${volume.current_volume.toLocaleString()}\n`;
    message += `  Average: ${volume.avg_volume.toLocaleString()}\n`;
    message += `  Ratio:   ${volume.spike_ratio}x\n\n`;
    message += `💪 *Strength:* [${bars}] ${strength}/4\n\n`;
    message += `📝 *Reasons:*\n`;
    for (let i = 0; i < Math.min(reasons.length, 4); i++) {
      message += `  ${i + 1}. ${reasons[i]}\n`;
    }

    if (indicators.golden_cross) message += "\n⚡ *Golden Cross detected!*";
    else if (indicators.death_cross) message += "\n⚠️ *Death Cross detected!*";

    message += `\n${"━".repeat(30)}`;
    message += "\n⚠️ *Signal only - NOT a trading recommendation*";

    return message;
  }

  private getSignalHash(signal: string, price: number): string {
    const hour = new Date().toISOString().slice(0, 13);
    const content = `${signal}_${price.toFixed(2)}_${hour}`;
    // Simple hash
    let hash = 0;
    for (let i = 0; i < content.length; i++) {
      const char = content.charCodeAt(i);
      hash = (hash << 5) - hash + char;
      hash = hash & hash;
    }
    return hash.toString(36);
  }

  private isDuplicate(signal: string, price: number): boolean {
    const hash = this.getSignalHash(signal, price);
    const lastSent = this._sentAlerts.get(hash);
    if (lastSent) {
      const elapsed = (Date.now() - lastSent) / 1000;
      if (elapsed < this._cooldownSeconds) return true;
    }
    return false;
  }

  private markSent(signal: string, price: number) {
    const hash = this.getSignalHash(signal, price);
    this._sentAlerts.set(hash, Date.now());

    // Cleanup old entries
    const cutoff = Date.now() - 3600000;
    for (const [key, value] of this._sentAlerts.entries()) {
      if (value < cutoff) this._sentAlerts.delete(key);
    }
  }

  async sendAlert(signalData: SignalData): Promise<boolean> {
    if (signalData.signal === "WAIT") return false;
    if (!signalData.is_new) return false;
    if (!config.telegram.ENABLED) {
      console.log(`[Telegram] Disabled. Would send: ${signalData.signal} @ ₹${signalData.price}`);
      return false;
    }
    if (!config.telegram.BOT_TOKEN || !config.telegram.CHAT_ID) return false;
    if (this.isDuplicate(signalData.signal, signalData.price)) return false;

    const message = this.buildMessage(signalData);
    const url = `https://api.telegram.org/bot${config.telegram.BOT_TOKEN}/sendMessage`;

    try {
      const res = await fetch(url, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          chat_id: config.telegram.CHAT_ID,
          text: message,
          parse_mode: "Markdown",
        }),
        signal: AbortSignal.timeout(10000),
      });

      const result = await res.json() as { ok: boolean };
      if (result.ok) {
        this.markSent(signalData.signal, signalData.price);
        this._totalSent++;
        console.log(`[Telegram] ✅ Sent: ${signalData.signal} @ ₹${signalData.price} (Total: ${this._totalSent})`);
        return true;
      }
      return false;
    } catch (e) {
      console.error(`[Telegram] Request failed: ${e}`);
      return false;
    }
  }

  getStats() {
    return {
      enabled: config.telegram.ENABLED,
      configured: !!(config.telegram.BOT_TOKEN && config.telegram.CHAT_ID),
      total_sent: this._totalSent,
      pending_unique: this._sentAlerts.size,
    };
  }
}

export const telegramAlert = new TelegramAlert();
