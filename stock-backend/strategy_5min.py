"""
5-Minute Options Trading Strategy
Optimized for NIFTY/BANKNIFTY ATM call/put trading
"""
import logging
import math

logger = logging.getLogger(__name__)

class OptionsStrategy5Min:
    """
    Strategy for 5-minute options trading
    - Faster signals (no long-term trend interference)
    - High probability setups for ATM calls/puts
    - Volatility-aware
    """
    
    def __init__(self):
        self.lookback_window = 50  # 5-min candles = 250 minutes = ~4 hours
    
    def calc_rsi(self, values, period=14):
        """Calculate RSI"""
        if len(values) < period + 1:
            return None
        
        deltas = [values[i] - values[i-1] for i in range(1, len(values))]
        seed = sum(deltas[-period:]) / period
        up = seed if deltas[-1] > 0 else 0
        down = -seed if deltas[-1] < 0 else 0
        rs = up / down if down != 0 else 100
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    def calc_ema(self, values, period):
        """Calculate EMA"""
        if len(values) < period:
            return [None] * len(values)
        
        k = 2 / (period + 1)
        ema_values = []
        for i in range(len(values)):
            if i < period - 1:
                ema_values.append(None)
            elif i == period - 1:
                ema_values.append(sum(values[:period]) / period)
            else:
                ema_values.append(
                    values[i] * k + ema_values[i-1] * (1 - k)
                )
        return ema_values
    
    def calc_macd(self, values):
        """Calculate MACD"""
        ema12 = self.calc_ema(values, 12)
        ema26 = self.calc_ema(values, 26)
        
        if not ema12 or not ema26:
            return None, None, None
        
        macd_line = [ema12[i] - ema26[i] if ema12[i] and ema26[i] else None for i in range(len(ema12))]
        signal_line = self.calc_ema([m for m in macd_line if m is not None], 9)
        
        histogram = []
        j = 0
        for i in range(len(macd_line)):
            if macd_line[i] is not None and j < len(signal_line) and signal_line[j] is not None:
                histogram.append(macd_line[i] - signal_line[j])
                j += 1
            else:
                histogram.append(None)
        
        return macd_line, signal_line, histogram
    
    def analyze_5min(self, candles):
        """
        5-minute analysis for quick options trading WITH MULTI-CONFIRMATION
        Improved accuracy through confluence of indicators
        
        Returns:
            {
                'signal': 'STRONG_BUY' / 'BUY' / 'HOLD' / 'SELL' / 'STRONG_SELL',
                'score': -100 to 100,
                'confidence': 0-100,
                'volatility': 'HIGH' / 'MEDIUM' / 'LOW',
                'support': float,
                'resistance': float,
                'reasons': [...],
            }
        """
        if len(candles) < 20:
            return {
                'signal': 'INSUFFICIENT_DATA',
                'score': 0,
                'confidence': 0,
                'volatility': 'UNKNOWN',
                'volatility_pct': 0,
                'reasons': [f'Need at least 20 candles, have {len(candles)}']
            }
        
        # Use adaptive lookback window based on available data
        lookback = min(self.lookback_window, len(candles) - 1)
        
        # Extract OHLCV
        closes = [float(c[4]) for c in candles[-lookback:]]
        highs = [float(c[2]) for c in candles[-lookback:]]
        lows = [float(c[3]) for c in candles[-lookback:]]
        volumes = [float(c[5]) for c in candles[-lookback:]]
        opens = [float(c[1]) for c in candles[-lookback:]]
        
        current_price = closes[-1]
        prev_close = closes[-2] if len(closes) > 1 else current_price
        
        score = 0
        reasons = []
        bullish_signals = 0  # Track confluent signals
        bearish_signals = 0
        
        # ===== 1. MOVING AVERAGE TREND (Foundation) =====
        ema_9 = self.calc_ema(closes, 9)
        ema_21 = self.calc_ema(closes, 21)
        sma_50 = sum(closes[-50:]) / min(50, len(closes)) if len(closes) >= 20 else None
        
        is_uptrend_ema = (ema_9[-1] is not None and ema_21[-1] is not None and 
                          ema_9[-1] > ema_21[-1]) if ema_9 and ema_21 else False
        is_downtrend_ema = (ema_9[-1] is not None and ema_21[-1] is not None and 
                            ema_9[-1] < ema_21[-1]) if ema_9 and ema_21 else False
        price_above_sma50 = current_price > sma_50 if sma_50 else None
        
        if is_uptrend_ema:
            bullish_signals += 1
            reasons.append("✅ EMA 9 > 21 (uptrend)")
        if is_downtrend_ema:
            bearish_signals += 1
            reasons.append("✅ EMA 9 < 21 (downtrend)")
        
        # ===== 2. RSI (Confirmation only, not extremes) =====
        rsi_period = min(14, len(closes) - 1)
        rsi = self.calc_rsi(closes, rsi_period) if len(closes) >= rsi_period + 1 else None
        
        if rsi is not None:
            # Conservative RSI levels - no extremes (30-70)
            if 30 < rsi < 50:  # RSI in buyer zone but not overbought
                bullish_signals += 1
                reasons.append(f"✅ RSI {rsi:.0f} (bullish zone)")
            elif 50 < rsi < 70:  # RSI in seller zone but not overbought  
                bearish_signals += 1
                reasons.append(f"✅ RSI {rsi:.0f} (bearish zone)")
            elif rsi > 75:  # Too overbought - avoid
                reasons.append(f"⚠️ RSI {rsi:.0f} (TOO OVERBOUGHT - avoid)")
            elif rsi < 25:  # Too oversold - avoid
                reasons.append(f"⚠️ RSI {rsi:.0f} (TOO OVERSOLD - avoid)")
        
        # ===== 3. PRICE ACTION (Last 2 candles) =====
        if len(closes) >= 2:
            last_candle_up = closes[-1] > closes[-2]
            prev_candle_up = closes[-2] > closes[-3] if len(closes) >= 3 else None
            
            # Consistent upward momentum
            if last_candle_up and prev_candle_up:
                bullish_signals += 1
                reasons.append("✅ Last 2 candles UP")
            # Consistent downward momentum
            elif not last_candle_up and prev_candle_up is False:
                bearish_signals += 1
                reasons.append("✅ Last 2 candles DOWN")
        
        # ===== 4. MACD (Confirmation) =====
        if len(closes) >= 30:
            macd_line, macd_signal, macd_hist = self.calc_macd(closes)
            
            if macd_line and macd_signal and macd_hist and macd_hist[-1]:
                if macd_hist[-1] > 0:
                    bullish_signals += 1
                    reasons.append(f"✅ MACD positive ({macd_hist[-1]:.4f})")
                elif macd_hist[-1] < 0:
                    bearish_signals += 1
                    reasons.append(f"✅ MACD negative ({macd_hist[-1]:.4f})")
        
        # ===== 5. SUPPORT & RESISTANCE (Entry confirmation) =====
        lookback_sr = min(20, len(highs))
        recent_high = max(highs[-lookback_sr:]) if lookback_sr > 0 else current_price
        recent_low = min(lows[-lookback_sr:]) if lookback_sr > 0 else current_price
        midpoint = (recent_high + recent_low) / 2
        
        # Distance to levels (closer = stronger signal)
        dist_to_support = current_price - recent_low
        dist_to_resistance = recent_high - current_price
        
        if dist_to_support < (recent_high - recent_low) * 0.3:  # Near support
            bullish_signals += 1
            reasons.append(f"✅ Price near support ({dist_to_support:.2f})")
        if dist_to_resistance < (recent_high - recent_low) * 0.3:  # Near resistance
            bearish_signals += 1
            reasons.append(f"✅ Price near resistance ({dist_to_resistance:.2f})")
        
        # ===== 6. VOLUME CONFIRMATION =====
        if len(volumes) >= 5:
            current_vol = volumes[-1]
            avg_vol_5 = sum(volumes[-5:-1]) / 4
            
            if current_vol > avg_vol_5 * 1.2:  # Volume spike
                if closes[-1] > closes[-2]:  # Volume on up = bullish
                    bullish_signals += 1
                    reasons.append(f"✅ High volume on UP move ({current_vol/avg_vol_5:.2f}x)")
                elif closes[-1] < closes[-2]:  # Volume on down = bearish
                    bearish_signals += 1
                    reasons.append(f"✅ High volume on DOWN move ({current_vol/avg_vol_5:.2f}x)")
        
        # ===== 6. RSI Extremes (Only use if confirmed by trend) =====
        if rsi is not None and bullish_signals > 0:  # Only if bullish trend confirmed
            if 20 < rsi < 30:  # Slightly oversold + bullish signals = STRONG
                bullish_signals += 1
                reasons.append(f"✅ RSI {rsi:.0f} + Bullish (strong entry)")
        
        if rsi is not None and bearish_signals > 0:  # Only if bearish trend confirmed
            if 70 < rsi < 80:  # Slightly overbought + bearish signals = STRONG
                bearish_signals += 1
                reasons.append(f"✅ RSI {rsi:.0f} + Bearish (strong entry)")
        
        # ===== 7. VOLATILITY (Filters low-probability setups) =====
        atr = self._calc_atr(highs, lows, closes)
        volatility_pct = (atr / current_price * 100) if current_price != 0 else 0
        
        if volatility_pct < 0.5:  # Too low volatility - don't trade
            return {
                'signal': 'HOLD',
                'score': 0,
                'confidence': 10,
                'volatility': 'TOO_LOW',
                'volatility_pct': volatility_pct,
                'support': recent_low,
                'resistance': recent_high,
                'rsi': rsi,
                'reasons': ['❌ Too low volatility - skip this trade']
            }
        
        if volatility_pct > 1.5:
            volatility = "HIGH"
        elif volatility_pct > 0.8:
            volatility = "MEDIUM"
        else:
            volatility = "LOW"
        
        # ===== FINAL DECISION: Confluence-Based =====
        # Require at least 1 confirming signals for any trade (relaxed from 2)
        # This allows catching more opportunities while still filtering noise
        min_signals_required = 1
        
        # Only trade if we have decent volatility
        if volatility_pct < 0.5:
            return {
                'signal': 'HOLD',
                'score': 0,
                'confidence': 10,
                'volatility': 'TOO_LOW',
                'volatility_pct': volatility_pct,
                'support': recent_low,
                'resistance': recent_high,
                'rsi': rsi,
                'reasons': ['❌ Volatility too low for options']
            }
        
        if bullish_signals >= min_signals_required and bullish_signals > bearish_signals:
            # Clear bullish bias
            confidence = min(95, 50 + (bullish_signals * 12))
            if bullish_signals >= 3:
                signal = "STRONG_BUY"
                score = 75
            elif bullish_signals >= 2:
                signal = "BUY" 
                score = 50
            else:
                signal = "BUY"
                score = 40
        elif bearish_signals >= min_signals_required and bearish_signals > bullish_signals:
            # Clear bearish bias
            confidence = min(95, 50 + (bearish_signals * 12))
            if bearish_signals >= 3:
                signal = "STRONG_SELL"
                score = -75
            elif bearish_signals >= 2:
                signal = "SELL"
                score = -50
            else:
                signal = "SELL"
                score = -40
        else:
            signal = "HOLD"
            score = 0
            confidence = 30
        
        return {
            'signal': signal,
            'score': score,
            'confidence': confidence,
            'volatility': volatility,
            'volatility_pct': volatility_pct,
            'support': recent_low,
            'resistance': recent_high,
            'rsi': rsi,
            'reasons': reasons,
        }
    
    def _calc_atr(self, highs, lows, closes, period=14):
        """Calculate Average True Range"""
        if len(highs) < period:
            return 0
        
        tr_values = []
        for i in range(1, len(highs)):
            tr = max(
                highs[i] - lows[i],
                abs(highs[i] - closes[i-1]),
                abs(lows[i] - closes[i-1])
            )
            tr_values.append(tr)
        
        if not tr_values:
            return 0
        
        atr = sum(tr_values[-period:]) / period
        return atr
