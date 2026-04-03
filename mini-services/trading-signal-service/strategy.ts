/**
 * Technical Analysis Strategy Engine.
 * Implements early trend detection using RSI, EMA, Support/Resistance, and Volume analysis.
 *
 * Strategy Logic:
 * - BUY Signal: RSI > 55 + Price breaks/approaches resistance + Volume increasing
 * - SELL Signal: RSI < 45 + Price breaks/approaches support + Volume increasing
 * - WAIT: No clear signal
 */

interface CandleData {
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  time: string;
  timestamp: number;
}

interface SRLevels {
  support: number;
  resistance: number;
  pivot: number;
  tight_support: number;
  tight_resistance: number;
}

interface VolumeInfo {
  is_spike: boolean;
  current_volume: number;
  avg_volume: number;
  spike_ratio: number;
}

interface SignalResponse {
  signal: "BUY" | "SELL" | "WAIT";
  is_new: boolean;
  price: number;
  timestamp: number;
  time: string;
  indicators: {
    rsi: number;
    rsi_prev: number;
    ema_short: number;
    ema_long: number;
    golden_cross: boolean;
    death_cross: boolean;
  };
  support_resistance: SRLevels;
  volume: VolumeInfo;
  strength: number;
  reasons: string[];
  buy_score: number;
  sell_score: number;
}

import { config } from "./config";

export class StrategyEngine {
  private _lastSignal: string = "WAIT";
  private _signalHistory: SignalResponse[] = [];
  private _maxHistory = 50;

  // ── RSI Calculation ──
  calculateRSI(closes: number[], period?: number): number[] {
    const p = period || config.strategy.RSI_PERIOD;
    if (closes.length < p + 1) return closes.map(() => 50);

    const rsi: number[] = [];
    let avgGain = 0;
    let avgLoss = 0;

    // First average gain/loss over `period` periods
    for (let i = 1; i <= p; i++) {
      const delta = closes[i] - closes[i - 1];
      if (delta > 0) avgGain += delta;
      else avgLoss += Math.abs(delta);
    }
    avgGain /= p;
    avgLoss /= p;

    // Fill initial values with 50 (neutral)
    for (let i = 0; i < p; i++) rsi.push(50);

    for (let i = p; i < closes.length; i++) {
      const delta = closes[i] - closes[i - 1];
      const gain = delta > 0 ? delta : 0;
      const loss = delta < 0 ? Math.abs(delta) : 0;

      avgGain = (avgGain * (p - 1) + gain) / p;
      avgLoss = (avgLoss * (p - 1) + loss) / p;

      const rs = avgLoss === 0 ? 100 : avgGain / avgLoss;
      rsi.push(100 - 100 / (1 + rs));
    }

    return rsi;
  }

  // ── EMA Calculation ──
  calculateEMA(closes: number[], period: number): number[] {
    if (closes.length === 0) return [];
    const ema: number[] = [];
    const multiplier = 2 / (period + 1);

    // Start with SMA for the first value
    let sum = 0;
    for (let i = 0; i < Math.min(period, closes.length); i++) {
      sum += closes[i];
    }
    ema.push(sum / Math.min(period, closes.length));

    for (let i = 1; i < closes.length; i++) {
      if (i < period) {
        // Still building up SMA
        sum += closes[i];
        ema.push(sum / (i + 1));
      } else {
        ema.push((closes[i] - ema[i - 1]) * multiplier + ema[i - 1]);
      }
    }

    return ema;
  }

