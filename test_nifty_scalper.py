#!/usr/bin/env python
"""Test NIFTY signal with scalper-optimized strategy"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "stock-backend"))

from angelone_client import market
import config

# Login
market.login()

# Get NIFTY data
print("Testing NIFTY with scalper logic...\n")
candles = market.get_historical_data("NIFTY", days=90)

if candles:
    print(f"✓ Got {len(candles)} candles for NIFTY")
    
    # Get last 5 candles to show recent movement
    print("\n📊 Recent Price Action (Last 5 candles):")
    for i in range(-5, 0):
        c = candles[i]
        print(f"  Candle {i+6}: O={c[1]:.2f}, H={c[2]:.2f}, L={c[3]:.2f}, C={c[4]:.2f}")
    
    # Get full signal
    from strategy import strategy
    analysis = strategy.analyze(candles)
    
    print("\n" + "="*70)
    print(f"🎯 SIGNAL: {analysis['signal']}")
    print(f"📈 SCORE: {analysis['score']}")
    print(f"💪 CONFIDENCE: {analysis['confidence']}%")
    print("="*70)
    
    print("\n📋 INDICATORS:")
    indicators = analysis.get('indicators', {})
    print(f"   Recent Trend: {indicators.get('recent_trend', 'N/A')}")
    print(f"   Price: ₹{analysis.get('price', {}).get('current', 'N/A')}")
    print(f"   Change: {analysis.get('price', {}).get('change_percent', 'N/A')}%")
    print(f"   EMA20 (Short): ₹{indicators.get('ema_short', 'N/A')}")
    print(f"   RSI: {indicators.get('rsi', 'N/A')}")
    print(f"   MACD: {indicators.get('macd_signal_str', 'N/A')}")
    print(f"   Stochastic: {indicators.get('stochastic_signal', 'N/A')}")
    
    print("\n⚡ REASONS (Why this signal):")
    for reason in analysis['reasons'][:8]:
        print(f"   • {reason}")
    
    print("\n" + "="*70)
else:
    print("✗ Failed to get NIFTY data")
