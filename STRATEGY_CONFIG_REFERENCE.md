# Strategy Configuration Reference

## Quick Parameter Adjustment Guide
Use this to tune the strategy for different market conditions.

---

## 🎯 Signal Generation Thresholds

### Confluence Requirements
```python
min_signals_required = 1  # How many confirming signals needed?
                          # 1 = Aggressive (more trades)
                          # 2 = Conservative (fewer trades, higher quality)
```

### Volatility Filter (Must-Have Safety)
```python
volatility_threshold = 0.5  # % ATR / current price
                            # < 0.5% = Skip (too choppy)
                            # 0.5-0.8% = Low activity
                            # 0.8-1.5% = Medium volatility
                            # > 1.5% = High volatility (risky)

# Adjust based on:
# - Lower (0.3%) for high-volume stocks (better execution)
# - Higher (0.8%) for low-liquidity stocks (avoid slippage)
```

---

## 📊 Technical Indicator Settings

### Moving Averages
```python
EMA_FAST = 9      # Quick response to price action
EMA_SLOW = 21     # Medium-term trend confirmation
SMA_LEVEL = 50    # Support/resistance level check
```

### Momentum Indicators
```python
RSI_PERIOD = 14           # Standard RSI period
RSI_BULLISH_ZONE = (30, 50)   # Lower = less overbought
RSI_BEARISH_ZONE = (50, 70)   # Upper = less oversold

# Adjust for:
# - More sensitive: Lower period (7-10)
# - Less sensitive: Higher period (14-21)
```

### MACD
```python
MACD_FAST = 12    # EMA for MACD fast line
MACD_SLOW = 26    # EMA for MACD slow line  
MACD_SIGNAL = 9   # Signal line period
```

---

## 💰 Entry/Exit Points

### Entry Thresholds
```python
entry_rsi_buy = 45   # Buy when RSI above this
entry_rsi_sell = 55  # Sell when RSI above this but declining

# Adjust for:
# - More aggressive: Lower values (40/50)
# - More conservative: Higher values (50/60)
```

### Stop Loss & Targets
```python
stop_loss_pct = 1.5      # Exit if loss reaches 1.5%
                         # For options: 1.5% (quick exit)
                         # For stocks: 2.0-2.5%

target_pct = 3.0         # Take profit at 3% gain
                         # For 5-min scalps: 2.5-3.5%
                         # For longer holds: 3-5%
```

---

## 🔔 Signal Scoring

### Current Scoring Matrix
```python
# Based on signal count
STRONG_BUY:   3+ signals → score = 75,  confidence = 80-95%
BUY:          2+ signals → score = 50,  confidence = 70-85%
BUY:          1  signal  → score = 40,  confidence = 60-75%
HOLD:         Mixed     → score = 0,   confidence = 30%
SELL:         (reverse scoring)

# Adjust scores for:
# - More aggressive: Lower confidence threshold
# - More conservative: Require higher confidence
```

---

## 📈 Recommended Settings by Market Condition

### Trending Markets (High Volatility)
```python
min_signals_required = 1        # Aggressive - catch moves
volatility_threshold = 0.5      # Lower - ensure liquidity
entry_rsi_buy = 45              # More sensitive
target_pct = 2.5                # Scalp quickly
stop_loss_pct = 1.5             # Tight protection
```

### Choppy Markets (Low Volatility)
```python
min_signals_required = 2        # Conservative
volatility_threshold = 1.0      # Higher - skip noise
entry_rsi_buy = 50              # Less sensitive
target_pct = 4.0                # Wider targets
stop_loss_pct = 2.0             # Looser stops
```

### High Liquidity (NIFTY/BANKNIFTY)
```python
min_signals_required = 1        # Trade more often
volatility_threshold = 0.3      # Very tight (excellent execution)
entry_rsi_buy = 40              # Aggressive entries
stop_loss_pct = 1.0             # Ultra-tight (best leverage)
```

### Options Trading (ATM)
```python
min_signals_required = 1        # Need more signals (decay)
volatility_threshold = 0.5      # Fixed, volatility critical
entry_rsi_buy = 45              # Decent momentum
target_pct = 3.0                # Fast profit-taking
stop_loss_pct = 1.5             # Early exit (decay)
```

---

## 🚨 Safety Guardrails

### Daily Limits
```python
max_daily_losses = 3            # Stop trading after 3 losses
max_consecutive_losses = 3      # Same trade back-to-back
max_daily_loss_pct = 2.0        # Stop at 2% daily loss
```

### Position Management
```python
max_concurrent_positions = 2    # Min correlation risk
position_size_multiple = 1.0    # Base size × confidence
min_gap_between_trades = 2      # Minutes between signals
```

### Time-Based Filters
```python
# Avoid trading:
market_open_grace = 15          # Skip first 15 min
market_close_cutoff = 3450      # Stop 15 min before close
lunch_hour_start = 1130         # Often choppy
lunch_hour_end = 1330
```

---

## 📊 Performance Targets

### For Backtesting Validation
```python
min_win_rate = 0.55              # 55% profitable trades
min_profit_factor = 1.5          # Avg Win / Avg Loss = 1.5
max_drawdown = 0.05              # Max 5% drawdown
target_sharpe_ratio = 1.2        # Risk-adjusted returns
```

---

## 🔧 How to Test Changes
1. Update one parameter above
2. Run `test_strategy_improvements.py` with mock data
3. Verify signal distribution looks good (40-70% BUY/SELL vs HOLD)
4. Then backtest on full historical data before live trading

---

## 💾 Configuration Export
To apply custom settings, modify `stock-backend/strategy_5min.py` in the `analyze_5min()` method around line 115.

Example change:
```python
# OLD
min_signals_required = 1

# NEW (for more conservative trading)
min_signals_required = 2
```

---

*Last Updated*: 2025-01-17  
*Tested*: ✅ Mock data validation passed