  // ── Support / Resistance ──
  calculateSupportResistance(candles: CandleData[], lookback?: number): SRLevels {
    const lb = lookback || config.strategy.SR_LOOKBACK;
    const recent = candles.slice(-lb);

    if (recent.length < 3) {
      return { support: 0, resistance: 0, pivot: 0, tight_support: 0, tight_resistance: 0 };
    }

    const resistance = Math.max(...recent.map((c) => c.high));
    const support = Math.min(...recent.map((c) => c.low));
    const lastClose = recent[recent.length - 1].close;
    const pivot = (resistance + support + lastClose) / 3;

    // Tighter S/R using std deviation
    const closes = recent.map((c) => c.close);
    const avgClose = closes.reduce((a, b) => a + b, 0) / closes.length;
    const variance = closes.reduce((sum, v) => sum + (v - avgClose) ** 2, 0) / closes.length;
    const stdClose = Math.sqrt(variance);

    return {
      support: Math.round(support * 100) / 100,
      resistance: Math.round(resistance * 100) / 100,
      pivot: Math.round(pivot * 100) / 100,
      tight_support: Math.round((avgClose - stdClose) * 100) / 100,
      tight_resistance: Math.round((avgClose + stdClose) * 100) / 100,
    };
  }

  // ── Volume Spike Detection ──
  detectVolumeSpike(volumes: number[], period?: number): VolumeInfo {
    const p = period || config.strategy.VOL_AVG_PERIOD;
    const recent = volumes.slice(-p);
    const avgVol = recent.reduce((a, b) => a + b, 0) / recent.length;
    const currentVol = volumes[volumes.length - 1];
    const spikeRatio = avgVol > 0 ? currentVol / avgVol : 0;
    const isSpike = spikeRatio >= config.strategy.VOL_SPIKE_MULTIPLIER;

    return {
      is_spike: isSpike,
      current_volume: Math.round(currentVol),
      avg_volume: Math.round(avgVol),
      spike_ratio: Math.round(spikeRatio * 100) / 100,
    };
  }

