import sys
sys.path.insert(0, 'stock-backend')

from angelone_client import market
from strategy import strategy
import config
import yfinance as yf
from datetime import datetime

print("=" * 80)
print("🔍 DETAILED NIFTY SIGNAL DEBUGGING")
print("=" * 80)

# Get NIFTY data
symbol = "^NSEI"
symbol_name = "NIFTY"

try:
    # Fetch historical data
    tickers = yf.Tickers(symbol)
    hist_df = tickers.tickers[symbol].history(period='3mo')
    
    if hist_df.empty:
        print("❌ No historical data available")
        sys.exit(1)
    
    # Get last 20 candles
    candles = []
    for idx, row in hist_df.iterrows():
        candles.append([
            idx.timestamp(),
            float(row['Open']),
            float(row['High']),
            float(row['Low']),
            float(row['Close']),
            float(row['Volume'])
        ])
    
    # Get Angel One real-time LTP
    ltp_data = market.get_ltp(symbol)
    current_ltp = float(ltp_data["ltp"]) if ltp_data else None
    
    if current_ltp and len(candles) > 0:
        candles[-1][4] = current_ltp  # Update last close with LTP
        candles[-1][2] = max(float(candles[-1][2]), current_ltp)  # Update high
        candles[-1][3] = min(float(candles[-1][3]), current_ltp)  # Update low
    
    # Show last 10 candles
    print("\n📊 LAST 10 CANDLES:")
    print("-" * 100)
    for i, candle in enumerate(candles[-10:]):
        date = datetime.fromtimestamp(candle[0]).strftime('%Y-%m-%d')
        o, h, l, c, v = candle[1], candle[2], candle[3], candle[4], candle[5]
        
        # Calculate daily change
        prev_close = candles[-11+i][4] if i > 0 else c
        change = c - prev_close
        direction = "⬆️" if change > 0 else "⬇️" if change < 0 else "➡️"
        
        print(f"{i-10+1:3d}  {date}  O:{o:8.2f}  H:{h:8.2f}  L:{l:8.2f}  C:{c:8.2f}  {direction} {change:+7.2f}")
    
    print("\n📈 MOMENTUM ANALYSIS:")
    print("-" * 100)
    
    closes = [c[4] for c in candles[-20:]]
    
    # Last 2 candles momentum
    last_candle_change = closes[-1] - closes[-2]
    prev_candle_change = closes[-2] - closes[-3]
    
    print(f"Last candle change: {last_candle_change:+.2f} {('⬆️ UP' if last_candle_change > 0 else '⬇️ DOWN')}")
    print(f"Previous candle change: {prev_candle_change:+.2f} {('⬆️ UP' if prev_candle_change > 0 else '⬇️ DOWN')}")
    
    # Determine immediate momentum
    if last_candle_change > 0 and prev_candle_change > 0:
        immediate_momentum = "strong_up"
    elif last_candle_change > 0:
        immediate_momentum = "up"
    elif last_candle_change < 0 and prev_candle_change < 0:
        immediate_momentum = "strong_down"
    elif last_candle_change < 0:
        immediate_momentum = "down"
    else:
        immediate_momentum = "neutral"
    
    print(f"\n💡 Immediate momentum: {immediate_momentum}")
    
    # Intraday session momentum
    candle_open = closes[-1] if len(closes) > 0 else 0
    # Actually we need to get opens from the candles
    if len(candles) >= 1:
        current_candle = candles[-1]
        candle_open = float(current_candle[1])
        candle_close = float(current_candle[4])
        candle_change = candle_close - candle_open
        candle_change_pct = (candle_change / candle_open * 100) if candle_open != 0 else 0
        
        if candle_change_pct > 0.5:
            intraday_momentum = "strong_up_session"
        elif candle_change_pct > 0.2:
            intraday_momentum = "up_session"
        elif candle_change_pct < -0.5:
            intraday_momentum = "strong_down_session"
        elif candle_change_pct < -0.2:
            intraday_momentum = "down_session"
        else:
            intraday_momentum = "neutral_session"
        
        print(f"📊 Current session: Open {candle_open:.2f}, Close {candle_close:.2f}")
        print(f"         Change: {candle_change:+.2f} ({candle_change_pct:+.2f}%) → {intraday_momentum}")
    
    # Recent trend (5 candles)
    if closes[-1] > closes[-5]:
        recent_trend = "⬆️ UPTREND (last 5 candles)"
    elif closes[-1] < closes[-5]:
        recent_trend = "⬇️ DOWNTREND (last 5 candles)"
    else:
        recent_trend = "➡️ NEUTRAL (last 5 candles)"
    
    print(f"📊 Recent trend: {recent_trend}")
    print(f"   5 candles ago: {closes[-5]:.2f}, Now: {closes[-1]:.2f}, Diff: {closes[-1]-closes[-5]:+.2f}")
    
    # Get full signal
    signal_data = strategy.analyze(candles)
    
    print(f"\n🎯 SIGNAL RESULT:")
    print("-" * 100)
    print(f"Signal: {signal_data['signal']}")
    print(f"Score: {signal_data['score']}")
    print(f"Confidence: {signal_data['confidence']}%")
    
    print(f"\n📝 SIGNAL REASONING:")
    reasons = signal_data.get('reasons', [])
    for i, reason in enumerate(reasons[:10], 1):  # Show first 10 reasons
        print(f"  {i}. {reason}")
    
    if len(reasons) > 10:
        print(f"  ... and {len(reasons)-10} more reasons")
    
    print("\n" + "=" * 80)
    
    # EXPERT ANALYSIS
    print("🔬 EXPERT ANALYSIS:")
    print("-" * 100)
    
    if immediate_momentum == "strong_up":
        print("✅ Strong UP momentum in last 2 candles → Should apply +40 boost")
    elif immediate_momentum == "up":
        print("✅ UP momentum in last candle → Should apply +20 boost")
    elif immediate_momentum == "strong_down":
        print("⚠️ Strong DOWN momentum in last 2 candles → Applying -25 penalty")
    elif immediate_momentum == "down":
        print("⚠️ DOWN momentum in last candle → Applying -10 penalty")
    
    # Check if signal matches momentum
    if immediate_momentum in ["strong_up", "up"]:
        if signal_data['signal'] in ["STRONG_BUY", "BUY"]:
            print("✅ MATCH: Momentum UP → Signal BUY ✓")
        else:
            print(f"❌ MISMATCH: Momentum UP but Signal is {signal_data['signal']} ✗")
    
    if immediate_momentum in ["strong_down", "down"]:
        if signal_data['signal'] in ["STRONG_SELL", "SELL"]:
            print("✅ MATCH: Momentum DOWN → Signal SELL ✓")
        else:
            print(f"❌ MISMATCH: Momentum DOWN but Signal is {signal_data['signal']} ✗")
    
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 80)
