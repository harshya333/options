#!/usr/bin/env python3
"""Test Angel One LTP fetching"""
import sys
sys.path.insert(0, 'stock-backend')

from angelone_client import market
import time

print("Testing Angel One LTP fetching...")
print()

# Test NIFTY
print("Testing NIFTY...")
ltp_data = market.get_ltp("NIFTY")
print(f"Result: {ltp_data}")
print()

# Test BANKNIFTY
print("Testing BANKNIFTY...")
ltp_data = market.get_ltp("BANKNIFTY")
print(f"Result: {ltp_data}")
print()

print("Done!")
