#!/usr/bin/env python3
"""
Simple integration test for external configuration
"""

import sys
import os

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.config_manager import ConfigManager


def test_config_loading():
    """Test that configuration loads correctly"""
    print("🧪 Testing configuration loading...")
    
    try:
        config_manager = ConfigManager()
        
        # Test basic properties
        assert hasattr(config_manager, 'momentum_strategy')
        assert hasattr(config_manager.momentum_strategy, 'volume_surge_threshold')
        assert hasattr(config_manager.momentum_strategy, 'max_drawdown_threshold')
        
        print("✅ Configuration structure test passed")
        
        # Test configuration update
        original_threshold = config_manager.momentum_strategy.volume_surge_threshold
        success = config_manager.update_momentum_strategy_config(volume_surge_threshold=1.25)
        assert success
        assert config_manager.momentum_strategy.volume_surge_threshold == 1.25
        
        print("✅ Configuration update test passed")
        
        # Test configuration summary
        summary = config_manager.get_momentum_strategy_summary()
        assert isinstance(summary, dict)
        assert 'Volume Surge Threshold' in summary
        
        print("✅ Configuration summary test passed")
        
        # Restore original value
        config_manager.update_momentum_strategy_config(volume_surge_threshold=original_threshold)
        
        print("✅ All configuration tests passed!")
        return True
        
    except Exception as e:
        print(f"❌ Configuration test failed: {e}")
        return False


def test_strategy_config_integration():
    """Test that strategy can load with external configuration"""
    print("\n🧪 Testing strategy configuration integration...")
    
    try:
        from src.strategies.momentum_strategy import MomentumStrategy
        
        # Create strategy with external config
        strategy = MomentumStrategy()
        
        # Test that config values are loaded
        assert hasattr(strategy, 'VOLUME_SURGE_THRESHOLD')
        assert hasattr(strategy, 'MAX_DRAWDOWN_THRESHOLD')
        assert hasattr(strategy, 'config_manager')
        
        print("✅ Strategy configuration integration test passed")
        
        # Test that strategy uses external config values
        config_vol_threshold = strategy.config_manager.momentum_strategy.volume_surge_threshold
        assert strategy.VOLUME_SURGE_THRESHOLD == config_vol_threshold
        
        print("✅ Strategy uses external configuration values")
        
        print("✅ All strategy integration tests passed!")
        return True
        
    except Exception as e:
        print(f"❌ Strategy integration test failed: {e}")
        return False


if __name__ == "__main__":
    print("🚀 NSE Paper Trading App - Configuration Integration Tests")
    print("=" * 60)
    
    config_test_passed = test_config_loading()
    strategy_test_passed = test_strategy_config_integration()
    
    print("\n" + "=" * 60)
    if config_test_passed and strategy_test_passed:
        print("🎉 All tests passed! External configuration is working correctly.")
        sys.exit(0)
    else:
        print("❌ Some tests failed!")
        sys.exit(1)