  // ── Signal Generation ──
  generateSignal(candles: CandleData[]): SignalResponse {
    const minCandles = config.strategy.MIN_CANDLES;

    if (candles.length < minCandles) {
      return this.buildWaitResponse(candles, "Insufficient historical data");
    }

    const closes = candles.map((c) => c.close);
    const volumes = candles.map((c) => c.volume);

    // RSI
    const rsiSeries = this.calculateRSI(closes, config.strategy.RSI_PERIOD);
    const currentRSI = Math.round(rsiSeries[rsiSeries.length - 1] * 100) / 100;
    const prevRSI = Math.round(rsiSeries[rsiSeries.length - 2] * 100) / 100;

    // EMA
    const emaShort = this.calculateEMA(closes, config.strategy.EMA_SHORT_PERIOD);
    const emaLong = this.calculateEMA(closes, config.strategy.EMA_LONG_PERIOD);
    const currentEmaShort = Math.round(emaShort[emaShort.length - 1] * 100) / 100;
    const currentEmaLong = Math.round(emaLong[emaLong.length - 1] * 100) / 100;

    // EMA crossover
    const prevEmaShort = Math.round(emaShort[emaShort.length - 2] * 100) / 100;
    const prevEmaLong = Math.round(emaLong[emaLong.length - 2] * 100) / 100;
    const goldenCross = prevEmaShort <= prevEmaLong && currentEmaShort > currentEmaLong;
    const deathCross = prevEmaShort >= prevEmaLong && currentEmaShort < currentEmaLong;

    // S/R
    const srLevels = this.calculateSupportResistance(candles, config.strategy.SR_LOOKBACK);
    const currentPrice = Math.round(closes[closes.length - 1] * 100) / 100;
    const prevClose = Math.round(closes[closes.length - 2] * 100) / 100;

    const resistanceBreak = currentPrice > srLevels.tight_resistance && prevClose <= srLevels.tight_resistance;
    const supportBreak = currentPrice < srLevels.tight_support && prevClose >= srLevels.tight_support;
    const approachingResistance = currentPrice > srLevels.pivot && currentPrice < srLevels.tight_resistance;
    const approachingSupport = currentPrice < srLevels.pivot && currentPrice > srLevels.tight_support;

    // Volume
    const volumeInfo = this.detectVolumeSpike(volumes, config.strategy.VOL_AVG_PERIOD);
    const volumeIncreasing = volumes[volumes.length - 1] > volumes[volumes.length - 2];

    // ── Signal Logic ──
    let buyScore = 0;
    const buyReasons: string[] = [];

    if (currentRSI > config.strategy.RSI_BUY_THRESHOLD) {
      buyScore += 1;
      buyReasons.push(`RSI bullish (${currentRSI})`);
    }
    if (resistanceBreak || approachingResistance) {
      buyScore += 1;
      buyReasons.push(`Price ${resistanceBreak ? "broke" : "approaching"} resistance (${srLevels.tight_resistance})`);
    }
    if (volumeIncreasing || volumeInfo.is_spike) {
      buyScore += 1;
      buyReasons.push(`Volume ${volumeInfo.is_spike ? "spike" : "increasing"} (${volumeInfo.spike_ratio}x)`);
    }
    if (goldenCross) {
      buyScore += 1;
      buyReasons.push("Golden cross (EMA20 > EMA50)");
    }

    let sellScore = 0;
    const sellReasons: string[] = [];

    if (currentRSI < config.strategy.RSI_SELL_THRESHOLD) {
      sellScore += 1;
      sellReasons.push(`RSI bearish (${currentRSI})`);
    }
    if (supportBreak || approachingSupport) {
      sellScore += 1;
      sellReasons.push(`Price ${supportBreak ? "broke" : "approaching"} support (${srLevels.tight_support})`);
    }
    if (volumeIncreasing || volumeInfo.is_spike) {
      sellScore += 1;
      sellReasons.push(`Volume ${volumeInfo.is_spike ? "spike" : "increasing"} (${volumeInfo.spike_ratio}x)`);
    }
    if (deathCross) {
      sellScore += 1;
      sellReasons.push("Death cross (EMA20 < EMA50)");
    }

    let signal: "BUY" | "SELL" | "WAIT" = "WAIT";
    if (buyScore >= 2 && buyScore > sellScore) signal = "BUY";
    else if (sellScore >= 2 && sellScore > buyScore) signal = "SELL";

    const isNew = signal !== this._lastSignal;
    const now = new Date();

    const response: SignalResponse = {
      signal,
      is_new: isNew,
      price: currentPrice,
      timestamp: Math.floor(now.getTime() / 1000),
      time: now.toISOString().replace("T", " ").slice(0, 19),
      indicators: {
        rsi: currentRSI,
        rsi_prev: prevRSI,
        ema_short: currentEmaShort,
        ema_long: currentEmaLong,
        golden_cross: goldenCross,
        death_cross: deathCross,
      },
      support_resistance: srLevels,
      volume: volumeInfo,
      strength: Math.max(buyScore, sellScore),
      reasons: signal === "BUY" ? buyReasons : signal === "SELL" ? sellReasons : ["No clear pattern detected"],
      buy_score: buyScore,
      sell_score: sellScore,
    };

    // Track signal changes
    if (isNew && signal !== "WAIT") {
      this._signalHistory.unshift(response);
      if (this._signalHistory.length > this._maxHistory) {
        this._signalHistory = this._signalHistory.slice(0, this._maxHistory);
      }
      console.log(`[SIGNAL] NEW: ${signal} @ ₹${currentPrice} | RSI=${currentRSI} | ${response.reasons.join(", ")}`);
    }

    this._lastSignal = signal;
    return response;
  }

  private buildWaitResponse(candles: CandleData[], reason: string): SignalResponse {
    const now = new Date();
    return {
      signal: "WAIT",
      is_new: false,
      price: candles.length > 0 ? candles[candles.length - 1].close : 0,
      timestamp: Math.floor(now.getTime() / 1000),
      time: now.toISOString().replace("T", " ").slice(0, 19),
      indicators: { rsi: 50, rsi_prev: 50, ema_short: 0, ema_long: 0, golden_cross: false, death_cross: false },
      support_resistance: { support: 0, resistance: 0, pivot: 0, tight_support: 0, tight_resistance: 0 },
      volume: { is_spike: false, current_volume: 0, avg_volume: 0, spike_ratio: 0 },
      strength: 0,
      reasons: [reason],
      buy_score: 0,
      sell_score: 0,
    };
  }

  getSignalHistory(): SignalResponse[] {
    return this._signalHistory;
  }
}

// Global strategy engine instance
export const strategyEngine = new StrategyEngine();
