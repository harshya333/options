"""
Option Chain Analyzer - Extract calls/puts data from Angel One
"""
import logging

logger = logging.getLogger(__name__)

class OptionChainAnalyzer:
    """Analyze option chain data to find ATM strikes and Greeks"""
    
    def __init__(self, market_client):
        self.market = market_client
    
    def get_atm_strike(self, current_price, strike_interval=100):
        """
        Find ATM (At The Money) strike from current price
        
        Args:
            current_price: Current spot price (e.g., 23000 for NIFTY)
            strike_interval: Strike price interval (100 for NIFTY/BANKNIFTY)
        
        Returns:
            ATM strike price (e.g., 23000, 23100, 23200)
        """
        # Round to nearest strike interval
        atm_strike = round(current_price / strike_interval) * strike_interval
        return atm_strike
    
    def get_option_symbols(self, underlying, atm_strike, expiry_date, option_types=['CE', 'PE']):
        """
        Build option symbol from underlying, strike, expiry
        
        Angel One format: 
        - NIFTY25NOV23000CE (NIFTY, 25 Nov expiry, 23000 strike, Call)
        - NIFTY25NOV23000PE (Put)
        
        Args:
            underlying: 'NIFTY' or 'BANKNIFTY'
            atm_strike: Strike price (e.g., 23000)
            expiry_date: Expiry date in format 'DDMMMYY' (e.g., '25NOV' or '02MAY')
            option_types: ['CE'] or ['PE'] or ['CE', 'PE']
        
        Returns:
            List of option symbols
        """
        symbols = []
        for opt_type in option_types:
            symbol = f"{underlying}{expiry_date}{atm_strike}{opt_type}.NS"
            symbols.append(symbol)
        return symbols
    
    def get_ltp_and_iv(self, symbol):
        """
        Get LTP (Last Traded Price) and Greeks for option
        
        Args:
            symbol: Option symbol like 'NIFTY25NOV23000CE.NS'
        
        Returns:
            dict with 'ltp', 'iv', 'greeks' or None if error
        """
        try:
            # Try to get LTP from market data
            ltp_data = self.market.get_ltp(symbol)
            
            if ltp_data:
                return {
                    'symbol': symbol,
                    'ltp': float(ltp_data.get('ltp', 0)),
                    'bid': float(ltp_data.get('bid', 0)),
                    'ask': float(ltp_data.get('ask', 0)),
                    'iv': float(ltp_data.get('iv', 0)),  # Will be 0 if not available
                    'volume': int(ltp_data.get('volume', 0)),
                }
            else:
                return None
        except Exception as e:
            logger.warning(f"Error getting LTP for {symbol}: {e}")
            return None
    
    def get_option_chain_snapshot(self, underlying, current_price, expiry_date):
        """
        Get complete option chain snapshot for given underlying
        
        ATM ± 500 points for NIFTY, ± 1000 for BANKNIFTY
        
        Returns:
            dict with 'calls', 'puts' for each strike
        """
        # Determine strike interval
        strike_interval = 100 if underlying == 'NIFTY' else 100
        
        # Get ATM strike
        atm_strike = self.get_atm_strike(current_price, strike_interval)
        
        # Build strikes around ATM (±5 strikes = ±500 for NIFTY)
        strikes_to_fetch = []
        for i in range(-5, 6):  # -500 to +500
            strike = atm_strike + (i * strike_interval)
            strikes_to_fetch.append(strike)
        
        chain_data = {
            'underlying': underlying,
            'atm_strike': atm_strike,
            'current_price': current_price,
            'expiry': expiry_date,
            'calls': {},
            'puts': {},
            'atm_ce': None,
            'atm_pe': None,
        }
        
        # Fetch each strike
        for strike in strikes_to_fetch:
            ce_symbol = f"{underlying}{expiry_date}{strike}CE.NS"
            pe_symbol = f"{underlying}{expiry_date}{strike}PE.NS"
            
            ce_data = self.get_ltp_and_iv(ce_symbol)
            pe_data = self.get_ltp_and_iv(pe_symbol)
            
            if ce_data:
                chain_data['calls'][strike] = ce_data
                if strike == atm_strike:
                    chain_data['atm_ce'] = ce_data
            
            if pe_data:
                chain_data['puts'][strike] = pe_data
                if strike == atm_strike:
                    chain_data['atm_pe'] = pe_data
        
        return chain_data
    
    def get_atm_recommendation(self, signal, current_price, expiry_date, underlying='NIFTY'):
        """
        Get ATM call/put recommendation based on signal
        
        Args:
            signal: 'BUY', 'SELL', 'HOLD', etc.
            current_price: Current spot price
            expiry_date: Option expiry like '02MAY'
            underlying: 'NIFTY' or 'BANKNIFTY'
        
        Returns:
            dict with recommended option and LTP
        """
        atm_strike = self.get_atm_strike(current_price)
        
        if signal in ['STRONG_BUY', 'BUY']:
            # Bullish - BUY Call
            option_type = 'CE'
            recommendation = 'BUY_CALL'
        elif signal in ['STRONG_SELL', 'SELL']:
            # Bearish - BUY Put
            option_type = 'PE'
            recommendation = 'BUY_PUT'
        else:
            # Neutral - no trade
            return {
                'recommendation': 'NEUTRAL_NO_TRADE',
                'call_symbol': None,
                'put_symbol': None,
                'atm_strike': atm_strike,
            }
        
        ce_symbol = f"{underlying}{expiry_date}{atm_strike}CE.NS"
        pe_symbol = f"{underlying}{expiry_date}{atm_strike}PE.NS"
        
        ce_data = self.get_ltp_and_iv(ce_symbol)
        pe_data = self.get_ltp_and_iv(pe_symbol)
        
        return {
            'recommendation': recommendation,
            'atm_strike': atm_strike,
            'call_symbol': ce_symbol,
            'put_symbol': pe_symbol,
            'call_ltp': ce_data['ltp'] if ce_data else 0,
            'call_iv': ce_data['iv'] if ce_data else 0,
            'put_ltp': pe_data['ltp'] if pe_data else 0,
            'put_iv': pe_data['iv'] if pe_data else 0,
            'ce_data': ce_data,
            'pe_data': pe_data,
        }
