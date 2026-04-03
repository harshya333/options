"""Debug script to test Angel One option token fetching"""
import sys
sys.path.insert(0, 'stock-backend')

from angelone_client import market
import json
from datetime import datetime, timedelta

print("=" * 60)
print("Testing Angel One Option Token Fetching")
print("=" * 60)

# Ensure we're connected
if not market.ensure_connected():
    print("❌ Failed to connect to Angel One")
    sys.exit(1)

print("✓ Connected to Angel One")
print()

# Get next Thursday
next_thurs = market._get_next_thursday()
print(f"Next Thursday expiry: {next_thurs.strftime('%d-%b-%Y')}")
print()

# Build option symbols
print("Building option symbols...")
nifty_call = market.build_option_symbol("NIFTY", 22700, "CE")
nifty_put = market.build_option_symbol("NIFTY", 22700, "PE")
print(f"  NIFTY Call: {nifty_call}")
print(f"  NIFTY Put: {nifty_put}")
print()

# Try fetching option tokens
print("Attempting to fetch option tokens from Angel One...")
print("(This will try to call the getOptionChain endpoint)")
print()

tokens = market.fetch_option_tokens("NIFTY")

print()
print("=" * 60)
if tokens:
    print(f"✓ Got {len(tokens)} tokens!")
    print()
    for symbol, token in list(tokens.items())[:10]:
        print(f"  {symbol}: {token}")
    print()
    if len(tokens) > 10:
        print(f"  ... and {len(tokens) - 10} more")
else:
    print("✗ No tokens returned")
    print()
    print("This likely means:")
    print("  1. The endpoint doesn't exist or the API response format is different")
    print("  2. Angel One master contracts are returned in a different format")
    print("  3. We need to use a different approach to get option tokens")
    print()
    print("Next steps:")
    print("  - Check Angel One API documentation for correct endpoint")
    print("  - Use hardcoded tokens from Angel One for common strikes")
    print("  - Or implement scraping from Angel One Web interface")

print("=" * 60)
