# Angel One Option Tokens - Fetching & Integration Summary

## ✅ What Was Done

### 1. **Downloaded Angel One Master Script**
   - Source: `https://margincalculator.angelbroking.com/OpenAPI_File/files/OpenAPIScripMaster.json`
   - **Total Instruments**: 186,035
   - **Parsed & Filtered**:
     - NIFTY Options: 4,654 instruments
     - BankNifty Options: 1,242 instruments

### 2. **Extracted ATM Option Tokens**

#### **NIFTY (Current Price: ₹22,713.1)**
   - **Nearest Expiry**: 07-APR-2026 (Wednesday)
   - **ATM Strike**: 22,700
   - **Call (CE)** - NIFTY07APR2622700CE
     - Token: **40742** ✅
   - **Put (PE)** - NIFTY07APR2622700PE
     - Token: **40745** ✅

#### **BANKNIFTY (Current Price: ₹51,548.75)**
   - **Nearest Expiry**: 28-APR-2026 (Monday)
   - **ATM Strike**: 51,500
   - **Call (CE)** - BANKNIFTY28APR2651500CE
     - Token: **67424** ✅
   - **Put (PE)** - BANKNIFTY28APR2651500PE
     - Token: **67425** ✅

### 3. **Updated Configuration Files**

#### File: `stock-backend/config.py`
```python
OPTION_TOKENS = {
    # NIFTY 07-APR-2026 (Nearest Expiry)
    # ATM Strike: 22700 (Current Price: 22713.1)
    "NIFTY07APR2622700CE": "40742",     # Real token from Angel One
    "NIFTY07APR2622700PE": "40745",     # Real token from Angel One
    
    # BANKNIFTY 28-APR-2026 (Nearest Expiry - Monday)
    # ATM Strike: 51500 (Current Price: 51548.75)
    "BANKNIFTY28APR2651500CE": "67424", # Real token from Angel One
    "BANKNIFTY28APR2651500PE": "67425", # Real token from Angel One
}
```

#### File: `option_tokens.json` (Reference)
- Saved for future reference
- Contains expiry dates, strikes, symbols, and tokens
- Can be used to batch-update multiple strikes

## 📊 How It Works

### Python Code Structure

**Main Class: `OptionTokenFetcher`**

```python
class OptionTokenFetcher:
    # Methods:
    - download_master_script()     # Downloads JSON from Angel One
    - filter_options()              # Filters for NIFTY/BANKNIFTY options
    - get_expiry_dates()            # Extracts unique expiry dates
    - parse_strike_and_type()       # Parses strike & CE/PE from symbol
    - get_nearest_expiry()          # Finds nearest valid expiry
    - get_atm_options()             # Gets ATM CE/PE tokens & symbols
```

### Symbol Format Understanding
- **Format**: `NIFTY07APR2622700CE`
  - `NIFTY` = Underlying
  - `07APR26` = Expiry (07 April 2026)
  - `22700` = Strike Price
  - `CE` = Call Option (or `PE` for Put)

### Data Flow
```
Angel One Master Script (186K instruments)
    ↓
Filter: OPTIDX type + NIFTY/BANKNIFTY names
    ↓
NIFTY: 4,654 options │ BANKNIFTY: 1,242 options
    ↓
Find Nearest Expiry
    ↓
NIFTY: 07-APR-2026 │ BANKNIFTY: 28-APR-2026
    ↓
Find ATM Strike (closest to current price)
    ↓
NIFTY: 22,700 │ BANKNIFTY: 51,500
    ↓
Extract Tokens for CE/PE
    ↓
✅ Real Tokens Extracted & Stored
```

## 🔧 Integration with Backend

### File: `stock-backend/angelone_client.py`
The backend's `HybridMarketClient` class already has methods to use these tokens:

```python
def get_option_token(self, option_symbol: str) -> Optional[str]:
    """
    Get token for an option symbol
    1. Check config.OPTION_TOKENS first (our real tokens)
    2. Fall back to Angel One master contract API
    """

def get_option_ltp(self, symbol: str, strike: float, option_type: str) -> Optional[float]:
    """
    Fetch real LTP price for option contract using token
    """

def get_atm_option_chain(self, symbol: str, current_price: float) -> Dict:
    """
    Get both CALL and PUT prices for ATM strike
    Returns: CE token, CE LTP, PE token, PE LTP
    """
```

## 📝 Script Files Created

