"""
Advanced Trading Strategy Engine with Enhanced Volume Analysis

Volume-Based Indicators Used:
1. Volume Spike Detection (2x average volume)
2. OBV (On-Balance Volume) - trend confirmation
3. VWAP (Volume Weighted Average Price) - institutional levels
4. Volume Price Trend (VPT) - momentum with volume
5. Volume-Weighted Signal Confirmation
6. Money Flow Index (MFI) - volume-weighted RSI
7. Accumulation/Distribution Line
"""

import numpy as np
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class VolumeAnalyzer:
    """Dedicated Volume Analysis Module"""

    @staticmethod
    def calc_sma(data, period):
        """Simple Moving Average"""
        if len(data) < period:
            return None
        return sum(data[-period:]) / period

    @staticmethod
    def detect_volume_spike(volumes, multiplier=2.0, period=20):
        """
        Detect if current volume is a spike (significantly above average)
        Returns: (is_spike: bool, ratio: float, avg_volume: float, current_volume: float)
        """
        if len(volumes) < period + 1:
            return False, 0.0, 0.0, volumes[-1] if volumes else 0.0

        recent_avg = sum(volumes[-(period+1):-1]) / period
        current_vol = volumes[-1]

        if recent_avg == 0:
            return False, 0.0, recent_avg, current_vol

        ratio = current_vol / recent_avg
        return ratio >= multiplier, round(ratio, 2), round(recent_avg, 2), current_vol

    @staticmethod
    def calc_obv(closes, volumes):
        """
        On-Balance Volume (OBV)
        - OBV rises on up-days, falls on down-days
        - Divergence between OBV and price signals reversals
        Returns: OBV values, trend (rising/falling/neutral), divergence signal
        """
        if len(closes) < 2 or len(volumes) < 2:
            return [], "neutral", 0

        obv = [0]
        for i in range(1, len(closes)):
            if closes[i] > closes[i-1]:
                obv.append(obv[-1] + volumes[i])
            elif closes[i] < closes[i-1]:
                obv.append(obv[-1] - volumes[i])
            else:
                obv.append(obv[-1])

        # Determine OBV trend (last 10 periods)
        if len(obv) >= 10:
            recent_obv = obv[-10:]
            if recent_obv[-1] > recent_obv[0]:
                trend = "rising"
            elif recent_obv[-1] < recent_obv[0]:
                trend = "falling"
            else:
                trend = "neutral"
        else:
            trend = "neutral"

        # Check OBV-Price Divergence
        divergence = 0
        if len(obv) >= 10:
            price_trend = closes[-1] > closes[-10]  # Price rising?
            obv_trend = obv[-1] > obv[-10]           # OBV rising?
            # Bullish divergence: price falling but OBV rising (accumulation)
            if not price_trend and obv_trend:
                divergence = 1   # Bullish
            # Bearish divergence: price rising but OBV falling (distribution)
            elif price_trend and not obv_trend:
                divergence = -1  # Bearish

        return obv, trend, divergence

    @staticmethod
    def calc_vwap(candles):
        """
        Volume Weighted Average Price (VWAP)
        VWAP = Sum(Price * Volume) / Sum(Volume)
        Institutional benchmark - price above VWAP = bullish, below = bearish
        Returns: (vwap: float, price_vs_vwap: float (percentage), signal: str)
        """
        if not candles:
            return 0, 0, "neutral"

        typical_prices = []
        total_pv = 0
        total_vol = 0

        for c in candles:
            # Typical Price = (High + Low + Close) / 3
            tp = (float(c[2]) + float(c[3]) + float(c[4])) / 3  # H, L, C
            vol = float(c[5])
            typical_prices.append(tp)
            total_pv += tp * vol
            total_vol += vol

        if total_vol == 0:
            return 0, 0, "neutral"

        vwap = total_pv / total_vol
        current_price = float(candles[-1][4])  # Last close

        if vwap == 0:
            return vwap, 0, "neutral"

        price_vs_vwap = ((current_price - vwap) / vwap) * 100

        if price_vs_vwap > 0.5:
            signal = "bullish"
        elif price_vs_vwap < -0.5:
            signal = "bearish"
        else:
            signal = "neutral"

        return round(vwap, 2), round(price_vs_vwap, 2), signal

    @staticmethod
    def calc_mfi(highs, lows, closes, volumes, period=14):
        """
        Money Flow Index (MFI) - Volume-weighted RSI
        MFI > 80 = Overbought, MFI < 20 = Oversold
        Returns: (mfi: float, signal: str)
        """
        if len(closes) < period + 1:
            return None, "neutral"

        typical_prices = [(h + l + c) / 3 for h, l, c in zip(highs, lows, closes)]
        raw_money_flows = [tp * vol for tp, vol in zip(typical_prices, volumes)]

        positive_flows = []
        negative_flows = []

        for i in range(1, len(typical_prices)):
            if typical_prices[i] > typical_prices[i-1]:
                positive_flows.append(raw_money_flows[i])
                negative_flows.append(0)
            else:
                positive_flows.append(0)
                negative_flows.append(raw_money_flows[i])

        # Use last `period` values
        pos_flows = positive_flows[-period:]
        neg_flows = negative_flows[-period:]

        pos_sum = sum(pos_flows)
        neg_sum = sum(neg_flows)

        if neg_sum == 0:
            mfi = 100.0
        else:
            mfr = pos_sum / neg_sum
            mfi = 100 - (100 / (1 + mfr))

        if mfi > 80:
            signal = "overbought"
        elif mfi < 20:
            signal = "oversold"
        elif mfi > 60:
            signal = "bullish"
        elif mfi < 40:
            signal = "bearish"
        else:
            signal = "neutral"

        return round(mfi, 2), signal

    @staticmethod
    def calc_ad_line(highs, lows, closes, volumes):
        """
        Accumulation/Distribution Line
        Measures cumulative flow of money in/out of a security
        Returns: (ad_values: list, trend: str)
        """
        if len(closes) < 2:
            return [], "neutral"

        ad = [0.0]
        for i in range(1, len(closes)):
            h, l, c = highs[i], lows[i], closes[i]
            clv = 0
            if h != l:
                clv = ((c - l) - (h - c)) / (h - l)
            ad.append(ad[-1] + (clv * volumes[i]))

        if len(ad) >= 10:
            if ad[-1] > ad[-10]:
                trend = "accumulating"
            elif ad[-1] < ad[-10]:
                trend = "distributing"
            else:
                trend = "neutral"
        else:
            trend = "neutral"

        return ad, trend

    @staticmethod
    def calc_vpt(closes, volumes):
        """
        Volume Price Trend (VPT)
        Combines price direction with volume magnitude
        Returns: (vpt_values: list, trend: str)
        """
        if len(closes) < 2:
            return [], "neutral"

        vpt = [0.0]
        for i in range(1, len(closes)):
            if closes[i-1] != 0:
                pct_change = (closes[i] - closes[i-1]) / closes[i-1]
                vpt.append(vpt[-1] + (volumes[i] * pct_change))
            else:
                vpt.append(vpt[-1])

        if len(vpt) >= 10:
            if vpt[-1] > vpt[-10] * 1.02:
                trend = "rising"
            elif vpt[-1] < vpt[-10] * 0.98:
                trend = "falling"
            else:
                trend = "neutral"
        else:
            trend = "neutral"

        return vpt, trend


