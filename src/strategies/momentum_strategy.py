"""
Momentumfrom .database.db_manager import DatabaseManager
from ..config_manager import ConfigManager
from ..price_manager import PriceManagertrategy for NSE Paper Trading App
Monthly rebalancing strategy with multiple momentum and risk filters
"""

import sqlite3
import yfinance as yf
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional
from datetime import datetime, timedelta
import time
from ..database.db_manager import DatabaseManager
from ..config_manager import ConfigManager
import sys
import os
from dataclasses import dataclass


@dataclass
class MomentumFilterResult:
    """Data class to store filter results"""
    step_name: str
    stocks_in: int
    stocks_out: int
    remaining_stocks: List[str]
    filter_criteria: str
    eliminated_stocks: List[str]


class MomentumStrategy:
    """
    Monthly Momentum Strategy with Multi-Stage Filtering
    
    Strategy Overview:
    1. 12-Month Momentum (excluding latest month)
    2. Short-Term Momentum (3M & 6M above median)
    3. Volume Surge Filter (>150% of 60-day avg)
    4. Drawdown Filter (<15% max drawdown in 3M)
    5. Fundamental Filter (positive EPS growth 4 quarters)
    6. Volatility Percentile Filter (40th-80th percentile)
    7. Event-Driven Volatility Exclusion
    """
    
    def __init__(self, db_path: str = "data/nse_trading.db", config_path: str = "config/strategy_config.ini"):
        """
        Initialize the Momentum Strategy with external configuration.
        
        Args:
            db_path: Path to the SQLite database
            config_path: Path to the configuration file
        """
        from ..nse_database.nse_database import NSEDatabaseSelector
        from ..price_manager import PriceManager
        
        self.db_manager = DatabaseManager(db_path)
        self.config_manager = ConfigManager(config_path)
        
        # Load configuration
        self.config = self.config_manager.momentum_strategy
        
        # Initialize NSE database selector and price manager
        self.nse_selector = NSEDatabaseSelector(self.db_manager)
        self.price_manager = PriceManager(self.db_manager)
        
        self.strategy_results = []
        self.final_stocks = []
        
        # Load strategy parameters from configuration
        self.LOOKBACK_MONTHS_12 = self.config.lookback_months_12
        self.LOOKBACK_MONTHS_6 = self.config.lookback_months_6
        self.LOOKBACK_MONTHS_3 = self.config.lookback_months_3
        self.VOLUME_SURGE_THRESHOLD = self.config.volume_surge_threshold
        self.MAX_DRAWDOWN_THRESHOLD = self.config.max_drawdown_threshold
        self.MOMENTUM_12M_PERCENTILE = self.config.momentum_12m_percentile
        self.VOLATILITY_LOW_PERCENTILE = self.config.volatility_low_percentile
        self.VOLATILITY_HIGH_PERCENTILE = self.config.volatility_high_percentile
        self.EVENT_VOLATILITY_MULTIPLIER = self.config.event_volatility_multiplier
        self.REQUIRED_EPS_QUARTERS = self.config.required_eps_quarters
        self.MIN_TRADING_DAYS_REQUIRED = self.config.min_trading_days_required
        self.MAX_STOCKS_OUTPUT = self.config.max_stocks_output
        self.MIN_STOCKS_OUTPUT = self.config.min_stocks_output
        
        print(f"📋 Strategy initialized with external configuration:")
        print(f"   Volume Surge: {self.VOLUME_SURGE_THRESHOLD*100:.0f}%")
        print(f"   Max Drawdown: {self.MAX_DRAWDOWN_THRESHOLD*100:.0f}%")
        print(f"   EPS Quarters: {self.REQUIRED_EPS_QUARTERS}/4")
        
        self._create_strategy_tables()
    
    def _create_strategy_tables(self):
        """Create tables for storing strategy results"""
        with sqlite3.connect(self.db_manager.db_path) as conn:
            cursor = conn.cursor()
            
            # Create momentum strategy results table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS momentum_strategy_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_date DATE NOT NULL,
                    symbol TEXT NOT NULL,
                    company_name TEXT,
                    sector TEXT,
                    final_rank INTEGER,
                    momentum_12m REAL,
                    momentum_6m REAL,
                    momentum_3m REAL,
                    volume_surge_ratio REAL,
                    max_drawdown_3m REAL,
                    eps_growth_quarters INTEGER,
                    volatility_percentile REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create strategy filter tracking table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS momentum_filter_tracking (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_date DATE NOT NULL,
                    filter_step INTEGER NOT NULL,
                    filter_name TEXT NOT NULL,
                    stocks_input INTEGER NOT NULL,
                    stocks_output INTEGER NOT NULL,
                    filter_criteria TEXT,
                    eliminated_stocks TEXT,
                    remaining_stocks TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create price history table for momentum calculations
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS stock_price_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    date DATE NOT NULL,
                    open_price REAL,
                    high_price REAL,
                    low_price REAL,
                    close_price REAL,
                    volume INTEGER,
                    adj_close REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(symbol, date)
                )
            """)
            
            # Create indexes for performance
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_momentum_results_date ON momentum_strategy_results(run_date)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_filter_tracking_date ON momentum_filter_tracking(run_date)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_price_history_symbol_date ON stock_price_history(symbol, date)")
            
            conn.commit()
    
    def fetch_stock_price_data(self, symbol: str, period: str = "2y", use_cache: bool = True) -> Optional[pd.DataFrame]:
        """
        Fetch stock price data - from database cache if current week fresh, otherwise from Yahoo Finance
        
        Args:
            symbol: Stock symbol
            period: Period for data (only used if fetching from Yahoo)
            use_cache: Whether to use cached data from database
        """
        # Check if we should use cache based on current week freshness (if enabled in config)
        if use_cache and self.config_manager.data_sources.use_current_week_freshness:
            # Use the new current week freshness logic
            is_current_week_fresh = self.price_manager.is_data_current_week_fresh(symbol)
            
            if is_current_week_fresh:
                cached_data = self.price_manager.get_price_data_from_db(symbol, days_back=500)
                if cached_data is not None and len(cached_data) >= self.MIN_TRADING_DAYS_REQUIRED:
                    print(f"   Fetching {symbol}... ✅ (current week cache)")
                    return cached_data
            
            # If data is not from current week, we'll fetch fresh data
            if not is_current_week_fresh:
                print(f"   Fetching {symbol}... 🔄 (refreshing - data older than current week)")
            else:
                print(f"   Fetching {symbol}... 🔄 (insufficient cached data)")
        
        elif use_cache:
            # Fallback to standard cache logic if current week freshness is disabled
            cached_data = self.price_manager.get_price_data_from_db(symbol, days_back=500)
            if cached_data is not None and len(cached_data) >= self.MIN_TRADING_DAYS_REQUIRED:
                print(f"   Fetching {symbol}... ✅ (standard cache)")
                return cached_data
        
        # Fallback to Yahoo Finance if cache miss or data not current week fresh
        try:
            yahoo_symbol = f"{symbol}.NS"
            stock = yf.Ticker(yahoo_symbol)
            data = stock.history(period=period)
            
            if data.empty:
                print(f"No data found for {symbol}")
                return None
            
            # Store in database for future use
            self.price_manager._store_price_data(symbol, data)
            print(f"   Fetching {symbol}... ✅ (fresh from API)")
            return data
            
        except Exception as e:
            print(f"Error fetching data for {symbol}: {e}")
            return None
    
    def _store_price_data(self, symbol: str, data: pd.DataFrame):
        """Store price data in database"""
        try:
            with sqlite3.connect(self.db_manager.db_path) as conn:
                for date, row in data.iterrows():
                    cursor = conn.cursor()
                    cursor.execute("""
                        INSERT OR REPLACE INTO stock_price_history 
                        (symbol, date, open_price, high_price, low_price, close_price, volume, adj_close)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        symbol,
                        date.strftime('%Y-%m-%d'),
                        float(row['Open']),
                        float(row['High']),
                        float(row['Low']),
                        float(row['Close']),
                        int(row['Volume']),
                        float(row['Close'])  # Using Close as Adj Close for simplicity
                    ))
                conn.commit()
        except Exception as e:
            print(f"Error storing price data for {symbol}: {e}")
    
    def calculate_momentum(self, price_data: pd.DataFrame, months: int, exclude_latest_month: bool = False) -> float:
        """Calculate momentum over specified period"""
        try:
            if price_data.empty or len(price_data) < 30:  # Need at least 30 days
                return 0.0
            
            # Calculate approximate trading days for the period
            trading_days = months * 21  # Approximately 21 trading days per month
            
            if exclude_latest_month:
                # Exclude latest month (21 trading days)
                end_idx = -21 if len(price_data) > 21 else 0
                start_idx = max(0, end_idx - trading_days)
                if end_idx == 0:
                    relevant_data = price_data.iloc[:start_idx] if start_idx > 0 else price_data
                else:
                    relevant_data = price_data.iloc[start_idx:end_idx]
            else:
                start_idx = max(0, len(price_data) - trading_days)
                relevant_data = price_data.iloc[start_idx:]
            
            if len(relevant_data) < 2:
                return 0.0
            
            start_price = relevant_data['Close'].iloc[0]
            end_price = relevant_data['Close'].iloc[-1]
            
            if start_price == 0:
                return 0.0
            
            momentum = (end_price - start_price) / start_price
            return momentum
            
        except Exception as e:
            print(f"Error calculating momentum: {e}")
            return 0.0
    
    def calculate_volume_surge(self, price_data: pd.DataFrame) -> float:
        """Calculate volume surge ratio (current week vs 60-day average)"""
        try:
            if len(price_data) < 60:
                return 0.0
            
            # Get last 5 trading days (current week)
            current_week_volume = price_data['Volume'].tail(5).mean()
            
            # Get 60-day average volume
            avg_60d_volume = price_data['Volume'].tail(60).mean()
            
            if avg_60d_volume == 0:
                return 0.0
            
            surge_ratio = current_week_volume / avg_60d_volume
            return surge_ratio
            
        except Exception as e:
            print(f"Error calculating volume surge: {e}")
            return 0.0
    
    def calculate_max_drawdown(self, price_data: pd.DataFrame, months: int = 3) -> float:
        """Calculate maximum drawdown over specified period"""
        try:
            trading_days = months * 21
            recent_data = price_data.tail(trading_days)
            
            if len(recent_data) < 2:
                return 0.0
            
            # Calculate rolling maximum
            rolling_max = recent_data['Close'].expanding().max()
            
            # Calculate drawdown
            drawdown = (recent_data['Close'] - rolling_max) / rolling_max
            
            # Get maximum drawdown (most negative value)
            max_drawdown = abs(drawdown.min())
            
            return max_drawdown
            
        except Exception as e:
            print(f"Error calculating max drawdown: {e}")
            return 0.0
    
    def calculate_volatility(self, price_data: pd.DataFrame, months: int = 3) -> float:
        """Calculate annualized volatility"""
        try:
            trading_days = months * 21
            recent_data = price_data.tail(trading_days)
            
            if len(recent_data) < 2:
                return 0.0
            
            # Calculate daily returns
            returns = recent_data['Close'].pct_change().dropna()
            
            if len(returns) == 0:
                return 0.0
            
            # Annualized volatility
            volatility = returns.std() * np.sqrt(252)
            
            return volatility
            
        except Exception as e:
            print(f"Error calculating volatility: {e}")
            return 0.0
    
    def get_eps_growth_mock(self, symbol: str) -> int:
        """
        Mock EPS growth check (returns random quarters for demo)
        In production, this would integrate with fundamental data APIs
        """
        # For demo purposes, randomly assign 0-4 quarters of positive growth
        import random
        random.seed(hash(symbol) % 1000)  # Consistent results for same symbol
        return random.randint(0, 4)
    
    def run_momentum_strategy(self, run_date: str = None) -> Dict:
        """
        Run the complete momentum strategy
        
        Returns:
            Dict with strategy results and filter tracking
        """
        if run_date is None:
            run_date = datetime.now().strftime('%Y-%m-%d')
        
        print(f"\n🎯 Running Momentum Strategy for {run_date}")
        print("=" * 60)
        
        # Reset results
        self.strategy_results = []
        self.final_stocks = []
        
        # Get NSE Top 50 stocks
        nse_stocks = self.db_manager.get_nse_top50_stocks()
        if nse_stocks.empty:
            print("❌ No NSE stocks found. Please setup NSE database first.")
            return {'error': 'No NSE stocks found'}
        
        initial_stocks = nse_stocks['symbol'].tolist()
        print(f"📊 Starting with {len(initial_stocks)} NSE Top 50 stocks")
        
        # Step 1: Fetch price data for all stocks
        print("\n📈 Step 1: Fetching price data...")
        
        # Check current week freshness first (if enabled)
        if self.config_manager.data_sources.use_current_week_freshness:
            overall_freshness = self.price_manager.is_data_current_week_fresh()
            if overall_freshness:
                print("   ✅ Data is current week fresh (using cached data when available)")
            else:
                print("   🔄 Data is older than current week (will refresh as needed)")
        else:
            print("   📊 Using standard caching logic (current week freshness disabled)")
        
        stock_data = {}
        valid_stocks = []
        cache_hits = 0
        api_calls = 0
        
        for symbol in initial_stocks:
            # Use the updated fetch method with current week freshness logic
            price_data = self.fetch_stock_price_data(symbol, use_cache=True)
            
            if price_data is not None and len(price_data) >= self.MIN_TRADING_DAYS_REQUIRED:
                stock_data[symbol] = price_data
                valid_stocks.append(symbol)
                
                # Track if it came from cache or API based on the freshness check
                if (self.config_manager.data_sources.use_current_week_freshness and 
                    self.price_manager.is_data_current_week_fresh(symbol)):
                    cache_hits += 1
                else:
                    api_calls += 1
            
            # Add configurable rate limiting only for API calls
            if api_calls > 0 and symbol != initial_stocks[-1]:  # Don't delay after last stock
                time.sleep(self.config_manager.data_sources.rate_limit_delay)
        
        if self.config_manager.data_sources.use_current_week_freshness:
            print(f"✅ Retrieved data for {len(valid_stocks)} stocks ({cache_hits} current week cached, {api_calls} API calls)")
        else:
            print(f"✅ Retrieved data for {len(valid_stocks)} stocks ({cache_hits} cached, {api_calls} API calls)")
        
        # Step 2: 12-Month Momentum Filter
        print("\n🔍 Step 2: 12-Month Momentum Ranking...")
        momentum_12m_data = []
        
        for symbol in valid_stocks:
            momentum_12m = self.calculate_momentum(
                stock_data[symbol], 
                self.LOOKBACK_MONTHS_12, 
                exclude_latest_month=True
            )
            momentum_12m_data.append({
                'symbol': symbol,
                'momentum_12m': momentum_12m
            })
        
        # Sort by 12-month momentum
        momentum_12m_data.sort(key=lambda x: x['momentum_12m'], reverse=True)
        
        # Take top momentum percentile for next filter
        top_momentum_count = int(len(momentum_12m_data) * (self.MOMENTUM_12M_PERCENTILE / 100))
        top_momentum_stocks = [item['symbol'] for item in momentum_12m_data[:top_momentum_count]]
        
        eliminated = [item['symbol'] for item in momentum_12m_data[top_momentum_count:]]
        self._log_filter_result(
            run_date, 1, "12-Month Momentum Ranking",
            len(valid_stocks), len(top_momentum_stocks),
            f"Top {self.MOMENTUM_12M_PERCENTILE}% by 12-month momentum (excluding latest month)",
            eliminated, top_momentum_stocks
        )
        
        # Step 3: Short-Term Momentum Filter (SIMPLIFIED - PASS ALL STOCKS)
        print("\n🔍 Step 3: Short-Term Momentum Filter...")
        
        # Calculate momentum data for reporting (but don't filter)
        stock_momentum_data = {}
        for symbol in top_momentum_stocks:
            momentum_3m = self.calculate_momentum(stock_data[symbol], self.LOOKBACK_MONTHS_3)
            momentum_6m = self.calculate_momentum(stock_data[symbol], self.LOOKBACK_MONTHS_6)
            stock_momentum_data[symbol] = {
                'momentum_3m': momentum_3m,
                'momentum_6m': momentum_6m
            }
        
        # Simply pass all stocks from previous step
        short_term_stocks = top_momentum_stocks.copy()
        
        eliminated = []  # No stocks eliminated
        self._log_filter_result(
            run_date, 2, "Short-Term Momentum Filter",
            len(top_momentum_stocks), len(short_term_stocks),
            "SIMPLIFIED: All stocks pass (filter disabled)",
            eliminated, short_term_stocks
        )
        
        # Step 4: Volume Surge Filter
        print("\n🔍 Step 4: Volume Surge Filter...")
        volume_surge_stocks = []
        
        for symbol in short_term_stocks:
            volume_surge = self.calculate_volume_surge(stock_data[symbol])
            if volume_surge >= self.VOLUME_SURGE_THRESHOLD:
                volume_surge_stocks.append(symbol)
        
        eliminated = [s for s in short_term_stocks if s not in volume_surge_stocks]
        self._log_filter_result(
            run_date, 3, "Volume Surge Filter",
            len(short_term_stocks), len(volume_surge_stocks),
            f"Volume surge >= {self.VOLUME_SURGE_THRESHOLD*100}% of 60-day average",
            eliminated, volume_surge_stocks
        )
        
        # Step 5: Drawdown Filter
        print("\n🔍 Step 5: Drawdown Filter...")
        drawdown_filtered_stocks = []
        
        for symbol in volume_surge_stocks:
            max_drawdown = self.calculate_max_drawdown(stock_data[symbol], self.LOOKBACK_MONTHS_3)
            if max_drawdown <= self.MAX_DRAWDOWN_THRESHOLD:
                drawdown_filtered_stocks.append(symbol)
        
        eliminated = [s for s in volume_surge_stocks if s not in drawdown_filtered_stocks]
        self._log_filter_result(
            run_date, 4, "Drawdown Filter",
            len(volume_surge_stocks), len(drawdown_filtered_stocks),
            f"Max drawdown <= {self.MAX_DRAWDOWN_THRESHOLD*100}% in 3 months",
            eliminated, drawdown_filtered_stocks
        )
        
        # Step 6: Fundamental Filter (Mock EPS Growth)
        print("\n🔍 Step 6: Fundamental Filter (EPS Growth)...")
        fundamental_filtered_stocks = []
        
        for symbol in drawdown_filtered_stocks:
            eps_quarters = self.get_eps_growth_mock(symbol)
            if eps_quarters == 4:  # All 4 quarters positive
                fundamental_filtered_stocks.append(symbol)
        
        eliminated = [s for s in drawdown_filtered_stocks if s not in fundamental_filtered_stocks]
        self._log_filter_result(
            run_date, 5, "Fundamental Filter",
            len(drawdown_filtered_stocks), len(fundamental_filtered_stocks),
            "Positive EPS growth in all 4 quarters",
            eliminated, fundamental_filtered_stocks
        )
        
        # Step 7: Volatility Percentile Filter
        print("\n🔍 Step 7: Volatility Percentile Filter...")
        volatilities = []
        stock_volatility_data = {}
        
        for symbol in fundamental_filtered_stocks:
            volatility = self.calculate_volatility(stock_data[symbol])
            volatilities.append(volatility)
            stock_volatility_data[symbol] = volatility
        
        if volatilities:
            vol_40th = np.percentile(volatilities, self.VOLATILITY_LOW_PERCENTILE)
            vol_80th = np.percentile(volatilities, self.VOLATILITY_HIGH_PERCENTILE)
            
            volatility_filtered_stocks = []
            for symbol in fundamental_filtered_stocks:
                vol = stock_volatility_data[symbol]
                if vol_40th <= vol <= vol_80th:
                    volatility_filtered_stocks.append(symbol)
        else:
            volatility_filtered_stocks = fundamental_filtered_stocks
            vol_40th = vol_80th = 0
        
        eliminated = [s for s in fundamental_filtered_stocks if s not in volatility_filtered_stocks]
        self._log_filter_result(
            run_date, 6, "Volatility Percentile Filter",
            len(fundamental_filtered_stocks), len(volatility_filtered_stocks),
            f"Volatility between {self.VOLATILITY_LOW_PERCENTILE}th-{self.VOLATILITY_HIGH_PERCENTILE}th percentile ({vol_40th:.4f}-{vol_80th:.4f})",
            eliminated, volatility_filtered_stocks
        )
        
        # Step 8: Event-Driven Volatility Exclusion (Simplified)
        print("\n🔍 Step 8: Event-Driven Volatility Exclusion...")
        # Simplified: exclude stocks with extremely high recent volatility
        final_filtered_stocks = []
        
        for symbol in volatility_filtered_stocks:
            recent_vol = self.calculate_volatility(stock_data[symbol], months=1)
            avg_vol = stock_volatility_data[symbol]
            
            # Exclude if recent volatility is >200% of average volatility
            if recent_vol <= avg_vol * 2.0:
                final_filtered_stocks.append(symbol)
        
        eliminated = [s for s in volatility_filtered_stocks if s not in final_filtered_stocks]
        self._log_filter_result(
            run_date, 7, "Event-Driven Volatility Exclusion",
            len(volatility_filtered_stocks), len(final_filtered_stocks),
            "Recent volatility <= 200% of average volatility",
            eliminated, final_filtered_stocks
        )
        
        # Final Ranking and Storage
        print("\n🏆 Final Ranking and Storage...")
        final_results = []
        
        for rank, symbol in enumerate(final_filtered_stocks, 1):
            company_info = nse_stocks[nse_stocks['symbol'] == symbol].iloc[0] if len(nse_stocks[nse_stocks['symbol'] == symbol]) > 0 else {}
            
            result = {
                'rank': rank,
                'symbol': symbol,
                'company_name': company_info.get('company_name', 'Unknown'),
                'sector': company_info.get('sector', 'Unknown'),
                'momentum_12m': next((item['momentum_12m'] for item in momentum_12m_data if item['symbol'] == symbol), 0),
                'momentum_6m': stock_momentum_data.get(symbol, {}).get('momentum_6m', 0),
                'momentum_3m': stock_momentum_data.get(symbol, {}).get('momentum_3m', 0),
                'volume_surge': self.calculate_volume_surge(stock_data[symbol]) if symbol in stock_data else 0,
                'max_drawdown': self.calculate_max_drawdown(stock_data[symbol]) if symbol in stock_data else 0,
                'volatility_percentile': self._calculate_percentile(stock_volatility_data.get(symbol, 0), volatilities),
                'eps_quarters': self.get_eps_growth_mock(symbol)
            }
            final_results.append(result)
        
        # Store results in database
        self._store_strategy_results(run_date, final_results)
        
        self.final_stocks = final_results
        
        # Print summary
        print(f"\n✅ Strategy completed successfully!")
        print(f"📈 Final selected stocks: {len(final_results)}")
        
        return {
            'run_date': run_date,
            'initial_stocks_count': len(initial_stocks),
            'final_stocks_count': len(final_results),
            'final_stocks': final_results,
            'filter_results': self.strategy_results
        }
    
    def _calculate_percentile(self, value: float, value_list: List[float]) -> float:
        """Calculate percentile of value in list"""
        if not value_list:
            return 0.0
        
        sorted_values = sorted(value_list)
        position = 0
        for i, v in enumerate(sorted_values):
            if value <= v:
                position = i
                break
        
        percentile = (position / len(sorted_values)) * 100
        return percentile
    
    def _log_filter_result(self, run_date: str, step: int, filter_name: str, 
                          stocks_in: int, stocks_out: int, criteria: str,
                          eliminated: List[str], remaining: List[str]):
        """Log filter result for tracking"""
        result = MomentumFilterResult(
            step_name=filter_name,
            stocks_in=stocks_in,
            stocks_out=stocks_out,
            remaining_stocks=remaining,
            filter_criteria=criteria,
            eliminated_stocks=eliminated
        )
        
        self.strategy_results.append(result)
        
        print(f"   📊 {filter_name}:")
        print(f"      Input: {stocks_in} stocks")
        print(f"      Output: {stocks_out} stocks")
        print(f"      Eliminated: {len(eliminated)} stocks")
        print(f"      Criteria: {criteria}")
        
        # Store in database
        with sqlite3.connect(self.db_manager.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO momentum_filter_tracking 
                (run_date, filter_step, filter_name, stocks_input, stocks_output, 
                 filter_criteria, eliminated_stocks, remaining_stocks)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                run_date, step, filter_name, stocks_in, stocks_out,
                criteria, ','.join(eliminated), ','.join(remaining)
            ))
            conn.commit()
    
    def _store_strategy_results(self, run_date: str, results: List[Dict]):
        """Store final strategy results in database"""
        with sqlite3.connect(self.db_manager.db_path) as conn:
            cursor = conn.cursor()
            
            # Clear previous results for this date
            cursor.execute("DELETE FROM momentum_strategy_results WHERE run_date = ?", (run_date,))
            
            # Insert new results
            for result in results:
                cursor.execute("""
                    INSERT INTO momentum_strategy_results 
                    (run_date, symbol, company_name, sector, final_rank, momentum_12m, 
                     momentum_6m, momentum_3m, volume_surge_ratio, max_drawdown_3m, 
                     eps_growth_quarters, volatility_percentile)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    run_date, result['symbol'], result['company_name'], result['sector'],
                    result['rank'], result['momentum_12m'], result['momentum_6m'],
                    result['momentum_3m'], result['volume_surge'], result['max_drawdown'],
                    result['eps_quarters'], result['volatility_percentile']
                ))
            
            conn.commit()
    
    def get_latest_strategy_results(self) -> pd.DataFrame:
        """Get latest strategy results from database"""
        try:
            with sqlite3.connect(self.db_manager.db_path) as conn:
                query = """
                    SELECT * FROM momentum_strategy_results 
                    WHERE run_date = (
                        SELECT MAX(run_date) FROM momentum_strategy_results
                    )
                    ORDER BY final_rank
                """
                return pd.read_sql_query(query, conn)
        except Exception as e:
            print(f"Error retrieving strategy results: {e}")
            return pd.DataFrame()
    
    def display_strategy_results(self, run_date: str = None):
        """Display strategy results in a formatted table"""
        if run_date:
            query = "SELECT * FROM momentum_strategy_results WHERE run_date = ? ORDER BY final_rank"
            params = (run_date,)
        else:
            query = """
                SELECT * FROM momentum_strategy_results 
                WHERE run_date = (SELECT MAX(run_date) FROM momentum_strategy_results)
                ORDER BY final_rank
            """
            params = ()
        
        try:
            with sqlite3.connect(self.db_manager.db_path) as conn:
                results_df = pd.read_sql_query(query, conn, params=params)
            
            if results_df.empty:
                print("No strategy results found.")
                return
            
            print(f"\n🏆 Momentum Strategy Results - {results_df.iloc[0]['run_date']}")
            print("=" * 120)
            print(f"{'Rank':<4} {'Symbol':<12} {'Company':<30} {'Sector':<15} {'12M%':<8} {'6M%':<8} {'3M%':<8} {'Vol':<6} {'DD%':<6}")
            print("-" * 120)
            
            for _, row in results_df.iterrows():
                print(f"{row['final_rank']:<4} {row['symbol']:<12} {row['company_name'][:29]:<30} "
                      f"{row['sector'][:14]:<15} {row['momentum_12m']*100:6.1f}% {row['momentum_6m']*100:6.1f}% "
                      f"{row['momentum_3m']*100:6.1f}% {row['volume_surge_ratio']:5.1f} {row['max_drawdown_3m']*100:5.1f}%")
            
            print("-" * 120)
            print(f"Total selected stocks: {len(results_df)}")
            
        except Exception as e:
            print(f"Error displaying results: {e}")


def main():
    """Main function to run momentum strategy"""
    print("🎯 NSE Paper Trading App - Momentum Strategy")
    print("=" * 50)
    
    strategy = MomentumStrategy()
    
    while True:
        print("\nMomentum Strategy Options:")
        print("1. 🚀 Run Monthly Momentum Strategy")
        print("2. 📊 Display Latest Results") 
        print("3. 📈 Display Results by Date")
        print("4. 🔍 View Filter Tracking")
        print("5. 🚪 Exit")
        
        choice = input("\nEnter your choice (1-5): ").strip()
        
        if choice == '1':
            print("\n🚀 Running Momentum Strategy...")
            results = strategy.run_momentum_strategy()
            if 'error' not in results:
                print(f"\n✅ Strategy completed! {results['final_stocks_count']} stocks selected.")
                strategy.display_strategy_results()
        
        elif choice == '2':
            strategy.display_strategy_results()
        
        elif choice == '3':
            date = input("Enter date (YYYY-MM-DD) or press Enter for latest: ").strip()
            if date:
                strategy.display_strategy_results(date)
            else:
                strategy.display_strategy_results()
        
        elif choice == '4':
            # Display filter tracking
            try:
                with sqlite3.connect(strategy.db_manager.db_path) as conn:
                    tracking_df = pd.read_sql_query("""
                        SELECT filter_step, filter_name, stocks_input, stocks_output, filter_criteria
                        FROM momentum_filter_tracking 
                        WHERE run_date = (SELECT MAX(run_date) FROM momentum_filter_tracking)
                        ORDER BY filter_step
                    """, conn)
                
                if not tracking_df.empty:
                    print("\n🔍 Filter Tracking Results:")
                    print("=" * 80)
                    for _, row in tracking_df.iterrows():
                        print(f"Step {row['filter_step']}: {row['filter_name']}")
                        print(f"   {row['stocks_input']} → {row['stocks_output']} stocks")
                        print(f"   Criteria: {row['filter_criteria']}")
                        print()
                else:
                    print("No filter tracking data found.")
            except Exception as e:
                print(f"Error displaying filter tracking: {e}")
        
        elif choice == '5':
            print("Goodbye!")
            break
        
        else:
            print("Invalid choice. Please try again.")


if __name__ == "__main__":
    main()
