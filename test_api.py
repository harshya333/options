import requests, json

r = requests.get('http://localhost:8000/scan-all')
data = r.json()
results = data.get('results', {})

print("Symbol       | Price      | Signal")
print("---+---+---")
for symbol in list(results.keys())[:12]:
    res = results[symbol]
    price = res.get('price', {}).get('current') if 'price' in res else None
    signal = res.get('signal', 'ERROR')
    print(f"{symbol:12} | {str(price)[:10]:10} | {signal}")
