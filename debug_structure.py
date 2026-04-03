import json
import requests
from datetime import datetime
import re

# Download and examine structure
print("📥 Downloading master script...")
response = requests.get("https://margincalculator.angelbroking.com/OpenAPI_File/files/OpenAPIScripMaster.json", timeout=30)
data = response.json()

# Find NIFTY options
nifty_options = [x for x in data if x.get("instrumenttype") == "OPTIDX" and "NIFTY" in x.get("name", "").upper()]

print(f"\n✓ Found {len(nifty_options)} NIFTY options")

# Show sample of first 10 instruments
print("\n🔍 Sample NIFTY options (first 10):\n")
for i, opt in enumerate(nifty_options[:10], 1):
    print(f"{i}. Symbol: {opt.get('symbol'):<30} | Name: {opt.get('name'):<40} | Token: {opt.get('token')}")

# Check for BankNifty variants
print("\n\n🔍 Looking for BankNifty variants...")
banknifty_variants = [x.get("name", "").upper() for x in data if x.get("instrumenttype") == "OPTIDX"]
banknifty_names = set([name for name in banknifty_variants if "BANK" in name])
print(f"Found {len(banknifty_names)} unique BankNifty names:")
for name in sorted(list(banknifty_names))[:20]:
    print(f"  - {name}")

# Parse dates from NIFTY symbols
print("\n\n📅 Extracting expiry dates from NIFTY options...")
expiry_dates = set()
for opt in nifty_options[:100]:
    symbol = opt.get("symbol", "")
    name = opt.get("name", "")
    # Try multiple date formats
    # Format could be: NIFTY09APR202622700CE
    match = re.search(r"(\d{2})(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)(\d{4})", symbol)
    if match:
        day, month, year = match.groups()
        expiry_str = f"{day}-{month}-{year}"
        expiry_dates.add(expiry_str)
        print(f"Found: {symbol} -> {expiry_str}")
        if len(expiry_dates) >= 5:
            break

print(f"\n✓ Unique expiry dates found: {sorted(expiry_dates)}")
