#!/usr/bin/env python
"""Test improved strategy with mock data"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "stock-backend"))

from strategy_5min import OptionsStrategy5Min

def create_mock_candles(base_price, num_candles, trend='bullish', volatility=1.0):
    """Create mock candles for testing"""
    import random
    candles = []
    price = base_price
    
    for i in range(num_candles):
        # Determine direction
        if trend == 'bullish':
            direction = random.uniform(0.3, 0.7)  # Bias upward
        elif trend == 'bearish':
            direction = random.uniform(-0.7, -0.3)  # Bias downward
        else:
            direction = random.uniform(-0.5, 0.5)  # Neutral
        
        volatility_today = volatility * random.uniform(0.8, 1.2)
        
        open_price = price
        close_price = price * (1 + direction * volatility_today / 100)
        high_price = max(open_price, close_price) * (1 + abs(volatility_today) / 200)
        low_price = min(open_price, close_price) * (1 - abs(volatility_today) / 200)
        volume = random.uniform(1000000, 5000000)
        
        candles.append([
            i,  # timestamp/index
            open_price,
            high_price,
            low_price,
            close_price,
            volume
        ])
        
        price = close_price
    
    return candles

# Test cases
strategy = OptionsStrategy5Min()

print("=" * 70)
print("STRATEGY IMPROVEMENT TEST - Signal Distribution")
print("=" * 70)

# Test 1: Bullish trend with good volatility
print("\n✅ TEST 1: BULLISH TREND (30 candles)")
bullish_candles = create_mock_candles(50000, 30, trend='bullish', volatility=1.2)
result = strategy.analyze_5min(bullish_candles)
print(f"Signal: {result['signal']}")
print(f"Score: {result['score']}")
print(f"Confidence: {result['confidence']:.0f}%")
print(f"Volatility: {result['volatility']} ({result['volatility_pct']:.2f}%)")
print(f"Reasons: {result['reasons']}")

# Test 2: Bearish trend
print("\n❌ TEST 2: BEARISH TREND (30 candles)")
bearish_candles = create_mock_candles(50000, 30, trend='bearish', volatility=1.2)
result = strategy.analyze_5min(bearish_candles)
print(f"Signal: {result['signal']}")
print(f"Score: {result['score']}")
print(f"Confidence: {result['confidence']:.0f}%")
print(f"Volatility: {result['volatility']} ({result['volatility_pct']:.2f}%)")
print(f"Reasons: {result['reasons']}")

# Test 3: Neutral/Choppy market (low volatility)
print("\n⚖️  TEST 3: NEUTRAL (30 candles, low volatility)")
choppy_candles = create_mock_candles(50000, 30, trend='neutral', volatility=0.3)
result = strategy.analyze_5min(choppy_candles)
print(f"Signal: {result['signal']}")
print(f"Score: {result['score']}")
print(f"Confidence: {result['confidence']:.0f}%")
print(f"Volatility: {result['volatility']} ({result['volatility_pct']:.2f}%)")
print(f"Reasons: {result['reasons']}")

# Test 4: Mixed trend (should be HOLD)
print("\n↔️  TEST 4: MIXED SIGNALS (30 candles)")
mixed_candles = create_mock_candles(50000, 30, trend='neutral', volatility=1.0)
result = strategy.analyze_5min(mixed_candles)
print(f"Signal: {result['signal']}")
print(f"Score: {result['score']}")
print(f"Confidence: {result['confidence']:.0f}%")
print(f"Volatility: {result['volatility']} ({result['volatility_pct']:.2f}%)")
print(f"Reasons: {result['reasons']}")

print("\n" + "=" * 70)
print("SUMMARY: Strategy now accepts 1+ confirming signals")
print("- More BUY/SELL opportunities")
print("- Still filtered by volatility and trend confluence")
print("=" * 70)
