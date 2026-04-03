#!/usr/bin/env python
"""Quick test to check INFY signal with trend filtering"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "stock-backend"))

from angelone_client import market
import config
import json

# Login
market.login()

# Get INFY data
print("Fetching INFY data...")
candles = market.get_historical_data("INFY", days=90)

if candles:
    print(f"✓ Got {len(candles)} candles for INFY")
    
    # Get full signal
    from strategy import strategy
    analysis = strategy.analyze(candles)
    
    print("\n" + "="*60)
    print(f"SIGNAL: {analysis['signal']}")
    print(f"SCORE: {analysis['score']}")
    print(f"CONFIDENCE: {analysis['confidence']}%")
    print("\n📈 INDICATORS:")
    print(f"   Recent Trend: {analysis.get('indicators', {}).get('recent_trend', 'N/A')}")
    print(f"   Long-Term Trend: {analysis.get('indicators', {}).get('longterm_trend', 'N/A')}")
    print(f"   EMA 20: ₹{analysis.get('indicators', {}).get('ema_short', 'N/A')}")
    print(f"   EMA 50: ₹{analysis.get('indicators', {}).get('ema_long', 'N/A')}")
    print(f"   EMA 200: ₹{analysis.get('indicators', {}).get('ema_200', 'N/A')}")
    print(f"   Price vs EMA50: ₹{analysis.get('indicators', {}).get('price_vs_ema50', 'N/A')}")
    print(f"   Price vs EMA200: ₹{analysis.get('indicators', {}).get('price_vs_ema200', 'N/A')}")
    print(f"   RSI: {analysis.get('indicators', {}).get('rsi', 'N/A')}")
    print(f"   MACD Signal: {analysis.get('indicators', {}).get('macd_signal_str', 'N/A')}")
    
    print("\n📋 REASONS:")
    for reason in analysis['reasons'][:5]:
        print(f"   • {reason}")
    
    print("\n" + "="*60)
else:
    print("✗ Failed to get INFY data")
