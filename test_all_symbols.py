#!/usr/bin/env python3
"""
Comprehensive Stock Signal Test - All symbols with intraday momentum
"""
import sys
sys.path.insert(0, 'stock-backend')

from angelone_client import market
from strategy import strategy
import config
import yfinance as yf
from datetime import datetime

symbols_config = {
    "^NSEI": "NIFTY",
    "^NSEBANK": "BANKNIFTY",
    "RELIANCE.NS": "RELIANCE",
    "TCS.NS": "TCS",
    "INFY.NS": "INFY",
    "HDFCBANK.NS": "HDFCBANK",
    "ICICIBANK.NS": "ICICIBANK",
    "SBIN.NS": "SBIN",
    "ITC.NS": "ITC",
    "HINDUNILVR.NS": "HINDUNILVR",
    "BAJFINANCE.NS": "BAJFINANCE",
}

print("\n" + "=" * 120)
print("📊 COMPREHENSIVE STOCK SIGNAL TEST - INTRADAY MOMENTUM DETECTION")
print("=" * 120)
print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

results = []

for symbol, name in symbols_config.items():
    try:
        tickers = yf.Tickers(symbol)
        hist_df = tickers.tickers[symbol].history(period='3mo')
        
        if hist_df.empty:
            print(f"⚠️  {name:12} - No data available")
            continue
        
        # Build candles
        candles = []
        for idx, row in hist_df.iterrows():
            candles.append([
                idx.timestamp(),
                float(row['Open']),
                float(row['High']),
                float(row['Low']),
                float(row['Close']),
                float(row['Volume'])
            ])
        
        # Get LTP from Angel One
        ltp_data = market.get_ltp(symbol)
        if ltp_data:
            current_ltp = float(ltp_data["ltp"])
            if len(candles) > 0:
                candles[-1][4] = current_ltp
                candles[-1][2] = max(float(candles[-1][2]), current_ltp)
                candles[-1][3] = min(float(candles[-1][3]), current_ltp)
        
        # Analyze
        signal_data = strategy.analyze(candles)
        
        # Calculate intraday momentum
        if len(candles) >= 1:
            current_candle = candles[-1]
            candle_open = float(current_candle[1])
            candle_close = float(current_candle[4])
            candle_change_pct = ((candle_close - candle_open) / candle_open * 100) if candle_open != 0 else 0
        else:
            candle_change_pct = 0
        
        # Determine signal emoji
        signal_em = "🔴" if signal_data['signal'] in ["STRONG_SELL", "SELL"] else \
                   "🟢" if signal_data['signal'] in ["STRONG_BUY", "BUY"] else \
                   "🟡"
        
        # Get intraday direction
        intraday_dir = "📈" if candle_change_pct > 0 else "📉" if candle_change_pct < 0 else "➡️"
        
        result_line = f"{signal_em} {name:12} │ {signal_data['signal']:12} │ Score: {signal_data['score']:+4.0f} │ {intraday_dir} Intraday: {candle_change_pct:+.2f}%"
        results.append((name, signal_data['score'], candle_change_pct))
        print(result_line)
        
    except Exception as e:
        print(f"⚠️  {name:12} - Error: {str(e)[:40]}")

print("\n" + "=" * 120)
print("📈 ANALYSIS SUMMARY")
print("=" * 120)

# Sort by score
results.sort(key=lambda x: x[1], reverse=True)

print("\n🏆 Ranked by Signal Score:")
for i, (name, score, intraday) in enumerate(results[:5], 1):
    intraday_indicator = "✅ UP" if intraday > 0.3 else "⚠️ DOWN" if intraday < -0.3 else "➡️ FLAT"
    print(f"  {i}. {name:12} - Score {score:+4.0f} │ {intraday_indicator} {intraday:+.2f}%")

print("\n💰 Best Risk/Reward (Score > 30 with intraday UP):")
buys = [r for r in results if r[1] > 30 and r[2] > 0.3]
for i, (name, score, intraday) in enumerate(buys[:3], 1):
    print(f"  {i}. {name:12} - Score {score:+4.0f}, Session UP {intraday:+.2f}% 🎯")

print("\n⚠️  Caution Signals (Score < -30 with intraday DOWN):")
sells = [r for r in results if r[1] < -30 and r[2] < -0.3]
for i, (name, score, intraday) in enumerate(sells[:3], 1):
    print(f"  {i}. {name:12} - Score {score:+4.0f}, Session DOWN {intraday:+.2f}% 🛑")

print("\n" + "=" * 120 + "\n")
