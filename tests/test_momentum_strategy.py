"""
Test module for Momentum Strategy
Tests for momentum calculation and strategy filters
"""

import os
import sys
import unittest
import tempfile
import shutil
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(__file__)), 'src'))

from database.db_manager import DatabaseManager
from strategies.momentum_strategy import MomentumStrategy


class TestMomentumStrategy(unittest.TestCase):
    """Test cases for MomentumStrategy"""
    
    def setUp(self):
        """Set up test momentum strategy"""
        self.test_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.test_dir, "test.db")
        self.db_manager = DatabaseManager(self.db_path)
        self.strategy = MomentumStrategy(self.db_manager)
        
        # Create sample price data
        self.sample_price_data = self._create_sample_price_data()
    
    def tearDown(self):
        """Clean up test files"""
        shutil.rmtree(self.test_dir)
    
    def _create_sample_price_data(self) -> pd.DataFrame:
        """Create sample price data for testing"""
        dates = pd.date_range(start='2023-01-01', end='2024-12-31', freq='D')
        dates = dates[dates.weekday < 5]  # Remove weekends
        
        # Create trending price data
        base_price = 100
        prices = []
        volumes = []
        
        for i, date in enumerate(dates):
            # Add trend and some noise
            trend = i * 0.1
            noise = np.random.normal(0, 2)
            price = max(base_price + trend + noise, 1)
            prices.append(price)
            
            # Random volume
            volume = np.random.randint(10000, 100000)
            volumes.append(volume)
        
        data = pd.DataFrame({
            'Open': prices,
            'High': [p * 1.02 for p in prices],
            'Low': [p * 0.98 for p in prices],
            'Close': prices,
            'Volume': volumes
        }, index=dates)
        
        return data
    
    def test_strategy_table_creation(self):
        """Test that strategy tables are created"""
        import sqlite3
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Check if tables exist
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [row[0] for row in cursor.fetchall()]
            
            self.assertIn('momentum_strategy_results', tables)
            self.assertIn('momentum_filter_tracking', tables)
            self.assertIn('stock_price_history', tables)
    
    def test_momentum_calculation(self):
        """Test momentum calculation with different periods"""
        # Test 3-month momentum
        momentum_3m = self.strategy.calculate_momentum(self.sample_price_data, 3)
        self.assertIsInstance(momentum_3m, float)
        
        # Test 6-month momentum  
        momentum_6m = self.strategy.calculate_momentum(self.sample_price_data, 6)
        self.assertIsInstance(momentum_6m, float)
        
        # Test 12-month momentum excluding latest month
        momentum_12m = self.strategy.calculate_momentum(
            self.sample_price_data, 12, exclude_latest_month=True
        )
        self.assertIsInstance(momentum_12m, float)
        
        # With trending data, longer periods should have higher momentum
        self.assertGreater(momentum_6m, momentum_3m * 0.5)  # Allow some variance
    
    def test_volume_surge_calculation(self):
        """Test volume surge calculation"""
        volume_surge = self.strategy.calculate_volume_surge(self.sample_price_data)
        self.assertIsInstance(volume_surge, float)
        self.assertGreater(volume_surge, 0)
    
    def test_max_drawdown_calculation(self):
        """Test maximum drawdown calculation"""
        max_drawdown = self.strategy.calculate_max_drawdown(self.sample_price_data, 3)
        self.assertIsInstance(max_drawdown, float)
        self.assertGreaterEqual(max_drawdown, 0)  # Drawdown should be non-negative
        self.assertLessEqual(max_drawdown, 1)     # Drawdown should be <= 100%
    
    def test_volatility_calculation(self):
        """Test volatility calculation"""
        volatility = self.strategy.calculate_volatility(self.sample_price_data, 3)
        self.assertIsInstance(volatility, float)
        self.assertGreater(volatility, 0)
    
    def test_eps_growth_mock(self):
        """Test mock EPS growth function"""
        eps_quarters = self.strategy.get_eps_growth_mock("TEST")
        self.assertIsInstance(eps_quarters, int)
        self.assertGreaterEqual(eps_quarters, 0)
        self.assertLessEqual(eps_quarters, 4)
        
        # Should be consistent for same symbol
        eps_quarters_2 = self.strategy.get_eps_growth_mock("TEST")
        self.assertEqual(eps_quarters, eps_quarters_2)
    
    def test_price_data_storage(self):
        """Test storing price data in database"""
        import sqlite3
        symbol = "TEST"
        self.strategy._store_price_data(symbol, self.sample_price_data.head(10))
        
        # Check if data was stored
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM stock_price_history WHERE symbol = ?", (symbol,))
            count = cursor.fetchone()[0]
            self.assertEqual(count, 10)
    
    def test_filter_result_logging(self):
        """Test filter result logging"""
        import sqlite3
        run_date = "2024-01-01"
        self.strategy._log_filter_result(
            run_date, 1, "Test Filter", 50, 30, "Test criteria",
            ["STOCK1", "STOCK2"], ["STOCK3", "STOCK4"]
        )
        
        # Check if logged in database
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM momentum_filter_tracking WHERE run_date = ?", (run_date,))
            count = cursor.fetchone()[0]
            self.assertEqual(count, 1)
    
    def test_percentile_calculation(self):
        """Test percentile calculation helper"""
        values = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
        
        # Test 50th percentile (median)
        percentile_50 = self.strategy._calculate_percentile(5, values)
        self.assertAlmostEqual(percentile_50, 40.0, delta=10.0)  # Should be around 40-50%
        
        # Test 0th percentile (minimum)
        percentile_0 = self.strategy._calculate_percentile(1, values)
        self.assertEqual(percentile_0, 0.0)
        
        # Test with empty list
        percentile_empty = self.strategy._calculate_percentile(5, [])
        self.assertEqual(percentile_empty, 0.0)
    
    def test_strategy_results_storage(self):
        """Test storing strategy results"""
        run_date = "2024-01-01"
        test_results = [
            {
                'rank': 1,
                'symbol': 'TEST1',
                'company_name': 'Test Company 1',
                'sector': 'Technology',
                'momentum_12m': 0.15,
                'momentum_6m': 0.08,
                'momentum_3m': 0.05,
                'volume_surge': 1.8,
                'max_drawdown': 0.12,
                'volatility_percentile': 65.0,
                'eps_quarters': 4
            }
        ]
        
        self.strategy._store_strategy_results(run_date, test_results)
        
        # Check if stored correctly
        results_df = self.strategy.get_latest_strategy_results()
        self.assertFalse(results_df.empty)
        self.assertEqual(len(results_df), 1)
        self.assertEqual(results_df.iloc[0]['symbol'], 'TEST1')


