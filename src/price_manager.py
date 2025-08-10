"""
Price Manager for NSE Paper Trading App
Handles batch price updates and retrieval from database
"""

import sqlite3
import yfinance as yf
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import time
from .database.db_manager import DatabaseManager


class PriceManager:
    """
    Manages stock price data with batch operations and database caching
    """
    
    def __init__(self, db_manager: DatabaseManager):
        """Initialize Price Manager"""
        self.db_manager = db_manager
        self._ensure_price_tables()
    
    def _ensure_price_tables(self):
        """Ensure price history tables exist"""
        with sqlite3.connect(self.db_manager.db_path) as conn:
            cursor = conn.cursor()
            
            # Enhanced price history table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS stock_price_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    date DATE NOT NULL,
                    open REAL,
                    high REAL,
                    low REAL,
                    close REAL,
                    volume INTEGER,
                    adj_close REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(symbol, date)
                )
            """)
            
            # Price update tracking table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS price_update_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    update_date DATE NOT NULL,
                    records_updated INTEGER DEFAULT 0,
                    success BOOLEAN DEFAULT TRUE,
                    error_message TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(symbol, update_date)
                )
            """)
            
            # Indexes for performance
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_price_history_symbol_date ON stock_price_history(symbol, date)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_price_history_symbol ON stock_price_history(symbol)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_price_update_log_date ON price_update_log(update_date)")
            
            conn.commit()
    
    def batch_update_all_prices(self, period: str = "2y", rate_limit: float = 0.3) -> Dict:
        """
        Batch update prices for all NSE Top 50 stocks
        
        Args:
            period: Yahoo Finance period (1y, 2y, 5y, etc.)
            rate_limit: Delay between API calls in seconds
            
        Returns:
            Dict with update statistics
        """
        print("🔄 Starting batch price update for all NSE stocks...")
        
        # Get all NSE stocks
        nse_stocks = self.db_manager.get_nse_top50_stocks()
        if nse_stocks.empty:
            return {'error': 'No NSE stocks found in database'}
        
        symbols = nse_stocks['symbol'].tolist()
        update_date = datetime.now().date()
        
        stats = {
            'total_symbols': len(symbols),
            'successful_updates': 0,
            'failed_updates': 0,
            'total_records_added': 0,
            'start_time': datetime.now(),
            'errors': []
        }
        
        print(f"📊 Updating prices for {len(symbols)} stocks...")
        
        for i, symbol in enumerate(symbols, 1):
            print(f"   [{i:2d}/{len(symbols)}] Updating {symbol}...", end=" ")
            
            try:
                # Fetch price data
                yahoo_symbol = f"{symbol}.NS"
                stock = yf.Ticker(yahoo_symbol)
                data = stock.history(period=period)
                
                if data.empty:
                    print("❌ No data")
                    self._log_update_result(symbol, update_date, 0, False, "No data available")
                    stats['failed_updates'] += 1
                    continue
                
                # Store in database
                records_added = self._store_price_data(symbol, data)
                self._log_update_result(symbol, update_date, records_added, True, None)
                
                stats['successful_updates'] += 1
                stats['total_records_added'] += records_added
                print(f"✅ {records_added} records")
                
            except Exception as e:
                error_msg = str(e)
                print(f"❌ Error: {error_msg}")
                self._log_update_result(symbol, update_date, 0, False, error_msg)
                stats['failed_updates'] += 1
                stats['errors'].append({'symbol': symbol, 'error': error_msg})
            
            # Rate limiting
            if i < len(symbols):  # Don't delay after last stock
                time.sleep(rate_limit)
        
        stats['end_time'] = datetime.now()
        stats['duration'] = stats['end_time'] - stats['start_time']
        
        print(f"\n✅ Batch update completed!")
        print(f"   ✅ Successful: {stats['successful_updates']}")
        print(f"   ❌ Failed: {stats['failed_updates']}")
        print(f"   📊 Total records: {stats['total_records_added']}")
        print(f"   ⏱️ Duration: {stats['duration']}")
        
        return stats
    
    def _store_price_data(self, symbol: str, price_data: pd.DataFrame) -> int:
        """Store price data in database"""
        records_added = 0
        
        with sqlite3.connect(self.db_manager.db_path) as conn:
            cursor = conn.cursor()
            
            for date, row in price_data.iterrows():
                try:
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
                    records_added += 1
                except Exception as e:
                    print(f"Error storing {symbol} data for {date}: {e}")
                    continue
            
            conn.commit()
        
        return records_added
    
    def _log_update_result(self, symbol: str, update_date, records_updated: int, success: bool, error_message: Optional[str]):
        """Log update result"""
        with sqlite3.connect(self.db_manager.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO price_update_log 
                (symbol, update_date, records_updated, success, error_message)
                VALUES (?, ?, ?, ?, ?)
            """, (symbol, update_date, records_updated, success, error_message))
            conn.commit()
    
    def get_price_data_from_db(self, symbol: str, days_back: int = 500) -> Optional[pd.DataFrame]:
        """
        Get price data from database instead of Yahoo Finance
        
        Args:
            symbol: Stock symbol
            days_back: Number of days to look back
            
        Returns:
            DataFrame with price data or None if not found
        """
        start_date = (datetime.now() - timedelta(days=days_back)).strftime('%Y-%m-%d')
        
        with sqlite3.connect(self.db_manager.db_path) as conn:
            query = """
                SELECT date, open_price, high_price, low_price, close_price, volume, adj_close
                FROM stock_price_history 
                WHERE symbol = ? AND date >= ?
                ORDER BY date ASC
            """
            
            df = pd.read_sql_query(query, conn, params=(symbol, start_date))
            
            if df.empty:
                return None
            
            # Convert to datetime index and rename columns to match yfinance format
            df['date'] = pd.to_datetime(df['date'])
            df.set_index('date', inplace=True)
            df.columns = ['Open', 'High', 'Low', 'Close', 'Volume', 'Adj Close']
            
            return df
    
    def get_latest_price_dates(self) -> Dict[str, str]:
        """Get the latest price date for each stock"""
        with sqlite3.connect(self.db_manager.db_path) as conn:
            query = """
                SELECT symbol, MAX(date) as latest_date
                FROM stock_price_history 
                GROUP BY symbol
            """
            
            cursor = conn.cursor()
            cursor.execute(query)
            results = cursor.fetchall()
            
            return {symbol: date for symbol, date in results}
    
    def get_update_statistics(self, days_back: int = 7) -> Dict:
        """Get update statistics for recent days"""
        start_date = (datetime.now() - timedelta(days=days_back)).strftime('%Y-%m-%d')
        
        with sqlite3.connect(self.db_manager.db_path) as conn:
            query = """
                SELECT 
                    update_date,
                    COUNT(*) as total_updates,
                    SUM(CASE WHEN success = 1 THEN 1 ELSE 0 END) as successful_updates,
                    SUM(CASE WHEN success = 0 THEN 1 ELSE 0 END) as failed_updates,
                    SUM(records_updated) as total_records
                FROM price_update_log 
                WHERE update_date >= ?
                GROUP BY update_date
                ORDER BY update_date DESC
            """
            
            df = pd.read_sql_query(query, conn, params=(start_date,))
            return df.to_dict('records')
    
    def check_data_freshness(self, max_age_days: int = 7) -> Dict:
        """Check if price data is fresh enough"""
        latest_dates = self.get_latest_price_dates()
        cutoff_date = (datetime.now() - timedelta(days=max_age_days)).date()
        
        stale_symbols = []
        fresh_symbols = []
        
        for symbol, latest_date_str in latest_dates.items():
            latest_date = datetime.strptime(latest_date_str, '%Y-%m-%d').date()
            if latest_date < cutoff_date:
                stale_symbols.append({'symbol': symbol, 'latest_date': latest_date_str})
            else:
                fresh_symbols.append({'symbol': symbol, 'latest_date': latest_date_str})
        
        return {
            'total_symbols': len(latest_dates),
            'fresh_count': len(fresh_symbols),
            'stale_count': len(stale_symbols),
            'stale_symbols': stale_symbols,
            'needs_update': len(stale_symbols) > 0
        }
    
    def is_data_current_week_fresh(self, symbol: str = None) -> bool:
        """
        Check if data is from current week (after Friday) to determine if cache should be used
        
        Logic:
        - If today is Saturday/Sunday: Check if data is from this Friday or later
        - If today is Monday-Friday: Check if data is from last Friday or later
        
        Args:
            symbol: Specific symbol to check, if None checks overall freshness
            
        Returns:
            bool: True if data is fresh enough for current week trading
        """
        from datetime import datetime, timedelta
        
        now = datetime.now()
        current_weekday = now.weekday()  # Monday=0, Sunday=6
        
        # Find the most recent Friday
        if current_weekday >= 5:  # Saturday (5) or Sunday (6)
            # Current week's Friday
            days_since_friday = current_weekday - 4  # Friday is weekday 4
            last_friday = now.date() - timedelta(days=days_since_friday)
        else:  # Monday (0) to Friday (4)
            # Previous week's Friday
            days_since_friday = current_weekday + 3  # Days back to last Friday
            last_friday = now.date() - timedelta(days=days_since_friday)
        
        if symbol:
            # Check specific symbol
            latest_dates = self.get_latest_price_dates()
            if symbol not in latest_dates:
                return False
            
            latest_date = datetime.strptime(latest_dates[symbol], '%Y-%m-%d').date()
            return latest_date >= last_friday
        else:
            # Check overall freshness
            latest_dates = self.get_latest_price_dates()
            if not latest_dates:
                return False
            
            # Consider data fresh if majority of symbols have data from last Friday or later
            fresh_count = 0
            total_count = len(latest_dates)
            
            for symbol_name, latest_date_str in latest_dates.items():
                latest_date = datetime.strptime(latest_date_str, '%Y-%m-%d').date()
                if latest_date >= last_friday:
                    fresh_count += 1
            
            # Return True if at least 80% of data is from current week
            return (fresh_count / total_count) >= 0.8 if total_count > 0 else False
