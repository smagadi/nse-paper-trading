"""
Database manager for NSE Paper Trading App
Handles SQLite database operations for storing stock universe data
"""

import sqlite3
import os
from typing import List, Dict, Optional
import pandas as pd
from datetime import datetime


class DatabaseManager:
    """Manages SQLite database operations for the NSE Paper Trading App"""
    
    def __init__(self, db_path: str = "data/nse_trading.db"):
        """Initialize database manager with database path"""
        self.db_path = db_path
        self._ensure_data_directory()
        self._create_tables()
    
    def _ensure_data_directory(self):
        """Ensure data directory exists"""
        data_dir = os.path.dirname(self.db_path)
        if not os.path.exists(data_dir):
            os.makedirs(data_dir)
    
    def _create_tables(self):
        """Create necessary tables if they don't exist"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Create stocks table for universe
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS stocks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT UNIQUE NOT NULL,
                    company_name TEXT NOT NULL,
                    sector TEXT,
                    market_cap REAL,
                    last_price REAL,
                    volume INTEGER,
                    is_nse_top50 BOOLEAN DEFAULT FALSE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create index for faster lookups
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_symbol ON stocks(symbol)
            """)
            
            # Create index for NSE Top 50 filter
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_nse_top50 ON stocks(is_nse_top50)
            """)
            
            conn.commit()
    
    def insert_stock(self, symbol: str, company_name: str, sector: str = None, 
                    market_cap: float = None, last_price: float = None, 
                    volume: int = None, is_nse_top50: bool = False) -> bool:
        """Insert a single stock into the database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT OR REPLACE INTO stocks 
                    (symbol, company_name, sector, market_cap, last_price, volume, is_nse_top50, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (symbol, company_name, sector, market_cap, last_price, volume, is_nse_top50, datetime.now()))
                conn.commit()
                return True
        except Exception as e:
            print(f"Error inserting stock {symbol}: {e}")
            return False
    
    def insert_stocks_bulk(self, stocks_data: List[Dict]) -> int:
        """Insert multiple stocks in bulk"""
        inserted_count = 0
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                for stock in stocks_data:
                    try:
                        cursor.execute("""
                            INSERT OR REPLACE INTO stocks 
                            (symbol, company_name, sector, market_cap, last_price, volume, is_nse_top50, updated_at)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """, (
                            stock.get('symbol'),
                            stock.get('company_name'),
                            stock.get('sector'),
                            stock.get('market_cap'),
                            stock.get('last_price'),
                            stock.get('volume'),
                            stock.get('is_nse_top50', False),
                            datetime.now()
                        ))
                        inserted_count += 1
                    except Exception as e:
                        print(f"Error inserting stock {stock.get('symbol', 'Unknown')}: {e}")
                conn.commit()
        except Exception as e:
            print(f"Error in bulk insert: {e}")
        
        return inserted_count
    
    def get_nse_top50_stocks(self) -> pd.DataFrame:
        """Get all NSE Top 50 stocks from database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                query = """
                    SELECT symbol, company_name, sector, market_cap, last_price, volume, updated_at
                    FROM stocks 
                    WHERE is_nse_top50 = TRUE
                    ORDER BY symbol
                """
                return pd.read_sql_query(query, conn)
        except Exception as e:
            print(f"Error retrieving NSE Top 50 stocks: {e}")
            return pd.DataFrame()
    
    def get_stock_by_symbol(self, symbol: str) -> Optional[Dict]:
        """Get a specific stock by symbol"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT * FROM stocks WHERE symbol = ?
                """, (symbol,))
                result = cursor.fetchone()
                if result:
                    columns = [description[0] for description in cursor.description]
                    return dict(zip(columns, result))
                return None
        except Exception as e:
            print(f"Error retrieving stock {symbol}: {e}")
            return None
    
    def update_stock_price(self, symbol: str, price: float, volume: int = None) -> bool:
        """Update stock price and volume"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                if volume is not None:
                    cursor.execute("""
                        UPDATE stocks 
                        SET last_price = ?, volume = ?, updated_at = ?
                        WHERE symbol = ?
                    """, (price, volume, datetime.now(), symbol))
                else:
                    cursor.execute("""
                        UPDATE stocks 
                        SET last_price = ?, updated_at = ?
                        WHERE symbol = ?
                    """, (price, datetime.now(), symbol))
                conn.commit()
                return cursor.rowcount > 0
        except Exception as e:
            print(f"Error updating stock price for {symbol}: {e}")
            return False
    
    def clear_nse_top50(self) -> bool:
        """Clear NSE Top 50 flag from all stocks"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("UPDATE stocks SET is_nse_top50 = FALSE")
                conn.commit()
                return True
        except Exception as e:
            print(f"Error clearing NSE Top 50 flags: {e}")
            return False
    
    def get_database_stats(self) -> Dict:
        """Get database statistics"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Total stocks
                cursor.execute("SELECT COUNT(*) FROM stocks")
                total_stocks = cursor.fetchone()[0]
                
                # NSE Top 50 count
                cursor.execute("SELECT COUNT(*) FROM stocks WHERE is_nse_top50 = TRUE")
                nse_top50_count = cursor.fetchone()[0]
                
                # Last updated
                cursor.execute("SELECT MAX(updated_at) FROM stocks")
                last_updated = cursor.fetchone()[0]
                
                return {
                    'total_stocks': total_stocks,
                    'nse_top50_count': nse_top50_count,
                    'last_updated': last_updated
                }
        except Exception as e:
            print(f"Error getting database stats: {e}")
            return {}
