"""
1. DATA HARVESTER - Enhanced with better feature engineering
"""
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

class StockDataHarvester:
    def __init__(self, ticker):
        self.ticker = ticker
        self.stock = yf.Ticker(ticker)
        
    def harvest_all_data(self, period="max", include_intraday=False):
        """
        Harvest all available data for a stock
        
        Args:
            period: "max", "10y", "5y", "2y", "1y", "6mo", "3mo", "1mo"
            include_intraday: If True, also fetches minute-level data (limited history)
        
        Returns:
            dict with different timeframe data
        """
        print(f"Harvesting data for {self.ticker}...")
        
        data = {}
        
        # Daily data (most history available)
        print("Fetching daily data...")
        data['daily'] = self.stock.history(period=period, interval="1d")
        
        # Weekly data
        print("Fetching weekly data...")
        data['weekly'] = self.stock.history(period=period, interval="1wk")
        
        # Monthly data
        print("Fetching monthly data...")
        data['monthly'] = self.stock.history(period=period, interval="1mo")
        
        if include_intraday:
            # Intraday data (limited to last 60 days for most granular intervals)
            print("Fetching intraday data (last 60 days)...")
            
            # 1-minute intervals (last 7 days)
            data['1min'] = self.stock.history(period="7d", interval="1m")
            
            # 5-minute intervals (last 60 days)
            data['5min'] = self.stock.history(period="60d", interval="5m")
            
            # 15-minute intervals (last 60 days)
            data['15min'] = self.stock.history(period="60d", interval="15m")
            
            # 30-minute intervals (last 60 days)
            data['30min'] = self.stock.history(period="60d", interval="30m")
            
            # Hourly intervals (last 730 days / 2 years)
            data['1hour'] = self.stock.history(period="730d", interval="1h")
        
        # Add fundamental info
        data['info'] = self.stock.info
        
        print(f"Harvest complete! Daily data points: {len(data['daily'])}")
        return data
    
    def get_spy_data(self, period="max"):
        """Get SPY (S&P 500) data for relative strength calculations"""
        spy = yf.Ticker("SPY")
        return spy.history(period=period, interval="1d")
    
    def add_technical_features(self, df, spy_data=None):
        """
        Add technical indicators to the dataframe
        ENHANCED with better feature engineering
        CRITICAL: All indicators use ONLY past data (no look-ahead bias)
        """
        if len(df) == 0:
            raise ValueError("Cannot add features to empty DataFrame")
        
        df = df.copy()
        
        # Ensure index is datetime
        if not isinstance(df.index, pd.DatetimeIndex):
            df.index = pd.to_datetime(df.index)
        
        # =================================================================
        # BASIC PRICE FEATURES
        # =================================================================
        df['price_change'] = df['Close'].diff()
        df['price_change_pct'] = df['Close'].pct_change() * 100
        
        # Moving averages
        df['MA5'] = df['Close'].rolling(window=5).mean()
        df['MA10'] = df['Close'].rolling(window=10).mean()
        df['MA20'] = df['Close'].rolling(window=20).mean()
        df['MA50'] = df['Close'].rolling(window=50).mean()
        df['MA200'] = df['Close'].rolling(window=200).mean()
        
        # =================================================================
        # HIGH PRIORITY IMPROVEMENT #1: OVERNIGHT PATTERNS
        # =================================================================
        # Most stock gains happen overnight - this is a real edge!
        df['overnight_return'] = ((df['Open'] - df['Close'].shift(1)) / df['Close'].shift(1)) * 100
        df['intraday_return'] = ((df['Close'] - df['Open']) / df['Open']) * 100
        
        # Overnight momentum
        df['overnight_momentum_3d'] = df['overnight_return'].rolling(3).mean()
        df['overnight_momentum_5d'] = df['overnight_return'].rolling(5).mean()
        
        # Gap detection
        df['gap_size'] = df['overnight_return'].abs()
        df['gap_up'] = (df['overnight_return'] > 0.5).astype(int)
        df['gap_down'] = (df['overnight_return'] < -0.5).astype(int)
        
        # =================================================================
        # HIGH PRIORITY IMPROVEMENT #2: ORDER FLOW / MICROSTRUCTURE
        # =================================================================
        # Buying vs selling pressure
        df['buy_volume'] = df['Volume'] * (df['Close'] > df['Open']).astype(int)
        df['sell_volume'] = df['Volume'] * (df['Close'] < df['Open']).astype(int)
        df['order_imbalance'] = np.where(
            df['Volume'] > 0,
            (df['buy_volume'] - df['sell_volume']) / df['Volume'],
            0
        )
        
        # Closing strength (where in daily range did it close?)
        df['closing_strength'] = np.where(
            (df['High'] - df['Low']) > 0,
            (df['Close'] - df['Low']) / (df['High'] - df['Low']),
            0.5
        )
        
        # Opening strength
        df['opening_strength'] = np.where(
            (df['High'] - df['Low']) > 0,
            (df['Open'] - df['Low']) / (df['High'] - df['Low']),
            0.5
        )
        
        # =================================================================
        # HIGH PRIORITY IMPROVEMENT #3: RELATIVE STRENGTH (vs market)
        # =================================================================
        if spy_data is not None:
            try:
                # Ensure SPY data has datetime index
                if not isinstance(spy_data.index, pd.DatetimeIndex):
                    spy_data.index = pd.to_datetime(spy_data.index)
                
                # Align dates properly (handle holidays, missing data)
                spy_returns = spy_data['Close'].pct_change() * 100
                spy_returns.name = 'spy_return'
                
                # Merge on date with forward fill for missing SPY data
                df = df.join(spy_returns, how='left')
                df['spy_return'] = df['spy_return'].ffill()  # Updated for pandas 2.0+
                df['spy_return'] = df['spy_return'].fillna(0)
                
                # Relative strength
                df['relative_strength'] = df['price_change_pct'] - df['spy_return']
                df['relative_strength_5d'] = df['relative_strength'].rolling(5).mean()
                df['relative_strength_20d'] = df['relative_strength'].rolling(20).mean()
                
                # Beta to market (rolling 30-day)
                def rolling_beta(stock_returns, market_returns, window=30):
                    result = []
                    for i in range(len(stock_returns)):
                        if i < window:
                            result.append(1.0)  # Default beta
                        else:
                            s = stock_returns.iloc[i-window:i]
                            m = market_returns.iloc[i-window:i]
                            
                            # Handle case where variance is zero
                            if len(s) > 0 and len(m) > 0:
                                covariance = np.cov(s, m)[0][1]
                                market_var = np.var(m)
                                beta = covariance / market_var if market_var != 0 else 1.0
                            else:
                                beta = 1.0
                            
                            result.append(beta)
                    return result
                
                df['beta_to_market'] = rolling_beta(df['price_change_pct'], df['spy_return'])
            
            except Exception as e:
                print(f"⚠️  Warning: Failed to calculate relative strength: {e}")
                df['relative_strength'] = 0
                df['relative_strength_5d'] = 0
                df['relative_strength_20d'] = 0
                df['beta_to_market'] = 1.0
        else:
            df['relative_strength'] = 0
            df['relative_strength_5d'] = 0
            df['relative_strength_20d'] = 0
            df['beta_to_market'] = 1.0
        
        # =================================================================
        # VOLUME INDICATORS
        # =================================================================
        df['volume_ma5'] = df['Volume'].rolling(window=5).mean()
        df['volume_ma20'] = df['Volume'].rolling(window=20).mean()
        df['volume_ratio'] = np.where(df['volume_ma20'] > 0, df['Volume'] / df['volume_ma20'], 1.0)
        
        # Volume surge detection
        df['volume_surge'] = (df['volume_ratio'] > 1.5).astype(int)
        
        # =================================================================
        # VOLATILITY MEASURES
        # =================================================================
        df['daily_range'] = df['High'] - df['Low']
        df['daily_range_pct'] = (df['daily_range'] / df['Close']) * 100
        df['volatility_20d'] = df['Close'].pct_change().rolling(20).std() * 100
        
        # Volatility regime
        df['avg_volatility'] = df['volatility_20d'].rolling(60).mean()
        df['volatility_regime'] = np.where(
            df['volatility_20d'] > df['avg_volatility'] * 1.5, 'high',
            np.where(df['volatility_20d'] < df['avg_volatility'] * 0.5, 'low', 'normal')
        )
        
        # =================================================================
        # TECHNICAL INDICATORS
        # =================================================================
        # RSI
        delta = df['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df['RSI'] = 100 - (100 / (1 + rs))
        
        # MACD
        exp1 = df['Close'].ewm(span=12, adjust=False).mean()
        exp2 = df['Close'].ewm(span=26, adjust=False).mean()
        df['MACD'] = exp1 - exp2
        df['MACD_signal'] = df['MACD'].ewm(span=9, adjust=False).mean()
        df['MACD_histogram'] = df['MACD'] - df['MACD_signal']
        
        # Bollinger Bands
        df['BB_middle'] = df['Close'].rolling(window=20).mean()
        bb_std = df['Close'].rolling(window=20).std()
        df['BB_upper'] = df['BB_middle'] + (bb_std * 2)
        df['BB_lower'] = df['BB_middle'] - (bb_std * 2)
        df['BB_width'] = (df['BB_upper'] - df['BB_lower']) / df['BB_middle']
        df['BB_position'] = (df['Close'] - df['BB_lower']) / (df['BB_upper'] - df['BB_lower'])
        
        # =================================================================
        # MARKET REGIME
        # =================================================================
        df['trend_regime'] = np.where(
            df['MA50'] > df['MA200'], 'bull',
            np.where(df['MA50'] < df['MA200'], 'bear', 'sideways')
        )
        
        # =================================================================
        # MOMENTUM FEATURES
        # =================================================================
        df['momentum_3d'] = df['Close'].pct_change(3) * 100
        df['momentum_5d'] = df['Close'].pct_change(5) * 100
        df['momentum_10d'] = df['Close'].pct_change(10) * 100
        
        # Trend features
        df['above_ma20'] = (df['Close'] > df['MA20']).astype(int)
        df['above_ma50'] = (df['Close'] > df['MA50']).astype(int)
        df['ma_cross'] = ((df['MA5'] > df['MA20']).astype(int) - 
                         (df['MA5'].shift(1) > df['MA20'].shift(1)).astype(int))
        
        # Price position in range
        df['price_position'] = np.where(
            (df['High'].rolling(20).max() - df['Low'].rolling(20).min()) > 0,
            (df['Close'] - df['Low'].rolling(20).min()) / (df['High'].rolling(20).max() - df['Low'].rolling(20).min()),
            0.5
        )
        
        # Consecutive days pattern
        df['consecutive_up'] = (df['price_change_pct'] > 0).astype(int)
        df['consecutive_down'] = (df['price_change_pct'] < 0).astype(int)
        for i in range(1, 4):
            df['consecutive_up'] += (df['price_change_pct'].shift(i) > 0).astype(int)
            df['consecutive_down'] += (df['price_change_pct'].shift(i) < 0).astype(int)
        
        # =================================================================
        # EXPECTED MOVEMENT
        # =================================================================
        df['avg_abs_change'] = df['price_change_pct'].abs().rolling(20).mean()
        
        # =================================================================
        # TARGETS (for training)
        # =================================================================
        df['next_day_close'] = df['Close'].shift(-1)
        df['next_day_return'] = ((df['next_day_close'] - df['Close']) / df['Close']) * 100
        df['next_day_up'] = (df['next_day_return'] > 0).astype(int)
        df['next_day_significant'] = (df['next_day_return'].abs() > 0.5).astype(int)
        
        # NEW: Multi-day targets for exit planning
        df['day2_close'] = df['Close'].shift(-2)
        df['day3_close'] = df['Close'].shift(-3)
        df['day5_close'] = df['Close'].shift(-5)
        
        df['day2_return'] = ((df['day2_close'] - df['Close']) / df['Close']) * 100
        df['day3_return'] = ((df['day3_close'] - df['Close']) / df['Close']) * 100
        df['day5_return'] = ((df['day5_close'] - df['Close']) / df['Close']) * 100
        
        # Peak price in next N days (for exit timing)
        df['peak_price_5d'] = df['High'].shift(-1).rolling(5).max()
        df['peak_return_5d'] = ((df['peak_price_5d'] - df['Close']) / df['Close']) * 100
        
        return df
    
    def validate_data_quality(self, df):
        """Check for data quality issues"""
        issues = []
        
        # Check for missing data
        missing_pct = (df.isnull().sum() / len(df)) * 100
        if missing_pct.max() > 5:
            issues.append(f"High missing data: {missing_pct.max():.1f}%")
        
        # Check for suspicious price changes
        large_moves = (df['price_change_pct'].abs() > 20).sum()
        if large_moves > len(df) * 0.01:
            issues.append(f"Suspicious large moves: {large_moves} days")
        
        # Check for zero volume days
        zero_volume = (df['Volume'] == 0).sum()
        if zero_volume > 0:
            issues.append(f"Zero volume days: {zero_volume}")
        
        if issues:
            print("\n⚠️  DATA QUALITY WARNINGS:")
            for issue in issues:
                print(f"   - {issue}")
        else:
            print("\n✓ Data quality checks passed")
        
        return issues
    
    def save_data(self, data, filename_prefix="stock_data"):
        """Save harvested data to CSV files"""
        for interval, df in data.items():
            if isinstance(df, pd.DataFrame):
                filename = f"{filename_prefix}_{self.ticker}_{interval}.csv"
                df.to_csv(filename)
                print(f"Saved {filename}")


# Example usage
if __name__ == "__main__":
    # Initialize harvester
    harvester = StockDataHarvester("AAPL")
    
    # Harvest all data
    all_data = harvester.harvest_all_data(period="max", include_intraday=False)
    
    # Get SPY data for relative strength
    spy_data = harvester.get_spy_data(period="max")
    
    # Add technical features (with SPY comparison)
    daily_with_features = harvester.add_technical_features(all_data['daily'], spy_data)
    
    # Validate data quality
    harvester.validate_data_quality(daily_with_features)
    
    # Preview new features
    print("\nNew Enhanced Features:")
    new_cols = ['overnight_return', 'order_imbalance', 'relative_strength', 
                'closing_strength', 'peak_return_5d']
    print(daily_with_features[new_cols].tail())
