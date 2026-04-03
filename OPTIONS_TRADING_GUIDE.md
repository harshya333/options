# 📊 NIFTY/BANKNIFTY OPTIONS TRADING GUIDE

## Quick Start - 5-Minute Trading Setup

### What You Have:
✅ **5-minute signals** optimized for options scalping  
✅ **ATM strike recommendations** with current premiums  
✅ **Volatility tracking** to identify best trading times  
✅ **Support/Resistance levels** for position sizing

---

## 🎯 Trading Rules

### **BUY CALL Strategy** (Bullish Setup)
**When:**
- Signal shows `BUY` or `STRONG_BUY` ✅
- RSI < 50 (room to move UP)
- Volatility is HIGH (2.0%+) ✅

**What:**
- ATM Call (e.g., NIFTY02MAY22800CE)
- Typical entry cost: ₹50-100 per lot

**Exit:**
- 📈 Take profit: +50% premium gain (quick scalp)
- 📉 Stop loss: -20% premium loss

**Hold time:** 5-30 minutes (theta decay kills premium after that)

---

### **BUY PUT Strategy** (Bearish Setup)
**When:**
- Signal shows `SELL` or `STRONG_SELL` ⚠️
- RSI > 50 (room to move DOWN)
- Volatility is HIGH (2.0%+)

**What:**
- ATM Put (e.g., NIFTY02MAY22800PE)
- Typical entry cost: ₹50-100 per lot

**Exit:**
- 📈 Take profit: +50% premium gain
- 📉 Stop loss: -20% premium loss

**Hold time:** 5-30 minutes max

---

## ⚠️ AVOID TRADING When:

❌ **Low Volatility** (<0.8%) - Premiums tight, profit margin slim  
❌ **RSI Neutral** (40-60 range) - Unclear direction  
❌ **Last hour before close** - Theta decay accelerates  
❌ **News events** - Unpredictable spikes  
❌ **After 3xFriday** (last Thursday) - High decay  

---

## 💡 Strike Selection (ATM - At The Money)

**What is ATM?**
- Call/Put strike closest to current spot price
- For NIFTY 22,762 → **Strike 22,800** (ATM)
- For BANKNIFTY 51,673 → **Strike 51,700** (ATM)

**Why ATM for scalping?**
- ✅ High liquidity (easy entry/exit)
- ✅ Fastest premium movement
- ✅ Fast theta decay = quick profits

---

## 📈 Real Example Trade

**Setup:**
```
NIFTY Current: ₹22,762
Signal: SELL (Score -30, RSI 99 Overbought)
Volatility: HIGH 2.24% ✅
```

**Trade A: BUY NIFTY PUT**
```
Buy: NIFTY02MAY22800PE
Premium: ₹80 (cost per lot = ₹8,000)
Target: ₹120 (₹12,000 = 50% gain) 
StopLoss: ₹64 (₹6,400 = 20% loss)

⏱️ If NIFTY drops by 200 points:
   Put value goes from ₹80 → ₹150+
   Profit: ₹70 × lot size ✅
```

**Trade B: HOLD for Theta Decay** (Advanced)
```
Wait 20 minutes
Even if NIFTY stays flat:
   Premium ₹80 → ₹70 (theta decay)
   Profit: ₹10 from time decay alone
```

---

## 🔄 Integration with Your Dashboard

Current integration:
- Backend (`main.py`) - Can fetch 5-min signals
- Frontend - Can display ATM recommendations
- Option Chain - Shows current premiums from Angel One

To activate:
```
1. Start backend: python stock-backend/main.py
2. Start frontend: npm run dev
3. Navigate to Options panel
```

---

## ⚡ Quick Decision Flow

```
Get 5-min signal:

BUY/STRONG_BUY? 
  ├─ YES ✅
  │  └─ BUY ATM CALL
  │     Entry: Today's premium
  │     Exit: +50% gain or -20% loss
  │     Hold: 5-30 min
  │
  └─ SELL/STRONG_SELL?
     ├─ YES ✅
     │  └─ BUY ATM PUT
     │     (Same exit rules)
     │
     └─ HOLD/NEUTRAL?
        └─ NO TRADE (Wait for clearer signal)
```

---

## 💰 Risk Management

**Position Size:**
- Never risk more than 2-5% of account on one trade
- Example: ₹1 lakh account = max ₹2,000-5,000 per trade
- That's roughly 2-3 option contracts

**Lot Sizing:**
- NIFTY: 75 contracts per lot
- BANKNIFTY: 25 contracts per lot
- Always trade round numbers

**Daily Target:**
- 3-5 winning trades × ₹2,000 profit = ₹6,000-10,000/day
- Close platform after hits target!

---

## 📊 Your Current Signals (Real-time)

Run this to see live:
```bash
python test_options_trading.py
```

Shows:
- Current price
- 5-min signal
- ATM strike choice
- Premium price
- Volatility level
- Entry/exit suggestions

---

## 🚀 Next Steps

1. **Test with Paper Trading** (no real money)
   - Practice 20 trades minimum
   - Find your best time slot (morning = better volatility)

2. **Start Small** (₹500-1,000 risk)
   - 1-2 contracts per signal
   - Build confidence before scaling

3. **Track Your Trades**
   - Record entry/exit prices
   - Calculate P&L
   - Find patterns in your wins/losses

4. **Avoid Common Mistakes**
   - ❌ Holding past 30 minutes (theta kills you)
   - ❌ Trading on low volatility (no money to make)
   - ❌ Averaging losses (cut quickly!)
   - ❌ FOMO trading (wait for proper signal)

---

## 📱 Signals Summary

| Signal | Action | Reason | Profit Potential |
|--------|--------|--------|------------------|
| **STRONG_BUY** | BUY CALL | Momentum UP | ₹500+ per lot |
| **BUY** | BUY CALL | Slight UP | ₹200-300 per lot |
| **HOLD** | NO TRADE | Unclear | Too risky |
| **SELL** | BUY PUT | Slight DOWN | ₹200-300 per lot |
| **STRONG_SELL** | BUY PUT | Momentum DOWN | ₹500+ per lot |

---

## ✅ IMPORTANT REMINDERS

1. **Options expire daily** - Every trade has a deadline
2. **Premium decays** - Each hour costs you 3-5% premium
3. **Liquidity matters** - ATM has best liquidity
4. **Premiums spike on news** - Can make/lose ₹1,000 in 1 minute
5. **Keep stop losses tight** - Max 20% loss, cut immediately

Good luck bhai! 🎯💰
