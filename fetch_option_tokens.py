import json
import requests
from datetime import datetime
from typing import Dict, List, Tuple, Optional
import re

class OptionTokenFetcher:
    """Fetch NIFTY/BankNifty option tokens and symbols from Angel One master script"""
    
    MASTER_SCRIPT_URL = "https://margincalculator.angelbroking.com/OpenAPI_File/files/OpenAPIScripMaster.json"
    
    def __init__(self):
        self.data = None
        self.nifty_instruments = []
        self.banknifty_instruments = []
        
    def download_master_script(self) -> bool:
        """Download the master script JSON from Angel One"""
        try:
            print(f"📥 Downloading master script from Angel One...")
            response = requests.get(self.MASTER_SCRIPT_URL, timeout=30)
            response.raise_for_status()
            
            # Parse JSON
            self.data = response.json()
            print(f"✓ Downloaded successfully! Total instruments: {len(self.data)}")
            return True
            
        except requests.exceptions.RequestException as e:
            print(f"✗ Error downloading: {e}")
            return False
        except json.JSONDecodeError as e:
            print(f"✗ Error parsing JSON: {e}")
            return False
    
    def filter_options(self):
        """Filter NIFTY and BankNifty options"""
        if not self.data:
            print("✗ No data loaded. Call download_master_script() first")
            return
        
        print("\n🔍 Filtering for NIFTY and BankNifty options...")
        
        for instrument in self.data:
            try:
                # Check if it's an option (OPTIDX)
                if instrument.get("instrumenttype") != "OPTIDX":
                    continue
                
                # Get symbol and name
                name = instrument.get("name", "").upper().strip()
                symbol = instrument.get("symbol", "").upper()
                
                # Filter for NIFTY options (but NOT BANKNIFTY)
                if "NIFTY" in name and "NIFTY" in symbol and "BANKNIFTY" not in symbol:
                    self.nifty_instruments.append(instrument)
                
                # Filter for BankNifty options (BANKNIFTY only)
                elif "BANKNIFTY" in name and "BANKNIFTY" in symbol:
                    self.banknifty_instruments.append(instrument)
                    
            except Exception as e:
                continue
        
        print(f"✓ Found {len(self.nifty_instruments)} NIFTY options")
        print(f"✓ Found {len(self.banknifty_instruments)} BankNifty options")
    
    def get_expiry_dates(self, instruments: List[Dict]) -> List[datetime]:
        """Extract unique expiry dates from instruments"""
        expiry_dates = set()
        
        for instrument in instruments:
            try:
                # Symbol format: NIFTY07APR2620750CE
                # Extract date: 07APR26 -> 07-APR-2026
                symbol = instrument.get("symbol", "")
                
                # Pattern: DD MMM YY in symbol (e.g., 07APR26)
                match = re.search(r"([A-Z]+)(\d{2})([A-Z]{3})(\d{2})", symbol)
                if match:
                    underlying, day, month, year = match.groups()
                    # Handle 2-digit year: 26 -> 2026
                    full_year = f"20{year}" if int(year) < 50 else f"20{year}"
                    
                    # Only consider reasonable years (2020-2030)
                    if 2020 <= int(full_year) <= 2030:
                        expiry_str = f"{day}-{month}-{full_year}"
                        expiry = datetime.strptime(expiry_str, "%d-%b-%Y")
                        expiry_dates.add(expiry)
            except:
                continue
        
        return sorted(list(expiry_dates))
    
    def parse_strike_and_type(self, symbol: str) -> Tuple[Optional[float], Optional[str]]:
        """
        Parse strike price and option type (CE/PE) from symbol
        Format: NIFTY07APR2620750CE
        """
        try:
            # Look for CE or PE at the end
            if symbol.endswith("CE"):
                option_type = "CE"
                symbol_without_type = symbol[:-2]
            elif symbol.endswith("PE"):
                option_type = "PE"
                symbol_without_type = symbol[:-2]
            else:
                return None, None
            
            # Remove underlying and date: NIFTY07APR26 -> leaves strike
            # Pattern: [A-Z]+ (underlying) \d{2}[A-Z]{3}\d{2} (date)
            match = re.match(r"[A-Z]+\d{2}[A-Z]{3}\d{2}(\d+)", symbol_without_type)
            if match:
                strike = float(match.group(1))
                return strike, option_type
            
            return None, None
        except:
            return None, None
    
    def get_nearest_expiry(self, instruments: List[Dict]) -> Optional[datetime]:
        """Get the nearest expiry date (excluding past dates)"""
        expiry_dates = self.get_expiry_dates(instruments)
        today = datetime.now()
        
        # Filter for future dates
        future_expiries = [d for d in expiry_dates if d > today]
        
        if future_expiries:
            return future_expiries[0]
        
        return None
    
    def get_atm_options(self, symbol: str, current_price: float) -> Dict:
        """
        Get ATM CE and PE options for given symbol and price
        
        Args:
            symbol: "NIFTY" or "BANKNIFTY"
            current_price: Current price of the index
            
        Returns:
            Dict with CE and PE option details
        """
        # Select appropriate instruments list
        if symbol.upper() == "NIFTY":
            instruments = self.nifty_instruments
        elif symbol.upper() in ["BANKNIFTY", "BANKNIFTY"]:
            instruments = self.banknifty_instruments
        else:
            print(f"✗ Unknown symbol: {symbol}")
            return {}
        
        if not instruments:
            print(f"✗ No instruments found for {symbol}")
            return {}
        
        # Get nearest expiry
        nearest_expiry = self.get_nearest_expiry(instruments)
        if not nearest_expiry:
            print(f"✗ No valid expiry found for {symbol}")
            return {}
        
        print(f"\n📅 Nearest expiry for {symbol}: {nearest_expiry.strftime('%d-%b-%Y')}")
        
        # Filter instruments for this expiry by parsing symbol dates
        expiry_instruments = []
        
        for instrument in instruments:
            symbol_str = instrument.get("symbol", "")
            
            # Parse date from symbol
            match = re.search(r"([A-Z]+)(\d{2})([A-Z]{3})(\d{2})", symbol_str)
            if match:
                underlying, day, month, year = match.groups()
                full_year = f"20{year}" if int(year) < 50 else f"19{year}"
                
                try:
                    expiry_str = f"{day}-{month}-{full_year}"
                    instr_expiry = datetime.strptime(expiry_str, "%d-%b-%Y")
                    
                    # Check if this matches nearest expiry
                    if instr_expiry.date() == nearest_expiry.date():
                        expiry_instruments.append(instrument)
                except:
                    continue
        
        print(f"✓ Found {len(expiry_instruments)} instruments for this expiry")
        
        # Find ATM strike (closest to current price)
        strikes = {}
        for instrument in expiry_instruments:
            symbol_str = instrument.get("symbol", "")
            strike, option_type = self.parse_strike_and_type(symbol_str)
            
            if strike is not None and option_type is not None:
                if strike not in strikes:
                    strikes[strike] = {"CE": None, "PE": None}
                strikes[strike][option_type] = instrument
        
        if not strikes:
            print(f"✗ No strikes found for {symbol}")
            return {}
        
        # Find closest strike to current price
        closest_strike = min(strikes.keys(), key=lambda x: abs(x - current_price))
        print(f"💹 ATM Strike: {closest_strike} (Current Price: {current_price})")
        
        atm_options = strikes[closest_strike]
        
        result = {
            "symbol": symbol,
            "current_price": current_price,
            "expiry": nearest_expiry.strftime("%d-%b-%Y"),
            "atm_strike": closest_strike,
            "call": None,
            "put": None
        }
        
        # Extract CE details
        if atm_options["CE"]:
            ce = atm_options["CE"]
            result["call"] = {
                "symbol": ce.get("symbol"),
                "token": ce.get("token"),
                "name": ce.get("name")
            }
        
        # Extract PE details
        if atm_options["PE"]:
            pe = atm_options["PE"]
            result["put"] = {
                "symbol": pe.get("symbol"),
                "token": pe.get("token"),
                "name": pe.get("name")
            }
        
        return result
    
    def format_output(self, options: Dict) -> str:
        """Format options data for display"""
        if not options:
            return "No options found"
        
        output = f"\n{'='*60}\n"
        output += f"Symbol: {options['symbol']} | Current Price: {options['current_price']}\n"
        output += f"Expiry: {options['expiry']} | ATM Strike: {options['atm_strike']}\n"
        output += f"{'='*60}\n"
        
        if options["call"]:
            call = options["call"]
            output += f"\n🔵 CALL (CE):\n"
            output += f"   Symbol: {call['symbol']}\n"
            output += f"   Token:  {call['token']}\n"
            output += f"   Name:   {call['name']}\n"
        
        if options["put"]:
            put = options["put"]
            output += f"\n🔴 PUT (PE):\n"
            output += f"   Symbol: {put['symbol']}\n"
            output += f"   Token:  {put['token']}\n"
            output += f"   Name:   {put['name']}\n"
        
        output += f"\n{'='*60}\n"
        return output


