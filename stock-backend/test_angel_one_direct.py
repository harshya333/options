"""
Real Angel One Option Chain Fetcher
Fetches actual NIFTY/BANKNIFTY prices from Angel One API
"""
import sys
sys.path.insert(0, '.')

from angelone_client import market
import config

# Test getting NIFTY spot price from Angel One
print("Testing Angel One price fetch...\n")

# Try different symbol formats
symbols_to_test = [
    ("NIFTY", config.INSTRUMENTS.get("NIFTY")),
    ("BANKNIFTY", config.INSTRUMENTS.get("BANKNIFTY")),
]

for symbol_name, instrument in symbols_to_test:
    if instrument:
        print(f"Testing {symbol_name}:")
        print(f"  Symbol: {instrument['symbol']}")
        print(f"  Token: {instrument['token']}")
        print(f"  Exchange: {instrument['exchange']}")
        
        ltp_data = market.get_ltp(symbol_name)
        if ltp_data:
            print(f"  ✅ LTP: {ltp_data}")
        else:  
            print(f"  ❌ No data returned")
        print()
