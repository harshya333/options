import requests, json

print("\n" + "=" * 80)
print("IMPROVED TRADING SIGNALS - NIFTY, BANKNIFTY & STOCKS")
print("=" * 80)

# Test NIFTY and BANKNIFTY specifically
test_symbols = ['NIFTY', 'BANKNIFTY', 'RELIANCE', 'TCS', 'INFY']

for symbol in test_symbols:
    try:
        r = requests.get(f'http://localhost:8000/signal/{symbol}')
        data = r.json()
        
        signal = data.get('signal', 'N/A')
        score = data.get('score', 0)
        price = data.get('price', {}).get('current', 'N/A')
        change = data.get('price', {}).get('change_percent', 'N/A')
        rsi = data.get('indicators', {}).get('rsi', 'N/A')
        ema_sig = data.get('indicators', {}).get('ema_signal', 'N/A')
        macd_sig = data.get('indicators', {}).get('macd_signal_str', 'N/A')
        stoch_sig = data.get('indicators', {}).get('stochastic_signal', 'N/A')
        confidence = data.get('confidence', 0)
        reasons = data.get('reasons', [])[:2]  # First 2 reasons
        
        print(f"\n{symbol:12} | Score: {score:+4.0f} | Signal: {signal:12} | Confidence: {confidence}%")
        print(f"Price: ₹{price if isinstance(price, str) else f'{price:.2f}':12} | Change: {change:+6.2f}%")
        print(f"RSI: {rsi if isinstance(rsi, str) else f'{rsi:.1f}':6} | EMA: {ema_sig:15} | MACD: {macd_sig:10}")
        print(f"Stochastic: {stoch_sig:20} | Key Reasons: {', '.join(reasons)}")
        
    except Exception as e:
        print(f"\n{symbol}: Error - {e}")

print("\n" + "=" * 80)
print("✅ Improved signals with MACD, Stochastic, and better thresholds!")
print("=" * 80 + "\n")