class StrategyEngine:
    """Main Strategy Engine combining price + volume analysis"""

    def __init__(self):
        self.volume_analyzer = VolumeAnalyzer()

    def calc_rsi(self, closes, period=14):
        """Relative Strength Index"""
        if len(closes) < period + 1:
            return None

        deltas = np.diff(closes)
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)

        avg_gain = np.mean(gains[:period])
        avg_loss = np.mean(losses[:period])

        for i in range(period, len(gains)):
            avg_gain = (avg_gain * (period - 1) + gains[i]) / period
            avg_loss = (avg_loss * (period - 1) + losses[i]) / period

        if avg_loss == 0:
            return 100.0

        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        return round(rsi, 2)

    def calc_ema(self, data, period):
        """Exponential Moving Average"""
        if len(data) < period:
            return None

        multiplier = 2 / (period + 1)
        ema = [data[0]]

        for i in range(1, len(data)):
            ema.append(data[i] * multiplier + ema[-1] * (1 - multiplier))

        return ema

    def calc_macd(self, closes, fast=12, slow=26, signal_period=9):
        """Calculate MACD (Moving Average Convergence Divergence)"""
        if len(closes) < slow:
            return None, None, None
        
        ema_fast = self.calc_ema(closes, fast)
        ema_slow = self.calc_ema(closes, slow)
        
        if not ema_fast or not ema_slow:
            return None, None, None
        
        macd_line = [f - s for f, s in zip(ema_fast, ema_slow)]
        signal_line = self.calc_ema(macd_line, signal_period)
        
        if not signal_line or len(macd_line) < 1:
            return None, None, None
        
        histogram = [m - s for m, s in zip(macd_line, signal_line)]
        return macd_line[-1], signal_line[-1], histogram[-1]

    @staticmethod
    def calc_stochastic(highs, lows, closes, period=14):
        """Calculate Stochastic Oscillator"""
        if len(highs) < period:
            return None, None
        
        highest_high = max(highs[-period:])
        lowest_low = min(lows[-period:])
        
        if highest_high == lowest_low:
            return 50, 50
        
        k_percent = 100 * (closes[-1] - lowest_low) / (highest_high - lowest_low)
        return k_percent, k_percent

    def detect_support_resistance(self, candles, lookback=60):
        """Detect support and resistance levels using pivot points"""
        if len(candles) < lookback:
            lookback = len(candles)

        recent_candles = candles[-lookback:]
        highs = [float(c[2]) for c in recent_candles]
        lows = [float(c[3]) for c in recent_candles]

        # Find pivot highs and lows
        pivot_highs = []
        pivot_lows = []

        for i in range(2, len(highs) - 2):
            if highs[i] > highs[i-1] and highs[i] > highs[i-2] and \
               highs[i] > highs[i+1] and highs[i] > highs[i+2]:
                pivot_highs.append(highs[i])
            if lows[i] < lows[i-1] and lows[i] < lows[i-2] and \
               lows[i] < lows[i+1] and lows[i] < lows[i+2]:
                pivot_lows.append(lows[i])

        resistance = round(max(pivot_highs), 2) if pivot_highs else round(max(highs), 2)
        support = round(min(pivot_lows), 2) if pivot_lows else round(min(lows), 2)

        current_price = float(candles[-1][4])
        price_position = ""
        range_size = resistance - support
        if range_size > 0:
            position_pct = ((current_price - support) / range_size) * 100
            if position_pct > 80:
                price_position = "near_resistance"
            elif position_pct < 20:
                price_position = "near_support"
            else:
                price_position = "mid_range"

        return support, resistance, price_position

    def analyze(self, candles):
        """
        Full analysis combining price and volume indicators.
        
        VOLUME PARAMETERS USED FOR PREDICTION:
        ========================================
        1. Volume Spike Detection - flags unusual institutional activity
        2. OBV (On-Balance Volume) - confirms trend direction and spots divergences
        3. VWAP (Volume Weighted Avg Price) - institutional benchmark
        4. MFI (Money Flow Index) - volume-weighted RSI for overbought/oversold
        5. A/D Line (Accumulation/Distribution) - institutional buying/selling
        6. VPT (Volume Price Trend) - volume momentum
        7. Volume Confirmation - signal strength verification
        """
        if not candles or len(candles) < 50:
            return {
                "error": "Insufficient data. Need at least 50 candles.",
                "signal": "NO_DATA",
                "candles_received": len(candles) if candles else 0
            }

        try:
            # Filter out candles with NaN values in critical fields
            valid_candles = []
            for c in candles:
                try:
                    o, h, l, c_price, v = float(c[1]), float(c[2]), float(c[3]), float(c[4]), float(c[5])
                    if not (np.isnan(o) or np.isnan(h) or np.isnan(l) or np.isnan(c_price) or np.isnan(v)):
                        valid_candles.append(c)
                except (ValueError, TypeError):
                    continue
            
            if len(valid_candles) < 20:
                return {
                    "error": "Insufficient valid price data",
                    "signal": "NO_DATA",
                    "score": 0,
                    "confidence": 0,
                }
            
            closes = [float(c[4]) for c in valid_candles]
            highs = [float(c[2]) for c in valid_candles]
            lows = [float(c[3]) for c in valid_candles]
            volumes = [float(c[5]) for c in valid_candles]
            opens = [float(c[1]) for c in valid_candles]
            
            current_price = closes[-1]
            prev_close = closes[-2] if len(closes) > 1 else current_price
            price_change = round(((current_price - prev_close) / prev_close) * 100, 2) if prev_close != 0 else 0

            # ===== PRICE INDICATORS =====
            rsi = self.calc_rsi(closes)
            ema_short = self.calc_ema(closes, 20)
            ema_long = self.calc_ema(closes, 50)
            ema_200 = self.calc_ema(closes, 200)
            macd_line, macd_signal, macd_hist = self.calc_macd(closes)
            stoch_k, stoch_d = self.calc_stochastic(highs, lows, closes)
            
            # ===== CALCULATE TREND DIRECTION =====
            # Check if price is above or below key moving averages
            price_vs_ema50 = current_price - ema_long[-1] if ema_long else 0
            price_vs_ema200 = current_price - ema_200[-1] if ema_200 else 0
            
            # Recent price trend (last 5 candles)
            recent_trend = "neutral"
            if len(closes) >= 5:
                if closes[-1] > closes[-5]:
                    recent_trend = "uptrend"
                elif closes[-1] < closes[-5]:
                    recent_trend = "downtrend"
            
            # Long-term trend (based on EMA positions)
            longterm_trend = "neutral"
            if ema_short and ema_long and ema_200:
                if ema_short[-1] > ema_long[-1] > ema_200[-1]:
                    longterm_trend = "strong_uptrend"
                elif ema_short[-1] > ema_long[-1]:
                    longterm_trend = "uptrend"
                elif ema_short[-1] < ema_long[-1] < ema_200[-1]:
                    longterm_trend = "strong_downtrend"
                elif ema_short[-1] < ema_long[-1]:
                    longterm_trend = "downtrend"
            
            # ===== SCALPER: IMMEDIATE MOMENTUM (Last 1-2 candles) =====
            # More important than 5-candle average for day traders
            immediate_momentum = "neutral"
            if len(closes) >= 3:
                last_candle_change = closes[-1] - closes[-2]  # Last completed candle
                prev_candle_change = closes[-2] - closes[-3]  # Previous candle
                
                # Strong up momentum if both last 2 candles are up
                if last_candle_change > 0 and prev_candle_change > 0:
                    immediate_momentum = "strong_up"
                # Medium up if last candle is up
                elif last_candle_change > 0:
                    immediate_momentum = "up"
                # Strong down momentum if both are down
                elif last_candle_change < 0 and prev_candle_change < 0:
                    immediate_momentum = "strong_down"
                # Medium down if last is down
                elif last_candle_change < 0:
                    immediate_momentum = "down"
            
            # ===== INTRADAY SESSION MOMENTUM (Current candle open vs close) =====
            # For the CURRENT incomplete candle, check if price is moving up/down from open
            intraday_momentum = "neutral"
            if len(valid_candles) >= 1:
                current_candle = valid_candles[-1]  # Last (current) candle
                candle_open = float(current_candle[1])
                candle_close = float(current_candle[4])
                candle_change = candle_close - candle_open
                candle_change_pct = (candle_change / candle_open * 100) if candle_open != 0 else 0
                
                # If current candle is up from open by > 0.5%, it's intraday bullish
                if candle_change_pct > 0.5:
                    intraday_momentum = "strong_up_session"
                elif candle_change_pct > 0.2:
                    intraday_momentum = "up_session"
                elif candle_change_pct < -0.5:
                    intraday_momentum = "strong_down_session"
                elif candle_change_pct < -0.2:
                    intraday_momentum = "down_session"

            # EMA crossover signals
            ema_signal = "neutral"
            if ema_short and ema_long and len(ema_short) > 1 and len(ema_long) > 1:
                prev_diff = ema_short[-2] - ema_long[-2]
                curr_diff = ema_short[-1] - ema_long[-1]
                if prev_diff < 0 and curr_diff > 0:
                    ema_signal = "bullish_crossover"
                elif prev_diff > 0 and curr_diff < 0:
                    ema_signal = "bearish_crossover"
                elif curr_diff > 0:
                    ema_signal = "bullish"
                else:
                    ema_signal = "bearish"
            
            # MACD and Stochastic signals
            macd_signal_str = "neutral"
            if macd_line and macd_signal and macd_hist:
                if macd_hist > 0 and macd_line > macd_signal:
                    macd_signal_str = "bullish"
                elif macd_hist < 0 and macd_line < macd_signal:
                    macd_signal_str = "bearish"
            
            stoch_signal = "neutral"
            if stoch_k:
                if stoch_k < 20:
                    stoch_signal = "oversold_bullish"
                elif stoch_k < 35:  # Zone between 20-35 is near-oversold
                    stoch_signal = "oversold_buildup"
                elif stoch_k > 80:
                    stoch_signal = "overbought_bearish"
                elif stoch_k > 65:  # Zone between 65-80 is near-overbought
                    stoch_signal = "overbought_buildup"
                elif stoch_k > 50:
                    stoch_signal = "bullish"
                elif stoch_k < 50:
                    stoch_signal = "bearish"

            support, resistance, price_position = self.detect_support_resistance(candles)

            # ===== VOLUME INDICATORS (7 different volume metrics!) =====

            # 1. Volume Spike Detection
            vol_spike, vol_ratio, vol_avg, vol_current = self.volume_analyzer.detect_volume_spike(
                volumes, multiplier=2.0, period=20
            )

            # 2. OBV Analysis
            obv_values, obv_trend, obv_divergence = self.volume_analyzer.calc_obv(closes, volumes)

            # 3. VWAP Analysis
            vwap, price_vs_vwap, vwap_signal = self.volume_analyzer.calc_vwap(candles)

            # 4. Money Flow Index (MFI)
            mfi, mfi_signal = self.volume_analyzer.calc_mfi(highs, lows, closes, volumes)

            # 5. Accumulation/Distribution
            ad_values, ad_trend = self.volume_analyzer.calc_ad_line(highs, lows, closes, volumes)

            # 6. Volume Price Trend
            vpt_values, vpt_trend = self.volume_analyzer.calc_vpt(closes, volumes)

            # 7. Volume trend (comparing recent vs older)
            vol_trend = "neutral"
            if len(volumes) >= 20:
                recent_vol = sum(volumes[-5:]) / 5
                older_vol = sum(volumes[-20:-5]) / 15
                if older_vol > 0:
                    vol_change = (recent_vol - older_vol) / older_vol
                    if vol_change > 0.3:
                        vol_trend = "increasing"
                    elif vol_change < -0.3:
                        vol_trend = "decreasing"

            # ===== COMPOSITE SIGNAL SCORING =====
            # Score ranges from -100 (strong sell) to +100 (strong buy)

            score = 0
            reasons = []
            volume_signals = []

            # RSI contribution (±30 points - more aggressive)
            # For scalpers: oversold = BUY reversal opportunity
            if rsi is not None:
                if rsi < 20:
                    score += 35  # Increased for scalp reversals
                    reasons.append(f"🔥 RSI CRITICALLY OVERSOLD ({rsi}) - Reversal BUY")
                elif rsi < 30:
                    score += 25  # Increased
                    reasons.append(f"📍 RSI oversold ({rsi}) - Bounce opportunity")
                elif rsi < 35:
                    score += 15  # Added for scalpers
                    reasons.append(f"RSI near oversold ({rsi})")
                elif rsi > 80:
                    score -= 30
                    reasons.append(f"RSI severely overbought ({rsi}) - SELL")
                elif rsi > 70:
                    score -= 20
                    reasons.append(f"RSI overbought ({rsi})")
                elif rsi > 60:
                    score -= 10
                    reasons.append(f"RSI approaching overbought ({rsi})")

            # EMA crossover contribution (±30 points)
            if ema_signal == "bullish_crossover":
                score += 30
                reasons.append("BUY: EMA 20 crossed above EMA 50")
            elif ema_signal == "bearish_crossover":
                score -= 30
                reasons.append("SELL: EMA 20 crossed below EMA 50")
            elif ema_signal == "bullish":
                score += 15
                reasons.append("EMA bullish trend")
            elif ema_signal == "bearish":
                # For scalpers: reduce bearish penalty if momentum is strong (immediate or intraday)
                if immediate_momentum == "strong_up" or intraday_momentum == "strong_up_session":
                    score -= 5  # Very light penalty (momentum overrides)
                    reasons.append("EMA bearish BUT strong momentum trumps it")
                elif immediate_momentum == "up" or intraday_momentum == "up_session":
                    score -= 10  # Reduced from -15
                    reasons.append("EMA bearish (but momentum reduces impact)")
                else:
                    score -= 15  # Full penalty if no momentum
                    reasons.append("EMA bearish trend")

            # MACD contribution (±25 points)
            # But for scalpers: reduce MACD penalty if immediate momentum is strong UP
            if macd_signal_str == "bullish":
                score += 25
                reasons.append("MACD bullish")
            elif macd_signal_str == "bearish":
                # For scalpers: if momentum is UP (immediate or intraday), reduce MACD bearish penalty
                if immediate_momentum == "strong_up" or intraday_momentum == "strong_up_session":
                    score -= 10  # Reduced from -25 (momentum override!)
                    reasons.append("MACD bearish BUT strong momentum overrides")
                elif immediate_momentum == "up" or intraday_momentum == "up_session":
                    score -= 15  # Reduced from -25
                    reasons.append("MACD bearish (momentum reduces impact)")
                else:
                    score -= 25  # Full penalty if no momentum
                    reasons.append("MACD bearish")

            # Stochastic contribution (±20 points)
            # For scalpers, oversold/overbought zones are key trading levels
            if stoch_signal == "oversold_bullish":
                score += 20
                reasons.append(f"🔥 Stochastic CRITICALLY oversold - Strong BUY")
            elif stoch_signal == "oversold_buildup":
                score += 12  # Strong buildup toward oversold
                reasons.append(f"📍 Stochastic near oversold ({stoch_k:.1f}) - BUY setup forming")
            elif stoch_signal == "overbought_bearish":
                score -= 20
                reasons.append(f"Stochastic overbought - SELL signal")
            elif stoch_signal == "overbought_buildup":
                score -= 12  # Strong buildup toward overbought
                reasons.append(f"Stochastic near overbought ({stoch_k:.1f}) - SELL setup forming")
            elif stoch_signal == "bullish":
                score += 8
            elif stoch_signal == "bearish":
                score -= 3  # Reduced penalty - less important than oversold/overbought

            # Support/Resistance contribution (±15 points)
            if price_position == "near_support":
                score += 15
                reasons.append(f"Near support - potential bounce")
            elif price_position == "near_resistance":
                score -= 15
                reasons.append(f"Near resistance - potential reversal")

            # ===== VOLUME-WEIGHTED SCORING (±35 points total) =====

            # Volume spike bonus (±10 points)
            if vol_spike:
                if price_change > 0:
                    score += 10
                    reasons.append(f"Volume spike ({vol_ratio}x avg) with price rise")
                    volume_signals.append("VOLUME_SPIKE_BULLISH")
                else:
                    score -= 10
                    reasons.append(f"Volume spike ({vol_ratio}x avg) with price fall")
                    volume_signals.append("VOLUME_SPIKE_BEARISH")

            # OBV contribution (±8 points)
            if obv_divergence == 1:
                score += 8
                reasons.append("Bullish OBV divergence (accumulation)")
                volume_signals.append("OBV_BULLISH_DIVERGENCE")
            elif obv_divergence == -1:
                score -= 8
                reasons.append("Bearish OBV divergence (distribution)")
                volume_signals.append("OBV_BEARISH_DIVERGENCE")
            elif obv_trend == "rising":
                score += 5
                volume_signals.append("OBV_RISING")
            elif obv_trend == "falling":
                score -= 5
                volume_signals.append("OBV_FALLING")

            # VWAP contribution (±7 points)
            if vwap_signal == "bullish":
                score += 7
                volume_signals.append("ABOVE_VWAP")
            elif vwap_signal == "bearish":
                score -= 7
                volume_signals.append("BELOW_VWAP")

            # MFI contribution (±5 points)
            if mfi_signal == "oversold":
                score += 5
                volume_signals.append("MFI_OVERSOLD")
            elif mfi_signal == "overbought":
                score -= 5
                volume_signals.append("MFI_OVERBOUGHT")
            elif mfi_signal == "bullish":
                score += 3
            elif mfi_signal == "bearish":
                score -= 3

            # A/D Line contribution (±3 points)
            if ad_trend == "accumulating":
                score += 3
                volume_signals.append("ACCUMULATION")
            elif ad_trend == "distributing":
                score -= 3
                volume_signals.append("DISTRIBUTION")

            # VPT contribution (±2 points)
            if vpt_trend == "rising":
                score += 2
                volume_signals.append("VPT_RISING")
            elif vpt_trend == "falling":
                score -= 2
                volume_signals.append("VPT_FALLING")

            # Volume trend bonus (±1 point)
            if vol_trend == "increasing":
                score += 1
            elif vol_trend == "decreasing":
                score -= 1

            # Clamp score
            score = max(-100, min(100, score))
            
            # ===== SCALPER MODE: FOCUS ON SHORT-TERM MOMENTUM =====
            # For scalpers, recent price action > long-term trend
            # INTRADAY SESSION MOMENTUM takes priority (current candle from open)
            # Then IMMEDIATE MOMENTUM (last 1-2 completed candles)
            # Use ADDITION instead of multiplication for momentum boost
            momentum_boost = 0
            
            # CHECK INTRADAY SESSION MOMENTUM FIRST (highest priority for live trading)
            if intraday_momentum == "strong_up_session":
                momentum_boost = 50  # STRONGEST boost - market moving UP from open!
                reasons.insert(0, f"🚀🚀 NIFTY INTRADAY: Session UP +{candle_change_pct:.2f}% from open - STRONG BUY!")
            elif intraday_momentum == "up_session":
                momentum_boost = 30  # Strong boost
                reasons.insert(0, f"📈 NIFTY INTRADAY: Session UP {candle_change_pct:.2f}% from open - BUY signal")
            elif intraday_momentum == "strong_down_session":
                momentum_boost = -30  # Down from open 
                reasons.insert(0, f"⬇️ NIFTY INTRADAY: Session DOWN {candle_change_pct:.2f}% from open - SELL setup")
            elif intraday_momentum == "down_session":
                momentum_boost = -15  # Mild down
                reasons.insert(0, f"📉 NIFTY INTRADAY: Session DOWN {candle_change_pct:.2f}% from open - Caution")
            # OTHERWISE use immediate momentum of previous candles
            elif immediate_momentum == "strong_up":
                momentum_boost = 40  # Heavy boost for strong upward momentum!
                reasons.insert(0, f"🚀 NIFTY SCALPER: Last 2 candles UP - STRONG momentum BUY override!")
            elif immediate_momentum == "up":
                momentum_boost = 20
                reasons.insert(0, f"📈 NIFTY SCALPER: Last candle UP - Momentum BUY")
            elif immediate_momentum == "strong_down":
                momentum_boost = -25  # Penalty
                reasons.insert(0, f"⬇️ NIFTY SCALPER: Last 2 candles DOWN - Momentum SELL")
            elif immediate_momentum == "down":
                momentum_boost = -10  # Reduced penalty (reversals are opportunities)
                reasons.insert(0, f"📉 NIFTY SCALPER: Last candle DOWN - Reversal setup")
            
            score += momentum_boost  # Use addition, not multiplication!
            
            # Price vs EMA20 (short-term) is more important for scalpers than EMA50
            if ema_short:
                price_vs_ema20 = ((current_price - ema_short[-1]) / ema_short[-1]) * 100
                if price_vs_ema20 > 2:  # Price above EMA20 = scalper buy zone
                    score += 5
                    reasons.insert(1, f"Price {price_vs_ema20:.1f}% above EMA20 - Scalp buy opportunity")
                elif price_vs_ema20 < -2:  # Price below EMA20 = scalper sell zone
                    score -= 3  # Reduced penalty from -5
                    reasons.insert(1, f"Price {price_vs_ema20:.1f}% below EMA20 - Scalp sell opportunity")

            # Clamp score after adjustments
            score = max(-100, min(100, score))

            # Determine final signal (more accurate thresholds)
            if score >= 50:
                signal = "STRONG_BUY"
            elif score >= 30:
                signal = "BUY"
            elif score >= 10:
                signal = "WAIT"  # Consider entry but wait for confirmation
            elif score > -10:
                signal = "HOLD"
            elif score > -30:
                signal = "SELL"
            else:
                signal = "STRONG_SELL"

            # Confidence increases with abs(score) - more extreme conviction
            base_confidence = 30 + min(65, abs(score) // 2)
            confidence = min(95, base_confidence + len(reasons) * 3)

            return {
                "signal": signal,
                "score": score,
                "confidence": confidence,
                "reasons": reasons,
                "price": {
                    "current": current_price,
                    "change_percent": price_change,
                    "support": support,
                    "resistance": resistance,
                    "position": price_position,
                },
                "indicators": {
                    "rsi": rsi,
                    "rsi_signal": "oversold" if (rsi and rsi < 30) else "overbought" if (rsi and rsi > 70) else "neutral",
                    "ema_short": round(ema_short[-1], 2) if ema_short else None,
                    "ema_long": round(ema_long[-1], 2) if ema_long else None,
                    "ema_200": round(ema_200[-1], 2) if ema_200 else None,
                    "ema_signal": ema_signal,
                    "macd_line": round(macd_line, 2) if macd_line else None,
                    "macd_signal": round(macd_signal, 2) if macd_signal else None,
                    "macd_hist": round(macd_hist, 2) if macd_hist else None,
                    "macd_signal_str": macd_signal_str,
                    "stochastic_k": round(stoch_k, 2) if stoch_k else None,
                    "stochastic_signal": stoch_signal,
                    "recent_trend": recent_trend,
                    "immediate_momentum": immediate_momentum,
                    "longterm_trend": longterm_trend,
                    "price_vs_ema50": round(price_vs_ema50, 2) if price_vs_ema50 else None,
                    "price_vs_ema200": round(price_vs_ema200, 2) if price_vs_ema200 else None,
                },
                "volume_analysis": {
                    # 7 volume indicators
                    "volume_spike": vol_spike,
                    "volume_ratio": vol_ratio,
                    "avg_volume": vol_avg,
                    "current_volume": vol_current,
                    "volume_trend": vol_trend,
                    "obv_trend": obv_trend,
                    "obv_divergence": "bullish" if obv_divergence == 1 else "bearish" if obv_divergence == -1 else "none",
                    "vwap": vwap,
                    "price_vs_vwap_pct": price_vs_vwap,
                    "vwap_signal": vwap_signal,
                    "mfi": mfi,
                    "mfi_signal": mfi_signal,
                    "ad_trend": ad_trend,
                    "vpt_trend": vpt_trend,
                    "volume_signals": volume_signals,
                },
                "timestamp": datetime.now().isoformat(),
            }

        except Exception as e:
            logger.error(f"Strategy analysis error: {e}")
            return {
                "error": str(e),
                "signal": "ERROR",
                "score": 0,
                "confidence": 0,
            }


strategy = StrategyEngine()
