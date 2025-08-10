"""
Test module for NSE Paper Trading App
Basic tests for database and NSE database functionality
"""

import os
import sys
import unittest
import tempfile
import shutil

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(__file__)), 'src'))

from database.db_manager import DatabaseManager
from nse_database.nse_database import NSEDatabaseSelector


class TestDatabaseManager(unittest.TestCase):
    """Test cases for DatabaseManager"""
    
    def setUp(self):
        """Set up test database"""
        self.test_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.test_dir, "test.db")
        self.db_manager = DatabaseManager(self.db_path)
    
    def tearDown(self):
        """Clean up test database"""
        shutil.rmtree(self.test_dir)
    
    def test_database_creation(self):
        """Test database and tables are created"""
        self.assertTrue(os.path.exists(self.db_path))
        
        # Test that we can get stats (tables exist)
        stats = self.db_manager.get_database_stats()
        self.assertIsInstance(stats, dict)
        self.assertEqual(stats.get('total_stocks', 0), 0)
    
    def test_insert_stock(self):
        """Test inserting a single stock"""
        success = self.db_manager.insert_stock(
            symbol="TEST",
            company_name="Test Company",
            sector="Technology",
            is_nse_top50=True
        )
        self.assertTrue(success)
        
        # Verify stock was inserted
        stock = self.db_manager.get_stock_by_symbol("TEST")
        self.assertIsNotNone(stock)
        self.assertEqual(stock['symbol'], "TEST")
        self.assertEqual(stock['company_name'], "Test Company")
    
    def test_bulk_insert(self):
        """Test bulk insertion of stocks"""
        test_stocks = [
            {
                'symbol': 'STOCK1',
                'company_name': 'Company 1',
                'sector': 'Tech',
                'is_nse_top50': True
            },
            {
                'symbol': 'STOCK2',
                'company_name': 'Company 2',
                'sector': 'Finance',
                'is_nse_top50': True
            }
        ]
        
        inserted_count = self.db_manager.insert_stocks_bulk(test_stocks)
        self.assertEqual(inserted_count, 2)
        
        # Verify both stocks were inserted
        stock1 = self.db_manager.get_stock_by_symbol("STOCK1")
        stock2 = self.db_manager.get_stock_by_symbol("STOCK2")
        self.assertIsNotNone(stock1)
        self.assertIsNotNone(stock2)


class TestNSEDatabaseSelector(unittest.TestCase):
    """Test cases for NSEDatabaseSelector"""
    
    def setUp(self):
        """Set up test NSE database selector"""
        self.test_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.test_dir, "test.db")
        self.db_manager = DatabaseManager(self.db_path)
        self.nse_database_selector = NSEDatabaseSelector(self.db_manager)
    
    def tearDown(self):
        """Clean up test files"""
        shutil.rmtree(self.test_dir)
    
    def test_nse_top50_symbols_list(self):
        """Test that NSE Top 50 symbols list is not empty"""
        symbols = self.nse_database_selector.NSE_TOP_50_SYMBOLS
        self.assertGreater(len(symbols), 0)
        self.assertIn("RELIANCE", symbols)
        self.assertIn("TCS", symbols)
    
    def test_static_data_generation(self):
        """Test static NSE Top 50 data generation"""
        static_data = self.nse_database_selector.get_static_nse_top50_data()
        self.assertGreater(len(static_data), 0)
        
        # Check structure of first item
        first_stock = static_data[0]
        required_keys = ['symbol', 'company_name', 'sector', 'is_nse_top50']
        for key in required_keys:
            self.assertIn(key, first_stock)
        
        # All should be marked as NSE Top 50
        for stock in static_data:
            self.assertTrue(stock['is_nse_top50'])
    
    def test_nse_database_summary(self):
        """Test NSE database summary generation"""
        summary = self.nse_database_selector.get_universe_summary()
        self.assertIsInstance(summary, dict)
        self.assertIn('total_stocks_in_db', summary)
        self.assertIn('nse_top50_count', summary)


if __name__ == '__main__':
    # Create a test suite
    test_suite = unittest.TestSuite()
    
    # Add test cases
    test_suite.addTest(unittest.makeSuite(TestDatabaseManager))
    test_suite.addTest(unittest.makeSuite(TestNSEDatabaseSelector))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)
    
    # Exit with appropriate code
    sys.exit(0 if result.wasSuccessful() else 1)