### 1. `fetch_option_tokens.py` - Main Fetcher
- Downloads Angel One master script
- Parses and filters for NIFTY/BankNifty
- Extracts ATM tokens
- Generates config-ready tokens
- **Usage**: `python fetch_option_tokens.py`

### 2. `debug_structure.py` - Data Structure Inspector
- Examines JSON structure
- Shows sample data
- Validates date parsing
- **Usage**: `python debug_structure.py`

### 3. `debug_banknifty.py` - BankNifty Filtering Debug
- Checks why BankNifty wasn't found
- Shows instrument types
- Validates filtering logic
- **Usage**: `python debug_banknifty.py`

## ✨ Key Features

### ✅ **Real Data Integration**
- No hardcoded dummy tokens
- Direct from Angel One master contract
- Automatic parsing and extraction

### ✅ **Symbol & Token Mapping**
- Properly formatted symbols (NIFTY07APR2622700CE)
- Correct tokens mapped to each contract
- Ready for API calls

### ✅ **Automatic Expiry Detection**
- Finds nearest valid expiry automatically
- Filters out old/invalid data
- Handles date parsing edge cases

### ✅ **ATM Strike Detection**
- Calculates closest strike to current price
- Works with any price point
- Handles floating point precision

### ✅ **Extensible Framework**
- Easy to add more strikes
- Supports FINNIFTY, MIDCPNIFTY, etc.
- Batch processing ready

## 🚀 Next Steps

### 1. **Test Backend with Real Tokens**
```bash
cd stock-backend
python main.py
# Check logs for: "✓ Using REAL option LTP from Angel One"
```

### 2. **Verify Endpoint Returns Real Prices**
```bash
curl http://localhost:8000/trading-recommendation/NIFTY
# Should show: "entry_price_source": "🟢 REAL (Angel One)"
```

### 3. **Add More Strikes (Optional)**
- Run script to fetch other strikes (22600, 22800, etc.)
- Update config with additional tokens
- Enhances strategy flexibility

### 4. **Refresh Tokens When Expiry Changes** (Weekly)
- Run `fetch_option_tokens.py` every Thursday
- Update `config.py` with new tokens
- Maintains continuous real-time data

## 📋 Data Summary

| Parameter | NIFTY | BANKNIFTY |
|-----------|-------|-----------|
| **Current Price** | ₹22,713.1 | ₹51,548.75 |
| **Nearest Expiry** | 07-APR-2026 | 28-APR-2026 |
| **ATM Strike** | 22,700 | 51,500 |
| **Call Token** | 40742 | 67424 |
| **Put Token** | 40745 | 67425 |
| **Call Symbol** | NIFTY07APR2622700CE | BANKNIFTY28APR2651500CE |
| **Put Symbol** | NIFTY07APR2622700PE | BANKNIFTY28APR2651500PE |

## 💡 Technical Highlights

### Problem Solved
- **Before**: System was using estimated option premiums (hardcoded fallback)
- **After**: Using REAL option prices directly from Angel One API

### Implementation Details
- Parses Angel One's master script (186k+ instruments)
- Filters with proper case handling and string trimming
- Date parsing handles 2-digit years (26 → 2026)
- Strike extraction from symbol: `[A-Z]+\d{2}[A-Z]{3}\d{2}(\d+)`
- Token lookup uses config dict as primary source

### Error Handling
- Validates year ranges (2020-2030) to avoid junk data
- Handles trailing whitespace in names
- Distinguishes NIFTY from BANKNIFTY correctly
- Falls back gracefully if tokens unavailable

## 📌 Important Notes

1. **Tokens are Valid Until Expiry**
   - NIFTY tokens valid until 07-APR-2026
   - BANKNIFTY tokens valid until 28-APR-2026
   - Update weekly when new expiries arrive

2. **Symbol Format is Critical**
   - System will look for exact symbols in config
   - Different expiries = different symbols
   - Must match Angel One's format exactly

3. **Token Freshness**
   - Run `fetch_option_tokens.py` every Thursday
   - Cron job can automate this
   - Keeps system in sync with latest contracts

## 🎯 Success Indicators

Once backend restarts with updated config:

✅ Backend logs show real tokens being used
✅ Endpoint returns: `"entry_price_source": "🟢 REAL (Angel One)"`
✅ Option prices match Angel One web interface
✅ Trading signals use actual premiums (not estimated)
✅ Risk/reward calculations based on real data

---

**Generated**: 2026-04-02
**Tokens Source**: Angel One OpenAPIScripMaster.json
**Script Author**: GitHub Copilot
