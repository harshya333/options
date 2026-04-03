#!/usr/bin/env python
"""Detailed NIFTY50 analysis - debug why signals are wrong"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "stock-backend"))

from angelone_client import market
import config

# Login
market.login()

# Get NIFTY50 data
print("=" * 80)
print("🔍 DETAILED NIFTY50 ANALYSIS - DEBUG MODE")
print("=" * 80)

candles = market.get_historical_data("NIFTY", days=90)

if candles:
    print(f"\n✓ Got {len(candles)} candles for NIFTY50\n")
    
    # Analyze last 10 candles
    print("📊 LAST 10 CANDLES (Close prices):")
    print("-" * 80)
    for i in range(-10, 0):
        c = candles[i]
        close = c[4]
        # Show price change vs previous
        if i > -10:
            prev_close = candles[i-1][4]
            change = close - prev_close
            direction = "↑" if change > 0 else "↓" if change < 0 else "→"
        else:
            direction = "~"
        print(f"  Candle {i+11}: C={close:8.2f}  {direction}  O={c[1]:8.2f}  H={c[2]:8.2f}  L={c[3]:8.2f}")
    
    # Manual momentum calculation
    print("\n" + "=" * 80)
    print("⚡ MOMENTUM CALCULATION (What system sees):")
    print("-" * 80)
    closes = [float(c[4]) for c in candles]
    
    # Last candle
    last_close = closes[-1]
    prev_close = closes[-2]
    prev_prev_close = closes[-3]
    
    last_change = last_close - prev_close
    prev_change = prev_close - prev_prev_close
    
    print(f"Price now:            {last_close:8.2f}")
    print(f"Price yesterday:      {prev_close:8.2f}")
    print(f"Price 2 days ago:     {prev_prev_close:8.2f}")
    print(f"\nLast candle change:   {last_change:+8.2f}  {'↑ UP' if last_change > 0 else '↓ DOWN'}")
    print(f"Previous candle:      {prev_change:+8.2f}  {'↑ UP' if prev_change > 0 else '↓ DOWN'}")
    
    # Determine immediate momentum
    if last_change > 0 and prev_change > 0:
        immediate_momentum = "strong_up"
        print(f"\n✅ IMMEDIATE MOMENTUM: STRONG UP (Both candles up!)")
    elif last_change > 0:
        immediate_momentum = "up"
        print(f"\n✅ IMMEDIATE MOMENTUM: UP (Last candle up)")
    elif last_change < 0 and prev_change < 0:
        immediate_momentum = "strong_down"
        print(f"\n❌ IMMEDIATE MOMENTUM: STRONG DOWN (Both candles down)")
    elif last_change < 0:
        immediate_momentum = "down"
        print(f"\n❌ IMMEDIATE MOMENTUM: DOWN (Last candle down)")
    else:
        immediate_momentum = "neutral"
        print(f"\n⚫ IMMEDIATE MOMENTUM: NEUTRAL (No clear direction)")
    
    # Get full signal
    from strategy import strategy
    analysis = strategy.analyze(candles)
    
    print("\n" + "=" * 80)
    print("🎯 FINAL SIGNAL")
    print("=" * 80)
    print(f"Signal:       {analysis['signal']}")
    print(f"Score:        {analysis['score']}")
    print(f"Confidence:   {analysis['confidence']}%")
    
    indicators = analysis.get('indicators', {})
    print(f"\nEMA20 (Short):        ₹{indicators.get('ema_short', 'N/A')}")
    print(f"Immediate Momentum:   {indicators.get('immediate_momentum', 'N/A')}")
    print(f"RSI:                  {indicators.get('rsi', 'N/A')}")
    print(f"MACD:                 {indicators.get('macd_signal_str', 'N/A')}")
    print(f"Stochastic:           {indicators.get('stochastic_signal', 'N/A')}")
    
    print("\n" + "=" * 80)
    print("💡 WHY THIS SIGNAL?")
    print("=" * 80)
    for reason in analysis['reasons'][:10]:
        print(f"  • {reason}")
    
    print("\n" + "=" * 80)
else:
    print("✗ Failed to get NIFTY50 data")
