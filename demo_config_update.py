#!/usr/bin/env python3
"""
Demo: External Configuration Management for NSE Paper Trading App
This demonstrates how to modify strategy parameters without rebuilding code.
"""

from src.config_manager import ConfigManager
from src.strategies.momentum_strategy import MomentumStrategy

def demo_config_modification():
    """Demonstrate external configuration modification"""
    
    print("🚀 NSE Paper Trading App - Configuration Demo")
    print("=" * 50)
    
    # 1. Load current configuration
    print("\n📋 Step 1: Current Configuration")
    config_manager = ConfigManager()
    
    print("Current strategy parameters:")
    summary = config_manager.get_momentum_strategy_summary()
    for key, value in summary.items():
        print(f"   {key}: {value}")
    
    # 2. Create strategy with current config
    print("\n📊 Step 2: Strategy with Current Config")
    strategy = MomentumStrategy()
    print(f"Strategy initialized with Volume Surge: {strategy.VOLUME_SURGE_THRESHOLD*100:.0f}%")
    
    # 3. Modify configuration
    print("\n🔧 Step 3: Modifying Configuration")
    print("Changing Volume Surge from 120% to 110%...")
    
    # Update the configuration
    success = config_manager.update_momentum_strategy_config(
        volume_surge_threshold=1.1,  # 110%
        max_drawdown_threshold=0.15  # 15%
    )
    
    if success:
        print("✅ Configuration updated successfully")
    else:
        print("❌ Failed to update configuration")
    
    # 4. Create new strategy instance with updated config
    print("\n📈 Step 4: Strategy with Updated Config")
    new_strategy = MomentumStrategy()
    print(f"New strategy initialized with Volume Surge: {new_strategy.VOLUME_SURGE_THRESHOLD*100:.0f}%")
    print(f"New strategy initialized with Max Drawdown: {new_strategy.MAX_DRAWDOWN_THRESHOLD*100:.0f}%")
    
    # 5. Show updated configuration summary
    print("\n📝 Step 5: Updated Configuration Summary")
    new_summary = config_manager.get_momentum_strategy_summary()
    for key, value in new_summary.items():
        print(f"   {key}: {value}")
    
    print("\n✅ Demo completed! Configuration can be modified without code changes.")
    print("💡 Tip: You can also edit config/strategy_config.ini file directly")

if __name__ == "__main__":
    demo_config_modification()