def main():
    """Main execution"""
    
    fetcher = OptionTokenFetcher()
    
    # Step 1: Download master script
    if not fetcher.download_master_script():
        return
    
    # Step 2: Filter options
    fetcher.filter_options()
    
    # Step 3: Get ATM options for NIFTY (using current price 22713.1)
    print("\n" + "="*60)
    print("NIFTY OPTIONS")
    nifty_options = fetcher.get_atm_options("NIFTY", 22713.1)
    print(fetcher.format_output(nifty_options))
    
    # Step 4: Get ATM options for BankNifty (using current price 51548.75)
    print("\n" + "="*60)
    print("BANKNIFTY OPTIONS")
    banknifty_options = fetcher.get_atm_options("BANKNIFTY", 51548.75)
    print(fetcher.format_output(banknifty_options))
    
    # Step 5: Export to JSON for use in config
    print("\n" + "="*60)
    print("📝 OPTION TOKENS FOR config.py")
    print("="*60)
    
    config_tokens = {}
    
    # Add NIFTY tokens
    if nifty_options and nifty_options.get("call"):
        config_tokens[nifty_options["call"]["symbol"]] = nifty_options["call"]["token"]
    if nifty_options and nifty_options.get("put"):
        config_tokens[nifty_options["put"]["symbol"]] = nifty_options["put"]["token"]
    
    # Add BankNifty tokens
    if banknifty_options and banknifty_options.get("call"):
        config_tokens[banknifty_options["call"]["symbol"]] = banknifty_options["call"]["token"]
    if banknifty_options and banknifty_options.get("put"):
        config_tokens[banknifty_options["put"]["symbol"]] = banknifty_options["put"]["token"]
    
    if config_tokens:
        print("\nAdd these to stock-backend/config.py OPTION_TOKENS dict:\n")
        for symbol, token in config_tokens.items():
            print(f'    "{symbol}": "{token}",')
    
    # Save to JSON file for reference
    with open("option_tokens.json", "w") as f:
        json.dump({
            "nifty": nifty_options,
            "banknifty": banknifty_options,
            "config_dict": config_tokens
        }, f, indent=2, default=str)
    
    print("\n✓ Tokens saved to option_tokens.json")


if __name__ == "__main__":
    main()
