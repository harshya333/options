import requests
import zipfile
import io
import pandas as pd

# Angel One master contract URL (NSE FO)
URL = "https://margincalculator.angelbroking.com/OpenAPI_File/files/OpenAPIScripMaster.zip"

print("Downloading Angel One master contract...")
r = requests.get(URL)
z = zipfile.ZipFile(io.BytesIO(r.content))

csv_name = [name for name in z.namelist() if name.endswith(".csv")][0]
print(f"Extracting {csv_name}...")

with z.open(csv_name) as f:
    df = pd.read_csv(f)

print(f"Loaded {len(df)} rows.")

# Filter for NIFTY options
nifty_opts = df[(df['Exchange'] == 'NFO') & (df['Symbol'] == 'NIFTY') & (df['Instrument'] == 'OPTIDX')]
print(f"NIFTY options: {len(nifty_opts)}")

# Show a sample
print(nifty_opts[['TradingSymbol','Expiry','StrikePrice','OptionType','Token']].head(10))

# Save filtered contracts for backend use
nifty_opts.to_csv('nifty_options_contracts.csv', index=False)
print("Saved to nifty_options_contracts.csv")
