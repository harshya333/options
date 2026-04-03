#!/usr/bin/env python3
"""
Options Trading Test - 5-minute signals with ATM call/put recommendations
"""
import sys
sys.path.insert(0, 'stock-backend')

from angelone_client import market
from strategy_5min import OptionsStrategy5Min
from option_chain import OptionChainAnalyzer
from datetime import datetime, timedelta
import yfinance as yf

print("\n" + "=" * 100)
print("📊 OPTIONS TRADING - 5-MINUTE SIGNALS FOR NIFTY & BANKNIFTY")
print("=" * 100)
print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

# Configuration
symbols = {
    "^NSEI": {"name": "NIFTY", "expiry": "02MAY"},
    "^NSEBANK": {"name": "BANKNIFTY", "expiry": "02MAY"},
}

strategy_5min = OptionsStrategy5Min()
option_analyzer = OptionChainAnalyzer(market)

for symbol, config in symbols.items():
    print(f"\n{'=' * 100}")
    print(f"🎯 {config['name']} - 5-MINUTE OPTIONS TRADING SETUP")
    print(f"{'=' * 100}\n")
    
    try:
        # Fetch historical data (simulate 5-min candles)
        # Note: yfinance gives daily, but we'll use it to demonstrate
        tickers = yf.Tickers(symbol)
        hist = tickers.tickers[symbol].history(period='3mo')
        
        if hist.empty:
            print(f"❌ No data for {symbol}")
            continue
        
        # Build candles (using daily for now, marked as 5-min equivalent)
        candles = []
        for idx, row in hist.iterrows():
            # In production, use Angel One's get_candlechart for real 5-min data
            candles.append([
                idx.timestamp(),
                float(row['Open']),
                float(row['High']),
                float(row['Low']),
                float(row['Close']),
                float(row['Volume'])
            ])
        
        # Get current LTP
        ltp_data = market.get_ltp(symbol)
        if ltp_data and len(candles) > 0:
            current_ltp = float(ltp_data["ltp"])
            candles[-1][4] = current_ltp  # Update last close
            candles[-1][2] = max(float(candles[-1][2]), current_ltp)
            candles[-1][3] = min(float(candles[-1][3]), current_ltp)
        else:
            current_ltp = candles[-1][4]
        
        # Analyze with 5-min strategy
        result = strategy_5min.analyze_5min(candles)
        
        print(f"📈 CURRENT PRICE: ₹{current_ltp:,.0f}\n")
        
        print(f"🎯 5-MIN SIGNAL: {result['signal']}")
        print(f"   Score: {result['score']:+.0f} | Confidence: {result['confidence']:.0f}%\n")
        
        print(f"📊 MARKET CONDITIONS:")
        print(f"   Volatility: {result['volatility']} ({result.get('volatility_pct', 0):.2f}%)")
        if result.get('rsi'):
            print(f"   RSI: {result['rsi']:.0f}")
        print(f"   Support: ₹{result['support']:,.0f}")
        print(f"   Resistance: ₹{result['resistance']:,.0f}\n")
        
        # Get ATM recommendation
        recommendation = option_analyzer.get_atm_recommendation(
            signal=result['signal'],
            current_price=current_ltp,
            expiry_date=config['expiry'],
            underlying=config['name']
        )
        
        print(f"📋 ATM OPTION RECOMMENDATION:")
        if recommendation['recommendation'] != 'NEUTRAL_NO_TRADE':
            print(f"   Strategy: {recommendation['recommendation']}")
            print(f"   ATM Strike: ₹{recommendation['atm_strike']:,.0f}\n")
            
            if recommendation['recommendation'] == 'BUY_CALL':
                print(f"   📞 BUY CALL (for up move):")
                print(f"      Symbol: {recommendation['call_symbol']}")
                print(f"      Premium: ₹{recommendation['call_ltp']:.0f}")
                if recommendation['call_iv'] > 0:
                    print(f"      IV: {recommendation['call_iv']:.1f}%")
            else:
                print(f"   📞 BUY PUT (for down move):")
                print(f"      Symbol: {recommendation['put_symbol']}")
                print(f"      Premium: ₹{recommendation['put_ltp']:.0f}")
                if recommendation['put_iv'] > 0:
                    print(f"      IV: {recommendation['put_iv']:.1f}%")
        else:
            print(f"   ⏸️  NEUTRAL - No recommended trade right now\n")
        
        print(f"\n📝 SIGNAL REASONS:")
        for i, reason in enumerate(result['reasons'][:5], 1):
            print(f"   {i}. {reason}")
        if len(result['reasons']) > 5:
            print(f"   ... and {len(result['reasons']) - 5} more")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

print("\n" + "=" * 100)
print("💡 TRADING NOTES:")
print("=" * 100)
print("""
For Options Trading (5-minute strategy):

✅ BUY CALL when: 📈 
   - Signal is BUY/STRONG_BUY
   - RSI < 50 (room to move up)
   - High volatility (premiums pay well)
   
✅ BUY PUT when: 📉
   - Signal is SELL/STRONG_SELL  
   - RSI > 50 (room to move down)
   - High volatility (premiums pay well)

🎯 ATM Selection: Uses current price rounded to nearest 100
   - NIFTY 23,456 → Strike 23,500 (ATM)
   - BANKNIFTY 50,123 → Strike 50,100 (ATM)

⏱️ Exit Rules:
   - Take profit at 50% premium gain
   - Stop loss at -20% premium loss
   - Hold max 30-60 minutes before expiry decay hurts

⚠️ Avoid trading:
   - During low volatility (< 0.8% ATR)
   - When RSI is neutral (40-60 range)
   - Last 1 hour before market close
""")

print("=" * 100 + "\n")
