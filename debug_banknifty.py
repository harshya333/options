import json
import requests

print("📥 Downloading master script...")
response = requests.get("https://margincalculator.angelbroking.com/OpenAPI_File/files/OpenAPIScripMaster.json", timeout=30)
data = response.json()

# Check what's in the data for BANKNIFTY
banknifty_all = [x for x in data if "BANKNIFTY" in x.get("name", "").upper() or "BANKNIFTY" in x.get("symbol", "").upper()]
print(f"\n✓ Found {len(banknifty_all)} total entries with 'BANKNIFTY'")

# Check instrument type
banknifty_options = [x for x in banknifty_all if x.get("instrumenttype") == "OPTIDX"]
print(f"✓ Found {len(banknifty_options)} with instrumenttype = OPTIDX")

# Check what instrument types exist for BANKNIFTY
types = set([x.get("instrumenttype") for x in banknifty_all])
print(f"\nBankNifty instrument types: {types}")

# Show sample
print("\nSample BANKNIFTY entries (first 10):\n")
for i, item in enumerate(banknifty_all[:10], 1):
    print(f"{i}. InstrType: {item.get('instrumenttype')} | Symbol: {item.get('symbol')} | Name: {item.get('name')}")
