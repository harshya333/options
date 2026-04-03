#!/usr/bin/env python3
"""Test yfinance data in endpoints"""
import sys
sys.path.insert(0, 'stock-backend')

from angelone_client import market

print("Testing yfinance data fetching...")
print()

# Test NIFTY
print("Testing NIFTY (^NSEI)...")
candles = market.get_historical_data("^NSEI", days=1)
if candles:
    latest = candles[-1]
    print(f"Last candle close: ₹{latest[4]}")
    print(f"Total candles: {len(candles)}")
else:
    print("No data returned")
print()

# Test BANKNIFTY
print("Testing BANKNIFTY (^NSEBANK)...")
candles = market.get_historical_data("^NSEBANK", days=1)
if candles:
    latest = candles[-1]
    print(f"Last candle close: ₹{latest[4]}")
    print(f"Total candles: {len(candles)}")
else:
    print("No data returned")
print()

print("Done!")
