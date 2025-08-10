"""
NSE Database Module for NSE Paper Trading App
Fetches and manages NSE Top 50 stocks data
"""

import requests
import pandas as pd
from typing import List, Dict, Optional
import json
import time
from datetime import datetime
import os
import sys

# Add parent directory to path to import database manager
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database.db_manager import DatabaseManager


class NSEDatabaseSelector:
    """Handles NSE Top 50 stocks selection and data management"""
    
    # NSE Top 50 stocks (Nifty 50 constituents as of 2024)
    NSE_TOP_50_SYMBOLS = [
        "RELIANCE", "TCS", "HDFCBANK", "ICICIBANK", "HINDUNILVR", "INFY", "ITC",
        "SBIN", "BHARTIARTL", "KOTAKBANK", "LT", "HCLTECH", "ASIANPAINT",
        "AXISBANK", "MARUTI", "SUNPHARMA", "TITAN", "ULTRACEMCO", "NESTLEIND",
        "BAJFINANCE", "WIPRO", "ONGC", "NTPC", "POWERGRID", "TECHM", "M&M",
        "TATAMOTORS", "COALINDIA", "BAJAJFINSV", "HDFCLIFE", "SBILIFE",
        "BRITANNIA", "EICHERMOT", "ADANIENT", "APOLLOHOSP", "CIPLA", "DRREDDY",
        "BPCL", "GRASIM", "HINDALCO", "HEROMOTOCO", "JSWSTEEL", "DIVISLAB",
        "INDUSINDBK", "TATASTEEL", "TATACONSUM", "UPL", "BAJAJ-AUTO",
        "LTIM", "ADANIPORTS"
    ]
    
    def __init__(self, db_manager: DatabaseManager = None):
        """Initialize universe selector with database manager"""
        self.db_manager = db_manager or DatabaseManager()
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
    
    def get_static_nse_top50_data(self) -> List[Dict]:
        """Get static NSE Top 50 data with company information"""
        # Static data for NSE Top 50 companies
        static_data = [
            {"symbol": "RELIANCE", "company_name": "Reliance Industries Ltd", "sector": "Oil & Gas"},
            {"symbol": "TCS", "company_name": "Tata Consultancy Services Ltd", "sector": "IT Services"},
            {"symbol": "HDFCBANK", "company_name": "HDFC Bank Ltd", "sector": "Banking"},
            {"symbol": "ICICIBANK", "company_name": "ICICI Bank Ltd", "sector": "Banking"},
            {"symbol": "HINDUNILVR", "company_name": "Hindustan Unilever Ltd", "sector": "FMCG"},
            {"symbol": "INFY", "company_name": "Infosys Ltd", "sector": "IT Services"},
            {"symbol": "ITC", "company_name": "ITC Ltd", "sector": "FMCG"},
            {"symbol": "SBIN", "company_name": "State Bank of India", "sector": "Banking"},
            {"symbol": "BHARTIARTL", "company_name": "Bharti Airtel Ltd", "sector": "Telecom"},
            {"symbol": "KOTAKBANK", "company_name": "Kotak Mahindra Bank Ltd", "sector": "Banking"},
            {"symbol": "LT", "company_name": "Larsen & Toubro Ltd", "sector": "Engineering"},
            {"symbol": "HCLTECH", "company_name": "HCL Technologies Ltd", "sector": "IT Services"},
            {"symbol": "ASIANPAINT", "company_name": "Asian Paints Ltd", "sector": "Paints"},
            {"symbol": "AXISBANK", "company_name": "Axis Bank Ltd", "sector": "Banking"},
            {"symbol": "MARUTI", "company_name": "Maruti Suzuki India Ltd", "sector": "Automobile"},
            {"symbol": "SUNPHARMA", "company_name": "Sun Pharmaceutical Industries Ltd", "sector": "Pharma"},
            {"symbol": "TITAN", "company_name": "Titan Company Ltd", "sector": "Jewellery"},
            {"symbol": "ULTRACEMCO", "company_name": "UltraTech Cement Ltd", "sector": "Cement"},
            {"symbol": "NESTLEIND", "company_name": "Nestle India Ltd", "sector": "FMCG"},
            {"symbol": "BAJFINANCE", "company_name": "Bajaj Finance Ltd", "sector": "NBFC"},
            {"symbol": "WIPRO", "company_name": "Wipro Ltd", "sector": "IT Services"},
            {"symbol": "ONGC", "company_name": "Oil & Natural Gas Corporation Ltd", "sector": "Oil & Gas"},
            {"symbol": "NTPC", "company_name": "NTPC Ltd", "sector": "Power"},
            {"symbol": "POWERGRID", "company_name": "Power Grid Corporation of India Ltd", "sector": "Power"},
            {"symbol": "TECHM", "company_name": "Tech Mahindra Ltd", "sector": "IT Services"},
            {"symbol": "M&M", "company_name": "Mahindra & Mahindra Ltd", "sector": "Automobile"},
            {"symbol": "TATAMOTORS", "company_name": "Tata Motors Ltd", "sector": "Automobile"},
            {"symbol": "COALINDIA", "company_name": "Coal India Ltd", "sector": "Mining"},
            {"symbol": "BAJAJFINSV", "company_name": "Bajaj Finserv Ltd", "sector": "Financial Services"},
            {"symbol": "HDFCLIFE", "company_name": "HDFC Life Insurance Company Ltd", "sector": "Insurance"},
            {"symbol": "SBILIFE", "company_name": "SBI Life Insurance Company Ltd", "sector": "Insurance"},
            {"symbol": "BRITANNIA", "company_name": "Britannia Industries Ltd", "sector": "FMCG"},
            {"symbol": "EICHERMOT", "company_name": "Eicher Motors Ltd", "sector": "Automobile"},
            {"symbol": "ADANIENT", "company_name": "Adani Enterprises Ltd", "sector": "Trading"},
            {"symbol": "APOLLOHOSP", "company_name": "Apollo Hospitals Enterprise Ltd", "sector": "Healthcare"},
            {"symbol": "CIPLA", "company_name": "Cipla Ltd", "sector": "Pharma"},
            {"symbol": "DRREDDY", "company_name": "Dr Reddy's Laboratories Ltd", "sector": "Pharma"},
            {"symbol": "BPCL", "company_name": "Bharat Petroleum Corporation Ltd", "sector": "Oil & Gas"},
            {"symbol": "GRASIM", "company_name": "Grasim Industries Ltd", "sector": "Cement"},
            {"symbol": "HINDALCO", "company_name": "Hindalco Industries Ltd", "sector": "Metals"},
            {"symbol": "HEROMOTOCO", "company_name": "Hero MotoCorp Ltd", "sector": "Automobile"},
            {"symbol": "JSWSTEEL", "company_name": "JSW Steel Ltd", "sector": "Steel"},
            {"symbol": "DIVISLAB", "company_name": "Divi's Laboratories Ltd", "sector": "Pharma"},
            {"symbol": "INDUSINDBK", "company_name": "IndusInd Bank Ltd", "sector": "Banking"},
            {"symbol": "TATASTEEL", "company_name": "Tata Steel Ltd", "sector": "Steel"},
            {"symbol": "TATACONSUM", "company_name": "Tata Consumer Products Ltd", "sector": "FMCG"},
            {"symbol": "UPL", "company_name": "UPL Ltd", "sector": "Chemicals"},
            {"symbol": "BAJAJ-AUTO", "company_name": "Bajaj Auto Ltd", "sector": "Automobile"},
            {"symbol": "LTIM", "company_name": "LTI Mindtree Ltd", "sector": "IT Services"},
            {"symbol": "ADANIPORTS", "company_name": "Adani Ports and Special Economic Zone Ltd", "sector": "Infrastructure"}
        ]
        
        # Mark all as NSE Top 50
        for stock in static_data:
            stock["is_nse_top50"] = True
            
        return static_data
    
    def fetch_stock_price_from_yahoo(self, symbol: str) -> Optional[Dict]:
        """Fetch stock price from Yahoo Finance (basic implementation)"""
        try:
            # Yahoo Finance uses .NS suffix for NSE stocks
            yahoo_symbol = f"{symbol}.NS"
            url = f"https://query1.finance.yahoo.com/v8/finance/chart/{yahoo_symbol}"
            
            response = self.session.get(url, timeout=10)
            if response.status_code == 200:
                data = response.json()
                if data.get('chart') and data['chart'].get('result'):
                    result = data['chart']['result'][0]
                    meta = result.get('meta', {})
                    
                    return {
                        'symbol': symbol,
                        'price': meta.get('regularMarketPrice'),
                        'volume': meta.get('regularMarketVolume'),
                        'market_cap': None  # Not available in this API
                    }
            return None
        except Exception as e:
            print(f"Error fetching price for {symbol}: {e}")
            return None
    
    def update_stock_prices(self, symbols: List[str] = None) -> int:
        """Update stock prices for given symbols or all NSE Top 50"""
        if symbols is None:
            symbols = self.NSE_TOP_50_SYMBOLS
        
        updated_count = 0
        for symbol in symbols:
            try:
                price_data = self.fetch_stock_price_from_yahoo(symbol)
                if price_data and price_data.get('price'):
                    success = self.db_manager.update_stock_price(
                        symbol, 
                        price_data['price'], 
                        price_data.get('volume')
                    )
                    if success:
                        updated_count += 1
                        print(f"Updated {symbol}: ₹{price_data['price']}")
                    
                # Add delay to avoid rate limiting
                time.sleep(0.5)
                
            except Exception as e:
                print(f"Error updating price for {symbol}: {e}")
        
        return updated_count
    
    def setup_nse_top50_universe(self) -> bool:
        """Set up NSE Top 50 database"""
        try:
            print("Setting up NSE Top 50 database...")
            
            # Clear existing NSE Top 50 flags
            self.db_manager.clear_nse_top50()
            
            # Get static data
            static_data = self.get_static_nse_top50_data()
            
            # Insert/update stocks in database
            inserted_count = self.db_manager.insert_stocks_bulk(static_data)
            
            print(f"Successfully set up {inserted_count} NSE Top 50 stocks in database")
            
            # Optionally update prices (can be slow, so make it optional)
            update_prices = input("Do you want to update current prices? (y/N): ").lower().strip()
            if update_prices == 'y':
                print("Updating stock prices... This may take a while.")
                updated_prices = self.update_stock_prices()
                print(f"Updated prices for {updated_prices} stocks")
            
            return True
            
        except Exception as e:
            print(f"Error setting up NSE Top 50 database: {e}")
            return False
    
    def get_universe_summary(self) -> Dict:
        """Get summary of current NSE database"""
        try:
            stats = self.db_manager.get_database_stats()
            nse_stocks = self.db_manager.get_nse_top50_stocks()
            
            return {
                'total_stocks_in_db': stats.get('total_stocks', 0),
                'nse_top50_count': stats.get('nse_top50_count', 0),
                'last_updated': stats.get('last_updated'),
                'nse_top50_symbols': nse_stocks['symbol'].tolist() if not nse_stocks.empty else []
            }
        except Exception as e:
            print(f"Error getting NSE database summary: {e}")
            return {}
    
    def display_universe(self):
        """Display current NSE Top 50 database"""
        try:
            stocks_df = self.db_manager.get_nse_top50_stocks()
            if not stocks_df.empty:
                print("\n=== NSE Top 50 Database ===")
                print(f"Total stocks: {len(stocks_df)}")
                print("\nStocks in database:")
                for _, stock in stocks_df.iterrows():
                    price_str = f"₹{stock['last_price']:.2f}" if stock['last_price'] else "N/A"
                    print(f"{stock['symbol']:12} | {stock['company_name']:40} | {stock['sector']:15} | {price_str}")
                print("=" * 80)
            else:
                print("No NSE Top 50 stocks found in database. Run setup first.")
        except Exception as e:
            print(f"Error displaying NSE database: {e}")


def main():
    """Main function to demonstrate NSE database functionality"""
    print("NSE Paper Trading App - NSE Database Module")
    print("=" * 50)
    
    # Initialize NSE database selector
    nse_database_selector = NSEDatabaseSelector()
    
    while True:
        print("\nOptions:")
        print("1. Setup NSE Top 50 Database")
        print("2. Display Current NSE Database")
        print("3. Update Stock Prices")
        print("4. Show NSE Database Summary")
        print("5. Exit")
        
        choice = input("\nEnter your choice (1-5): ").strip()
        
        if choice == '1':
            nse_database_selector.setup_nse_top50_universe()
        elif choice == '2':
            nse_database_selector.display_universe()
        elif choice == '3':
            print("Updating stock prices...")
            updated = nse_database_selector.update_stock_prices()
            print(f"Updated {updated} stock prices")
        elif choice == '4':
            summary = nse_database_selector.get_universe_summary()
            print("\n=== NSE Database Summary ===")
            for key, value in summary.items():
                print(f"{key}: {value}")
        elif choice == '5':
            print("Goodbye!")
            break
        else:
            print("Invalid choice. Please try again.")


if __name__ == "__main__":
    main()
