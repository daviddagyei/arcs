"""
Market Data Loader for Alpaca Markets API

This module provides a unified interface for fetching market data using Alpaca Markets.
Requires .env file with Alpaca API credentials:
- APCA_API_KEY_ID: Your Alpaca API key ID
- APCA_API_SECRET_KEY: Your Alpaca API secret key
- APCA_API_BASE_URL: (Optional) Custom base URL, defaults to paper trading URL

Usage:
    loader = MarketDataLoader()
    data = loader.get_history('AAPL', start='2023-01-01', end='2023-12-31')
"""

import alpaca_trade_api as tradeapi
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import pytz
from typing import Optional, Tuple, Dict, Union
import os

class MarketDataLoader:
    """
    A market data loader for fetching OHLCV data for equities using Alpaca Markets API.
    Supports fetching historical data, real-time quotes, and basic market data operations.
    """
    
    def __init__(self, interval: str = "1Day", period_days: int = 365, 
                 api_key: str = None, secret_key: str = None, paper: bool = True):
        """
        Initialize the MarketDataLoader with Alpaca credentials from .env file.
        
        Args:
            interval: Data interval ('1Min', '5Min', '15Min', '30Min', '1Hour', '1Day')
            period_days: Number of days to fetch when no explicit dates provided
            api_key: Alpaca API key (if None, reads from APCA_API_KEY_ID env var)
            secret_key: Alpaca secret key (if None, reads from APCA_API_SECRET_KEY env var)
            paper: Whether to use paper trading endpoint (default True)
        """
        self.interval = interval
        self.period_days = period_days
        self._history_cache = {}  
        self._options_cache = {}
        
        # Initialize Alpaca API client using environment variables
        self.api_key = api_key or os.getenv('APCA_API_KEY_ID')
        self.secret_key = secret_key or os.getenv('APCA_API_SECRET_KEY')
        
        if not self.api_key or not self.secret_key:
            raise ValueError(
                "Alpaca API credentials must be provided either as parameters or in .env file.\n"
                "Required environment variables: APCA_API_KEY_ID, APCA_API_SECRET_KEY"
            )
        
        # Use environment variable for base URL or default based on paper flag
        base_url = os.getenv('APCA_API_BASE_URL') or (
            'https://paper-api.alpaca.markets' if paper else 'https://api.alpaca.markets'
        )
        
        self.api = tradeapi.REST(
            key_id=self.api_key,
            secret_key=self.secret_key,
            base_url=base_url,
            api_version='v2'
        )  
    
    def _rename_and_tz(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Rename columns to standard format and ensure UTC timezone-aware DatetimeIndex.
        Handles Alpaca's data format.
        
        Args:
            df: Raw DataFrame from Alpaca API
            
        Returns:
            DataFrame with standardized columns and UTC timezone
        """
        if df.empty:
            return df
            
        # Alpaca returns lowercase column names: open, high, low, close, volume
        column_mapping = {
            'open': 'open',
            'high': 'high', 
            'low': 'low',
            'close': 'last_price',
            'volume': 'volume'
        }
        
        df_renamed = df.rename(columns={k: v for k, v in column_mapping.items() if k in df.columns})
        
        required_cols = ['open', 'high', 'low', 'last_price', 'volume']
        for col in required_cols:
            if col not in df_renamed.columns:
                df_renamed[col] = np.nan
        
        # Ensure UTC timezone
        if hasattr(df_renamed.index, 'tz') and df_renamed.index.tz is None:
            df_renamed.index = df_renamed.index.tz_localize('UTC')
        elif hasattr(df_renamed.index, 'tz') and df_renamed.index.tz != pytz.UTC:
            df_renamed.index = df_renamed.index.tz_convert('UTC')
            
        return df_renamed
    
    def _format_date_for_alpaca(self, dt: pd.Timestamp) -> str:
        """Format datetime for Alpaca API (YYYY-MM-DD format)"""
        return dt.strftime('%Y-%m-%d')
    
    def _load_period(self, symbol: str) -> pd.DataFrame:
        """
        Load historical data for a symbol using IEX data feed (free tier compatible).
        
        Args:
            symbol: Symbol to fetch data for
            
        Returns:
            DataFrame with historical OHLCV data
        """
        cache_key = f"{symbol}_{self.period_days}_{self.interval}"
        
        if cache_key in self._history_cache:
            return self._history_cache[cache_key]
        
        try:
            # For free tier, get data from further back and use IEX feed
            # Use simple dates without timezone complications
            end_date = datetime.now() - timedelta(days=1)  # Yesterday
            start_date = end_date - timedelta(days=self.period_days)
            
            # Format dates as simple YYYY-MM-DD strings
            start_str = start_date.strftime('%Y-%m-%d')
            end_str = end_date.strftime('%Y-%m-%d')
            
            # Use Alpaca API with IEX data feed (free tier compatible)
            bars = self.api.get_bars(
                symbol=symbol,
                timeframe=self._get_alpaca_timeframe(self.interval),
                start=start_str,
                end=end_str,
                adjustment='raw',
                feed='iex'  # Use IEX data feed for free tier
            ).df
            
            df_processed = self._rename_and_tz(bars)
            self._history_cache[cache_key] = df_processed
            return df_processed
            
        except Exception as e:
            print(f"Error loading IEX data for {symbol}: {e}")
            # Try with even older data for free tier
            try:
                print(f"Retrying with older IEX data for {symbol}...")
                end_date = datetime.now() - timedelta(days=30)  # Go back 30 days
                start_date = end_date - timedelta(days=min(self.period_days, 100))  # Limit to 100 days
                
                # Format dates as simple YYYY-MM-DD strings
                start_str = start_date.strftime('%Y-%m-%d')
                end_str = end_date.strftime('%Y-%m-%d')
                
                bars = self.api.get_bars(
                    symbol=symbol,
                    timeframe=self._get_alpaca_timeframe(self.interval),
                    start=start_str,
                    end=end_str,
                    adjustment='raw'
                ).df
                
                df_processed = self._rename_and_tz(bars)
                self._history_cache[cache_key] = df_processed
                return df_processed
                
            except Exception as e2:
                print(f"Failed to load historical data for {symbol}: {e2}")
                return pd.DataFrame()
    
    def _get_alpaca_timeframe(self, interval: str) -> str:
        """
        Convert interval string to Alpaca timeframe format.
        
        Args:
            interval: Interval string ('1Min', '5Min', '15Min', '30Min', '1Hour', '1Day')
            
        Returns:
            Alpaca timeframe string
        """
        timeframe_map = {
            '1Min': '1Min',
            '5Min': '5Min',
            '15Min': '15Min',
            '30Min': '30Min',
            '1Hour': '1Hour',
            '1Day': '1Day',
            '1d': '1Day',
            '1h': '1Hour',
            '5m': '5Min',
            '15m': '15Min',
            '30m': '30Min'
        }
        return timeframe_map.get(interval, '1Day')
    
    def get_history(self, symbol: str, start: Optional[str] = None, end: Optional[str] = None) -> pd.DataFrame:
        """
        Get historical data for a symbol, either by date range or configured period.
        
        Args:
            symbol: Symbol to fetch data for
            start: Start date (YYYY-MM-DD format) - optional
            end: End date (YYYY-MM-DD format) - optional
            
        Returns:
            DataFrame with historical OHLCV data
        """
        if start is not None and end is not None:
            cache_key = f"{symbol}_{start}_{end}_{self.interval}"
            
            if cache_key in self._history_cache:
                return self._history_cache[cache_key]
            
            try:
                # Use simple date strings without timezone conversion for the API call
                # Parse dates but keep them simple
                if isinstance(start, str):
                    start_str = start  # Use as-is if already a string
                else:
                    start_str = pd.Timestamp(start).strftime('%Y-%m-%d')
                
                if isinstance(end, str):
                    end_str = end  # Use as-is if already a string  
                else:
                    end_str = pd.Timestamp(end).strftime('%Y-%m-%d')
                
                # Use Alpaca API to get historical bars with IEX feed
                bars = self.api.get_bars(
                    symbol=symbol,
                    timeframe=self._get_alpaca_timeframe(self.interval),
                    start=start_str,
                    end=end_str,
                    adjustment='raw',
                    feed='iex'  # Use IEX data feed for free tier
                ).df
                
                df_processed = self._rename_and_tz(bars)
                self._history_cache[cache_key] = df_processed
                return df_processed
                
            except Exception as e:
                print(f"Error loading data for {symbol} from {start} to {end}: {e}")
                return pd.DataFrame()
        else:
            return self._load_period(symbol)
    
    def _locate_timestamp(self, df: pd.DataFrame, ts: Union[str, datetime, pd.Timestamp]) -> int:
        """
        Locate the index position for a given timestamp in the DataFrame.
        
        Args:
            df: DataFrame with DatetimeIndex
            ts: Timestamp to locate
            
        Returns:
            Index position (integer)
        """
        if df.empty:
            return -1
            
        if isinstance(ts, str):
            ts = pd.Timestamp(ts)
        elif isinstance(ts, datetime):
            ts = pd.Timestamp(ts)
            
        if ts.tz is None:
            ts = ts.tz_localize('UTC')
        elif ts.tz != df.index.tz:
            ts = ts.tz_convert(df.index.tz)
        
        if ts in df.index:
            return df.index.get_loc(ts)
        
        indexer = df.index.get_indexer([ts], method="ffill")
        return indexer[0] if indexer[0] != -1 else 0
    
    def _scalar_to_float(self, x) -> float:
        """
        Convert pandas scalar to Python float primitive.
        
        Args:
            x: Pandas scalar value or Series
            
        Returns:
            Python float
        """
        # Handle Series by taking the first element
        if hasattr(x, 'iloc') and len(x) > 0:
            x = x.iloc[0]
        elif hasattr(x, 'values') and len(x.values) > 0:
            x = x.values[0]
            
        if pd.isna(x):
            return float('nan')
        if hasattr(x, 'item'):
            return float(x.item())
        return float(x)
    
    def _scalar_to_int(self, x) -> int:
        """
        Convert pandas scalar to Python int primitive.
        
        Args:
            x: Pandas scalar value or Series
            
        Returns:
            Python int
        """
        # Handle Series by taking the first element
        if hasattr(x, 'iloc') and len(x) > 0:
            x = x.iloc[0]
        elif hasattr(x, 'values') and len(x.values) > 0:
            x = x.values[0]
            
        if pd.isna(x):
            return 0
        if hasattr(x, 'item'):
            return int(x.item())
        return int(x)
    
    def get_price(self, symbol: str, timestamp: Union[str, datetime, pd.Timestamp]) -> float:
        """
        Get the price for a symbol at a specific timestamp.
        
        Args:
            symbol: Symbol to get price for
            timestamp: Timestamp to get price at
            
        Returns:
            Price as float
        """
        df = self.get_history(symbol)
        if df.empty:
            return float('nan')
            
        idx = self._locate_timestamp(df, timestamp)
        if idx == -1:
            return float('nan')
            
        return self._scalar_to_float(df.iloc[idx]['last_price'])
    
    def get_bid_ask(self, symbol: str, timestamp: Union[str, datetime, pd.Timestamp] = None) -> Tuple[float, float]:
        """
        Get bid and ask prices for a symbol using Alpaca's native quote data.
        
        Args:
            symbol: Symbol to get bid/ask for
            timestamp: Timestamp (ignored - uses latest quote from Alpaca)
            
        Returns:
            Tuple of (bid, ask) prices
        """
        try:
            # Use Alpaca's native quote data with IEX feed
            quote = self.api.get_latest_quote(symbol, feed='iex')
            
            bid = float(quote.bid_price) if quote.bid_price else float('nan')
            ask = float(quote.ask_price) if quote.ask_price else float('nan')
            
            return (bid, ask)
            
        except Exception as e:
            print(f"Error getting bid/ask for {symbol}: {e}")
            return (float('nan'), float('nan'))
    
    def get_volume(self, symbol: str, start: Union[str, datetime, pd.Timestamp], 
                   end: Union[str, datetime, pd.Timestamp]) -> int:
        """
        Get total volume for a symbol between start and end timestamps.
        
        Args:
            symbol: Symbol to get volume for
            start: Start timestamp
            end: End timestamp
            
        Returns:
            Total volume as int
        """
        df = self.get_history(symbol)
        if df.empty:
            return 0
        
        if isinstance(start, str):
            start = pd.Timestamp(start)
        elif isinstance(start, datetime):
            start = pd.Timestamp(start)
        if isinstance(end, str):
            end = pd.Timestamp(end)
        elif isinstance(end, datetime):
            end = pd.Timestamp(end)
            
        if start.tz is None:
            start = start.tz_localize('UTC')
        if end.tz is None:
            end = end.tz_localize('UTC')
            
        if start.tz != df.index.tz:
            start = start.tz_convert(df.index.tz)
        if end.tz != df.index.tz:
            end = end.tz_convert(df.index.tz)
        
        mask = (df.index >= start) & (df.index <= end)
        volume_sum = df.loc[mask, 'volume'].sum()
        
        return self._scalar_to_int(volume_sum)
    
    def get_asset_info(self, symbol: str) -> Dict[str, Union[str, bool]]:
        """
        Get asset information directly from Alpaca API.
        
        Args:
            symbol: Symbol to get asset info for
            
        Returns:
            Dictionary with asset information from Alpaca
        """
        try:
            asset = self.api.get_asset(symbol)
            
            return {
                'symbol': getattr(asset, 'symbol', symbol),
                'asset_class': getattr(asset, 'class', getattr(asset, 'asset_class', 'us_equity')),
                'exchange': getattr(asset, 'exchange', 'unknown'),
                'name': getattr(asset, 'name', ''),
                'status': getattr(asset, 'status', 'unknown'),
                'tradable': getattr(asset, 'tradable', True),
                'marginable': getattr(asset, 'marginable', False),
                'shortable': getattr(asset, 'shortable', False),
                'easy_to_borrow': getattr(asset, 'easy_to_borrow', False),
                'fractionable': getattr(asset, 'fractionable', False)
            }
            
        except Exception as e:
            print(f"Error getting asset info for {symbol}: {e}")
            return {
                'symbol': symbol,
                'asset_class': 'us_equity',
                'exchange': 'unknown',
                'name': '',
                'status': 'unknown',
                'tradable': True,
                'marginable': False,
                'shortable': False,
                'easy_to_borrow': False,
                'fractionable': False
            }
    
    def get_latest_quotes(self, symbols: list) -> Dict[str, Dict[str, float]]:
        """
        Get latest quotes for multiple symbols efficiently using Alpaca's batch API.
        
        Args:
            symbols: List of symbols to get quotes for
            
        Returns:
            Dictionary mapping symbol to quote data
        """
        try:
            # Alpaca supports batch requests for quotes with IEX feed
            quotes = self.api.get_latest_quotes(symbols, feed='iex')
            
            result = {}
            for symbol in symbols:
                if symbol in quotes:
                    quote = quotes[symbol]
                    result[symbol] = {
                        'bid': float(quote.bid_price) if quote.bid_price else float('nan'),
                        'ask': float(quote.ask_price) if quote.ask_price else float('nan'),
                        'bid_size': int(quote.bid_size) if quote.bid_size else 0,
                        'ask_size': int(quote.ask_size) if quote.ask_size else 0
                    }
                else:
                    result[symbol] = {
                        'bid': float('nan'),
                        'ask': float('nan'),
                        'bid_size': 0,
                        'ask_size': 0
                    }
            
            # Get latest trades for last prices with IEX feed
            try:
                trades = self.api.get_latest_trades(symbols, feed='iex')
                for symbol in symbols:
                    if symbol in trades and symbol in result:
                        trade = trades[symbol]
                        result[symbol]['last'] = float(trade.price) if trade.price else float('nan')
                    elif symbol in result:
                        result[symbol]['last'] = float('nan')
            except Exception:
                # If trades fail, set last to nan for all
                for symbol in result:
                    result[symbol]['last'] = float('nan')
                    
            return result
            
        except Exception as e:
            print(f"Error getting latest quotes for symbols {symbols}: {e}")
            return {symbol: {
                'bid': float('nan'),
                'ask': float('nan'), 
                'last': float('nan'),
                'bid_size': 0,
                'ask_size': 0
            } for symbol in symbols}
    
    def get_option_chain(self, symbol: str, expiry: Optional[str] = None) -> Dict[str, pd.DataFrame]:
        """
        Get options chain for a symbol. Note: Alpaca has limited options support.
        This method returns empty DataFrames as Alpaca's options API is not widely available.
        
        Args:
            symbol: Underlying symbol
            expiry: Specific expiry date (YYYY-MM-DD) - if None, uses nearest expiry
            
        Returns:
            Dictionary with 'calls' and 'puts' DataFrames (empty for Alpaca)
        """
        cache_key = f"{symbol}_options_{expiry}"
        
        if cache_key in self._options_cache:
            return self._options_cache[cache_key]
        
        try:
            # Alpaca doesn't have comprehensive options support in their free tier
            # Return empty DataFrames for now
            print(f"Warning: Options data not available for {symbol} through Alpaca API")
            
            result = {
                "calls": pd.DataFrame(),
                "puts": pd.DataFrame()
            }
            
            self._options_cache[cache_key] = result
            return result
            
        except Exception as e:
            print(f"Error loading options for {symbol}: {e}")
            return {"calls": pd.DataFrame(), "puts": pd.DataFrame()}
    
    def get_latest_quote(self, symbol: str) -> Dict[str, float]:
        """
        Get the latest quote (bid/ask/last) for a symbol using Alpaca's real-time data.
        
        Args:
            symbol: Symbol to get quote for
            
        Returns:
            Dictionary with 'bid', 'ask', 'last', 'bid_size', 'ask_size' prices
        """
        try:
            # Get latest quote from Alpaca with IEX feed
            quote = self.api.get_latest_quote(symbol, feed='iex')
            
            # Get latest trade for last price with IEX feed
            trade = self.api.get_latest_trade(symbol, feed='iex')
            last_price = float(trade.price) if trade and trade.price else float('nan')
            
            return {
                'bid': float(quote.bid_price) if quote.bid_price else float('nan'),
                'ask': float(quote.ask_price) if quote.ask_price else float('nan'),
                'last': last_price,
                'bid_size': int(quote.bid_size) if quote.bid_size else 0,
                'ask_size': int(quote.ask_size) if quote.ask_size else 0
            }
            
        except Exception as e:
            print(f"Error getting latest quote for {symbol}: {e}")
            return {
                'bid': float('nan'),
                'ask': float('nan'), 
                'last': float('nan'),
                'bid_size': 0,
                'ask_size': 0
            }
    
    def get_latest_trade(self, symbol: str) -> Dict[str, Union[float, int]]:
        """
        Get the latest trade for a symbol using Alpaca's real-time data.
        
        Args:
            symbol: Symbol to get latest trade for
            
        Returns:
            Dictionary with 'price', 'size', 'timestamp' of latest trade
        """
        try:
            # Get latest trade from Alpaca with IEX feed
            trade = self.api.get_latest_trade(symbol, feed='iex')
            
            return {
                'price': float(trade.price) if trade.price else float('nan'),
                'size': int(trade.size) if trade.size else 0,
                'timestamp': trade.timestamp if hasattr(trade, 'timestamp') else None
            }
            
        except Exception as e:
            print(f"Error getting latest trade for {symbol}: {e}")
            return {
                'price': float('nan'),
                'size': 0,
                'timestamp': None
            }