#!/usr/bin/env python3
"""
Quick Accuracy Test for Improved Options Strategy
Run this to check if accuracy improved above 50%
"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

try:
    import yfinance as yf
except:
    print("Installing yfinance...")
    os.system("pip install -q yfinance")
    import yfinance as yf

from strategy_5min import OptionsStrategy5Min

def backtest_symbol(symbol, days=60):
    """Quick backtest of symbol"""
    print(f"\n🎯 Testing {symbol} (last {days} days)...")
    
    try:
        hist = yf.download(symbol, period=f"{days}d", progress=False)
        
        if hist.empty or len(hist) < 30:
            print(f"❌ Not enough data")
            return None
        
        # Convert to candle format
        candles = []
        for idx, row in hist.iterrows():
            candles.append([
                idx.timestamp(),
                float(row['Open'].item() if hasattr(row['Open'], 'item') else row['Open']),
                float(row['High'].item() if hasattr(row['High'], 'item') else row['High']),
                float(row['Low'].item() if hasattr(row['Low'], 'item') else row['Low']),
                float(row['Close'].item() if hasattr(row['Close'], 'item') else row['Close']),
                float(row['Volume'].item() if hasattr(row['Volume'], 'item') else row['Volume'])
            ])
        
        strategy = OptionsStrategy5Min()
        
        # Test signals
        wins = 0
        losses = 0
        total_test = 0
        sample_signals = []
        
        for i in range(20, len(candles) - 2):
            test_candles = candles[:i+1]
            result = strategy.analyze_5min(test_candles)
            
            # Store sample signals for debugging
            if i < 25 and len(sample_signals) < 3:
                sample_signals.append(result['signal'])
            
            if result['signal'] in ['BUY', 'STRONG_BUY', 'SELL', 'STRONG_SELL']:
                entry_price = candles[i][4]  # Close price
                
                # Look ahead 3 candles
                future_high = max([candles[j][2] for j in range(i+1, min(i+4, len(candles)))])
                future_low = min([candles[j][3] for j in range(i+1, min(i+4, len(candles)))])
                
                # For BUY: target 4%, stop 1%
                if 'BUY' in result['signal']:
                    target = entry_price * 1.04
                    stop = entry_price * 0.99
                    if future_high >= target:
                        wins += 1
                    elif future_low <= stop:
                        losses += 1
                    else:
                        # Partial - didn't hit target or stop
                        pass
                
                # For SELL: target 4%, stop 1%
                elif 'SELL' in result['signal']:
                    target = entry_price * 0.96
                    stop = entry_price * 1.01
                    if future_low <= target:
                        wins += 1
                    elif future_high >= stop:
                        losses += 1
                    else:
                        # Partial - didn't hit target or stop
                        pass
                
                total_test += 1
        
        if total_test > 0:
            win_rate = (wins / total_test) * 100 if (wins + losses) > 0 else 0
            print(f"✅ Trades: {total_test} | Wins: {wins} | Losses: {losses}")
            print(f"📊 Win Rate: {win_rate:.1f}%")
            print(f"   Sample signals: {sample_signals}")
            return win_rate
        else:
            print(f"⚠️ No BUY/SELL signals generated")
            return 0
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return 0

if __name__ == "__main__":
    print("=" * 70)
    print("🚀 IMPROVED OPTIONS STRATEGY - ACCURACY TEST")
    print("=" * 70)
    
    results = []
    
    for symbol in ['^NSEI', '^NSEBANK']:
        name = "NIFTY" if symbol == '^NSEI' else "BANKNIFTY"
        wr = backtest_symbol(symbol, days=90)
        if wr is not None:
            results.append(wr)
    
    if results:
        avg_wr = sum(results) / len(results)
        print("\n" + "=" * 70)
        print(f"📈 OVERALL WIN RATE: {avg_wr:.1f}%")
        print("=" * 70)
        
        if avg_wr >= 50:
            print("✅ TARGET REACHED! (≥50% accuracy)")
            print("🎉 Strategy is ready for live trading!")
        elif avg_wr >= 45:
            print("⚠️ Close to target - fine-tuning needed")
        else:
            print("❌ Below target - more optimization needed")
