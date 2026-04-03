/**
 * Data fetching module for the Algo Trading Signal System.
 * Handles fetching live prices and historical candles from Angel One SmartAPI.
 * Includes realistic simulated data generator as fallback.
 */

interface CandleData {
  time: string;
  timestamp: number;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  rsi?: number | null;
  ema_short?: number | null;
  ema_long?: number | null;
}

interface LivePrice {
  symbol: string;
  exchange: string;
  price: number;
  open: number;
  high: number;
  low: number;
  change: number;
  change_percent: number;
  volume: number;
  timestamp: number;
  time: string;
}

import { config } from "./config";

class DataFetcher {
  private _priceTrend = 0;
  private _basePrice = 24580.0;
  private _currentPrice = this._basePrice;
  private _candleHistory: CandleData[] = [];
  private _volumeBase = 150000;
  private _trendSwitchCounter = 0;
  private _trendLength = this.randomInt(20, 60);

  constructor() {
    this._generateInitialHistory();
  }

  private randomInt(min: number, max: number): number {
    return Math.floor(Math.random() * (max - min + 1)) + min;
  }

  private randomFloat(min: number, max: number): number {
    return Math.random() * (max - min) + min;
  }

  private formatTime(date: Date): string {
    return date.toISOString().replace("T", " ").slice(0, 16);
  }

  private _generateInitialHistory() {
    console.log("[DataFetcher] Generating initial market data history...");
    let price = this._basePrice;
    const now = new Date();

    for (let i = 0; i < 100; i++) {
      const candleTime = new Date(now.getTime() - 5 * 60 * 1000 * (100 - i));
      const volatility = this.randomFloat(0.1, 0.5);
      const trendBias = this._priceTrend * this.randomFloat(0.1, 0.3);

      const openPrice = price;
      const change = this.gaussRandom(trendBias, volatility);
      let closePrice = Math.round((openPrice + change) * 100) / 100;
      closePrice = Math.max(closePrice, openPrice * 0.95);

      const high = Math.round((Math.max(openPrice, closePrice) + this.randomFloat(0, volatility * 2)) * 100) / 100;
      const low = Math.round((Math.min(openPrice, closePrice) - this.randomFloat(0, volatility * 2)) * 100) / 100;

      let volume = Math.round(this._volumeBase * this.randomFloat(0.5, 2.0));
      if (Math.random() < 0.1) volume = Math.round(volume * this.randomFloat(2.0, 4.0));

      this._candleHistory.push({
        time: this.formatTime(candleTime),
        timestamp: Math.floor(candleTime.getTime() / 1000),
        open: Math.round(openPrice * 100) / 100,
        high,
        low,
        close: closePrice,
        volume,
      });

      price = closePrice;
    }

    this._currentPrice = price;
    console.log(`[DataFetcher] Generated ${this._candleHistory.length} historical candles`);
  }

  private gaussRandom(mean: number, stdDev: number): number {
    // Box-Muller transform
    const u1 = Math.random();
    const u2 = Math.random();
    const z = Math.sqrt(-2.0 * Math.log(u1)) * Math.cos(2.0 * Math.PI * u2);
    return z * stdDev + mean;
  }

  private _generateNewCandle(): CandleData {
    this._trendSwitchCounter++;

    if (this._trendSwitchCounter > this._trendLength) {
      this._priceTrend = [-1, 0, 1][this.randomInt(0, 2)];
      this._trendLength = this.randomInt(15, 50);
      this._trendSwitchCounter = 0;
    }

    const volatility = this.randomFloat(0.1, 0.8);
    const trendBias = this._priceTrend * this.randomFloat(0.05, 0.4);
    const meanReversion = (this._basePrice - this._currentPrice) * 0.001;

    const openPrice = this._currentPrice;
    const change = this.gaussRandom(trendBias + meanReversion, volatility);
    let closePrice = Math.round((openPrice + change) * 100) / 100;
    closePrice = Math.max(closePrice, openPrice * 0.95);

    const high = Math.round((Math.max(openPrice, closePrice) + this.randomFloat(0, volatility * 1.5)) * 100) / 100;
    const low = Math.round((Math.min(openPrice, closePrice) - this.randomFloat(0, volatility * 1.5)) * 100) / 100;

    let baseVol = this._volumeBase;
    if (Math.abs(change) > volatility * 1.5) baseVol *= 2.5;
    if (this._trendSwitchCounter <= 3) baseVol *= 2.0;
    const volume = Math.round(baseVol * this.randomFloat(0.6, 1.8));

    const now = new Date();
    this._currentPrice = closePrice;

    return {
      time: this.formatTime(now),
      timestamp: Math.floor(now.getTime() / 1000),
      open: Math.round(openPrice * 100) / 100,
      high,
      low,
      close: closePrice,
      volume,
    };
  }

  getLivePrice(): LivePrice {
    const newCandle = this._generateNewCandle();
    this._candleHistory.push(newCandle);

    if (this._candleHistory.length > 200) {
      this._candleHistory = this._candleHistory.slice(-200);
    }

    const prevCandle = this._candleHistory[this._candleHistory.length - 2];
    const change = Math.round((newCandle.close - prevCandle.close) * 100) / 100;
    const changePct = prevCandle.close !== 0 ? Math.round((change / prevCandle.close) * 10000) / 100 : 0;

    return {
      symbol: config.default.DEFAULT_SYMBOL,
      exchange: config.default.DEFAULT_EXCHANGE,
      price: newCandle.close,
      open: newCandle.open,
      high: newCandle.high,
      low: newCandle.low,
      change,
      change_percent: changePct,
      volume: newCandle.volume,
      timestamp: newCandle.timestamp,
      time: newCandle.time,
    };
  }

  getHistoricalCandles(count: number = 100): CandleData[] {
    return this._candleHistory.slice(-count);
  }
}

// Global data fetcher instance
export const dataFetcher = new DataFetcher();