class TestMomentumStrategyEdgeCases(unittest.TestCase):
    """Test edge cases for momentum strategy"""
    
    def setUp(self):
        """Set up test environment"""
        self.test_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.test_dir, "test.db")
        self.db_manager = DatabaseManager(self.db_path)
        self.strategy = MomentumStrategy(self.db_manager)
    
    def tearDown(self):
        """Clean up test files"""
        shutil.rmtree(self.test_dir)
    
    def test_empty_price_data(self):
        """Test calculations with empty price data"""
        empty_data = pd.DataFrame()
        
        momentum = self.strategy.calculate_momentum(empty_data, 3)
        self.assertEqual(momentum, 0.0)
        
        volume_surge = self.strategy.calculate_volume_surge(empty_data)
        self.assertEqual(volume_surge, 0.0)
        
        max_drawdown = self.strategy.calculate_max_drawdown(empty_data)
        self.assertEqual(max_drawdown, 0.0)
        
        volatility = self.strategy.calculate_volatility(empty_data)
        self.assertEqual(volatility, 0.0)
    
    def test_insufficient_data(self):
        """Test calculations with insufficient data"""
        # Create very small dataset
        small_data = pd.DataFrame({
            'Open': [100],
            'High': [102],
            'Low': [98],
            'Close': [101],
            'Volume': [10000]
        }, index=[datetime.now()])
        
        momentum = self.strategy.calculate_momentum(small_data, 12)
        self.assertEqual(momentum, 0.0)
        
        volume_surge = self.strategy.calculate_volume_surge(small_data)
        self.assertEqual(volume_surge, 0.0)
    
    def test_zero_prices(self):
        """Test calculations with zero prices"""
        dates = pd.date_range(start='2024-01-01', periods=100, freq='D')
        zero_data = pd.DataFrame({
            'Open': [0] * 100,
            'High': [0] * 100,
            'Low': [0] * 100,
            'Close': [0] * 100,
            'Volume': [10000] * 100
        }, index=dates)
        
        momentum = self.strategy.calculate_momentum(zero_data, 3)
        self.assertEqual(momentum, 0.0)


if __name__ == '__main__':
    # Create a test suite
    test_suite = unittest.TestSuite()
    
    # Add test cases
    test_suite.addTest(unittest.makeSuite(TestMomentumStrategy))
    test_suite.addTest(unittest.makeSuite(TestMomentumStrategyEdgeCases))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)
    
    # Exit with appropriate code
    sys.exit(0 if result.wasSuccessful() else 1)
