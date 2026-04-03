"""
5-Minute Candle Data Fetcher - For scalping/options trading
Uses Angel One API to fetch historical 5-minute data
"""
import logging
from datetime import datetime, timedelta
import time

logger = logging.getLogger(__name__)

class DataFetcher5Min:
    """Fetch 5-minute OHLCV data from Angel One for options trading"""
    
    def __init__(self, market_client):
        self.market = market_client
    
    def get_5min_candles(self, symbol, num_candles=100):
        """
        Fetch 5-minute candles from Angel One
        
        Args:
            symbol: e.g., '^NSEI' for NIFTY, '^NSEBANK' for BANKNIFTY
            num_candles: Number of 5-minute candles to fetch (100 = ~8 hours)
        
        Returns:
            List of candles [timestamp, open, high, low, close, volume]
        """
        try:
            # Angel One supports fetching candles with interval
            # Interval: 1 (1-min), 5 (5-min), 15, 60, 1D, 1W
            
            # Calculate from_date (go back enough to get num_candles)
            # 5-min candles: 100 candles = 500 minutes = ~8.3 hours
            # Add buffer for market holidays/gaps
            buffer_days = max(5, (num_candles * 5) // (60 * 6) + 2)  # 6 trading hours/day
            from_date = datetime.now() - timedelta(days=buffer_days)
            to_date = datetime.now()
            
            logger.info(f"Fetching {num_candles} 5-min candles for {symbol} from {from_date.date()}")
            
            # Request 5-minute OHLCV data
            candles = self.market.get_candlechart(
                symbol=symbol,
                interval="5",  # 5-minute interval
                from_date=from_date.strftime('%Y-%m-%d %H:%M:%S'),
                to_date=to_date.strftime('%Y-%m-%d %H:%M:%S')
            )
            
            if not candles:
                logger.error(f"No 5-min candles received for {symbol}")
                return []
            
            # Format candles
            formatted_candles = []
            for candle_data in candles:
                formatted_candle = [
                    datetime.fromisoformat(candle_data['timestamp']).timestamp() if isinstance(candle_data.get('timestamp'), str) else candle_data.get('timestamp', 0),
                    float(candle_data.get('open', 0)),
                    float(candle_data.get('high', 0)),
                    float(candle_data.get('low', 0)),
                    float(candle_data.get('close', 0)),
                    float(candle_data.get('volume', 0)),
                ]
                formatted_candles.append(formatted_candle)
            
            logger.info(f"✓ Fetched {len(formatted_candles)} 5-min candles for {symbol}")
            return formatted_candles
            
        except Exception as e:
            logger.error(f"Error fetching 5-min candles for {symbol}: {e}")
            return []
    
    def get_latest_5min_update(self, symbol):
        """
        Get the latest 5-minute candle for real-time updates
        
        Returns:
            Single candle [timestamp, open, high, low, close, volume]
        """
        try:
            # Fetch just last 2 candles to get latest
            candles = self.get_5min_candles(symbol, num_candles=2)
            
            if candles:
                return candles[-1]  # Return latest
            return None
            
        except Exception as e:
            logger.error(f"Error getting latest 5-min candle for {symbol}: {e}")
            return None
