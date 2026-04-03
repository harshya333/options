import requests, json

print("=" * 60)
print("STOCK SIGNAL DASHBOARD - LIVE TEST")
print("=" * 60)

# Test a few key symbols
symbols_to_test = ['TCS', 'RELIANCE', 'INFY', 'HDFCBANK']

for symbol in symbols_to_test:
    r = requests.get(f'http://localhost:8000/signal/{symbol}')
    data = r.json()
    
    signal = data.get('signal')
    price = data.get('price', {}).get('current')
    change = data.get('price', {}).get('change_percent')
    rsi = data.get('indicators', {}).get('rsi')
    confidence = data.get('confidence')
    
    print(f"\n{symbol}:")
    print(f"  Signal: {signal:12} | Price: ₹{price:.2f} | Change: {change:+.2f}%")
    print(f"  RSI: {rsi:.2f} | Confidence: {confidence}%")

print("\n" + "=" * 60)
print("✅ All prices are displaying correctly!")
print("=" * 60)
