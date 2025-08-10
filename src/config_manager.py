"""
Configuration Manager for NSE Paper Trading App
Handles loading and managing external configuration files
"""

import configparser
import os
from typing import Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class MomentumStrategyConfig:
    """Configuration class for momentum strategy parameters"""
    
    # Lookback periods
    lookback_months_12: int = 12
    lookback_months_6: int = 6
    lookback_months_3: int = 3
    
    # Filter thresholds
    volume_surge_threshold: float = 1.2
    max_drawdown_threshold: float = 0.20
    momentum_12m_percentile: float = 0.60
    volatility_low_percentile: int = 30
    volatility_high_percentile: int = 90
    event_volatility_multiplier: float = 2.5
    
    # Fundamental requirements
    required_eps_quarters: int = 3
    
    # Data requirements
    min_trading_days_required: int = 180
    
    # Output limits
    max_stocks_output: int = 20
    min_stocks_output: int = 3


@dataclass
class DatabaseConfig:
    """Configuration class for database settings"""
    
    default_db_path: str = "data/nse_trading.db"
    backup_enabled: bool = True
    backup_frequency_days: int = 7


@dataclass
class DataSourceConfig:
    """Configuration class for data source settings"""
    
    yahoo_finance_enabled: bool = True
    yahoo_finance_timeout: int = 30
    rate_limit_delay: float = 0.3
    use_current_week_freshness: bool = True


@dataclass
class LoggingConfig:
    """Configuration class for logging settings"""
    
    log_level: str = "INFO"
    log_file: str = "logs/strategy.log"
    console_output: bool = True


class ConfigManager:
    """Manages configuration loading and updates for the trading app"""
    
    def __init__(self, config_file: str = "config/strategy_config.ini"):
        """Initialize configuration manager"""
        self.config_file = config_file
        self.config = configparser.ConfigParser()
        
        # Create config directory if it doesn't exist
        config_dir = os.path.dirname(config_file)
        if config_dir and not os.path.exists(config_dir):
            os.makedirs(config_dir)
        
        # Load configuration
        self.load_config()
        
        # Configuration objects
        self.momentum_strategy = self._load_momentum_strategy_config()
        self.database = self._load_database_config()
        self.data_sources = self._load_data_source_config()
        self.logging = self._load_logging_config()
    
    def load_config(self) -> bool:
        """Load configuration from file"""
        try:
            if os.path.exists(self.config_file):
                self.config.read(self.config_file)
                print(f"✅ Configuration loaded from {self.config_file}")
                return True
            else:
                print(f"⚠️  Configuration file not found: {self.config_file}")
                print("📝 Creating default configuration...")
                self._create_default_config()
                return True
        except Exception as e:
            print(f"❌ Error loading configuration: {e}")
            print("📝 Using default configuration...")
            self._create_default_config()
            return False
    
    def _create_default_config(self):
        """Create default configuration"""
        self.config.clear()
        
        # Momentum strategy defaults
        self.config['momentum_strategy'] = {
            'lookback_months_12': '12',
            'lookback_months_6': '6', 
            'lookback_months_3': '3',
            'volume_surge_threshold': '1.2',
            'max_drawdown_threshold': '0.20',
            'momentum_12m_percentile': '0.60',
            'volatility_low_percentile': '30',
            'volatility_high_percentile': '90',
            'event_volatility_multiplier': '2.5',
            'required_eps_quarters': '3',
            'min_trading_days_required': '180',
            'max_stocks_output': '20',
            'min_stocks_output': '3'
        }
        
        # Database defaults
        self.config['database'] = {
            'default_db_path': 'data/nse_trading.db',
            'backup_enabled': 'true',
            'backup_frequency_days': '7'
        }
        
        # Data source defaults
        self.config['data_sources'] = {
            'yahoo_finance_enabled': 'true',
            'yahoo_finance_timeout': '30',
            'rate_limit_delay': '0.3',
            'use_current_week_freshness': 'true'
        }
        
        # Logging defaults
        self.config['logging'] = {
            'log_level': 'INFO',
            'log_file': 'logs/strategy.log',
            'console_output': 'true'
        }
        
        # Save default configuration
        self.save_config()
    
    def _load_momentum_strategy_config(self) -> MomentumStrategyConfig:
        """Load momentum strategy configuration"""
        section = 'momentum_strategy'
        if section not in self.config:
            return MomentumStrategyConfig()
        
        return MomentumStrategyConfig(
            lookback_months_12=self.config.getint(section, 'lookback_months_12', fallback=12),
            lookback_months_6=self.config.getint(section, 'lookback_months_6', fallback=6),
            lookback_months_3=self.config.getint(section, 'lookback_months_3', fallback=3),
            volume_surge_threshold=self.config.getfloat(section, 'volume_surge_threshold', fallback=1.2),
            max_drawdown_threshold=self.config.getfloat(section, 'max_drawdown_threshold', fallback=0.20),
            momentum_12m_percentile=self.config.getfloat(section, 'momentum_12m_percentile', fallback=0.60),
            volatility_low_percentile=self.config.getint(section, 'volatility_low_percentile', fallback=30),
            volatility_high_percentile=self.config.getint(section, 'volatility_high_percentile', fallback=90),
            event_volatility_multiplier=self.config.getfloat(section, 'event_volatility_multiplier', fallback=2.5),
            required_eps_quarters=self.config.getint(section, 'required_eps_quarters', fallback=3),
            min_trading_days_required=self.config.getint(section, 'min_trading_days_required', fallback=180),
            max_stocks_output=self.config.getint(section, 'max_stocks_output', fallback=20),
            min_stocks_output=self.config.getint(section, 'min_stocks_output', fallback=3)
        )
    
    def _load_database_config(self) -> DatabaseConfig:
        """Load database configuration"""
        section = 'database'
        if section not in self.config:
            return DatabaseConfig()
        
        return DatabaseConfig(
            default_db_path=self.config.get(section, 'default_db_path', fallback="data/nse_trading.db"),
            backup_enabled=self.config.getboolean(section, 'backup_enabled', fallback=True),
            backup_frequency_days=self.config.getint(section, 'backup_frequency_days', fallback=7)
        )
    
    def _load_data_source_config(self) -> DataSourceConfig:
        """Load data source configuration"""
        section = 'data_sources'
        if section not in self.config:
            return DataSourceConfig()
        
        return DataSourceConfig(
            yahoo_finance_enabled=self.config.getboolean(section, 'yahoo_finance_enabled', fallback=True),
            yahoo_finance_timeout=self.config.getint(section, 'yahoo_finance_timeout', fallback=30),
            rate_limit_delay=self.config.getfloat(section, 'rate_limit_delay', fallback=0.3),
            use_current_week_freshness=self.config.getboolean(section, 'use_current_week_freshness', fallback=True)
        )
    
    def _load_logging_config(self) -> LoggingConfig:
        """Load logging configuration"""
        section = 'logging'
        if section not in self.config:
            return LoggingConfig()
        
        return LoggingConfig(
            log_level=self.config.get(section, 'log_level', fallback="INFO"),
            log_file=self.config.get(section, 'log_file', fallback="logs/strategy.log"),
            console_output=self.config.getboolean(section, 'console_output', fallback=True)
        )
    
    def save_config(self) -> bool:
        """Save current configuration to file"""
        try:
            # Ensure directory exists
            config_dir = os.path.dirname(self.config_file)
            if config_dir and not os.path.exists(config_dir):
                os.makedirs(config_dir)
            
            with open(self.config_file, 'w') as f:
                self.config.write(f)
            print(f"✅ Configuration saved to {self.config_file}")
            return True
        except Exception as e:
            print(f"❌ Error saving configuration: {e}")
            return False
    
    def update_momentum_strategy_config(self, **kwargs) -> bool:
        """Update momentum strategy configuration parameters"""
        try:
            if 'momentum_strategy' not in self.config:
                self.config.add_section('momentum_strategy')
            
            for key, value in kwargs.items():
                if hasattr(self.momentum_strategy, key):
                    self.config.set('momentum_strategy', key, str(value))
                    setattr(self.momentum_strategy, key, value)
            
            return self.save_config()
        except Exception as e:
            print(f"❌ Error updating momentum strategy config: {e}")
            return False
    
    def get_momentum_strategy_summary(self) -> Dict[str, Any]:
        """Get summary of momentum strategy configuration"""
        return {
            'Volume Surge Threshold': f"{self.momentum_strategy.volume_surge_threshold * 100:.0f}%",
            'Max Drawdown Threshold': f"{self.momentum_strategy.max_drawdown_threshold * 100:.0f}%",
            'Momentum 12M Percentile': f"{self.momentum_strategy.momentum_12m_percentile * 100:.0f}%",
            'Volatility Range': f"{self.momentum_strategy.volatility_low_percentile}-{self.momentum_strategy.volatility_high_percentile}%",
            'Required EPS Quarters': f"{self.momentum_strategy.required_eps_quarters}/4",
            'Min Trading Days': f"{self.momentum_strategy.min_trading_days_required} days",
            'Output Range': f"{self.momentum_strategy.min_stocks_output}-{self.momentum_strategy.max_stocks_output} stocks"
        }
    
    def display_config(self):
        """Display current configuration"""
        print("\n📋 Current Strategy Configuration:")
        print("=" * 50)
        
        print("\n🎯 Momentum Strategy Parameters:")
        summary = self.get_momentum_strategy_summary()
        for key, value in summary.items():
            print(f"   {key}: {value}")
        
        print(f"\n📊 Database Settings:")
        print(f"   Database Path: {self.database.default_db_path}")
        print(f"   Backup Enabled: {self.database.backup_enabled}")
        
        print(f"\n📡 Data Source Settings:")
        print(f"   Yahoo Finance: {'Enabled' if self.data_sources.yahoo_finance_enabled else 'Disabled'}")
        print(f"   Rate Limit Delay: {self.data_sources.rate_limit_delay}s")
        
        print("=" * 50)


def main():
    """Test configuration manager"""
    print("🔧 NSE Paper Trading App - Configuration Manager")
    print("=" * 50)
    
    config_manager = ConfigManager()
    
    while True:
        print("\nConfiguration Options:")
        print("1. 📋 Display Current Configuration")
        print("2. ⚙️  Update Volume Surge Threshold")
        print("3. ⚙️  Update Max Drawdown Threshold")
        print("4. ⚙️  Update Volatility Range")
        print("5. ⚙️  Update EPS Quarters Required")
        print("6. 💾 Save Configuration")
        print("7. 🔄 Reload Configuration")
        print("8. 🚪 Exit")
        
        choice = input("\nEnter your choice (1-8): ").strip()
        
        if choice == '1':
            config_manager.display_config()
        
        elif choice == '2':
            try:
                current = config_manager.momentum_strategy.volume_surge_threshold
                print(f"Current volume surge threshold: {current * 100:.0f}%")
                new_value = float(input("Enter new threshold (e.g., 1.2 for 120%): "))
                config_manager.update_momentum_strategy_config(volume_surge_threshold=new_value)
                print(f"✅ Updated volume surge threshold to {new_value * 100:.0f}%")
            except ValueError:
                print("❌ Invalid input. Please enter a number.")
        
        elif choice == '3':
            try:
                current = config_manager.momentum_strategy.max_drawdown_threshold
                print(f"Current max drawdown threshold: {current * 100:.0f}%")
                new_value = float(input("Enter new threshold (e.g., 0.15 for 15%): "))
                config_manager.update_momentum_strategy_config(max_drawdown_threshold=new_value)
                print(f"✅ Updated max drawdown threshold to {new_value * 100:.0f}%")
            except ValueError:
                print("❌ Invalid input. Please enter a number.")
        
        elif choice == '4':
            try:
                current_low = config_manager.momentum_strategy.volatility_low_percentile
                current_high = config_manager.momentum_strategy.volatility_high_percentile
                print(f"Current volatility range: {current_low}-{current_high}%")
                low = int(input("Enter low percentile (e.g., 20): "))
                high = int(input("Enter high percentile (e.g., 80): "))
                config_manager.update_momentum_strategy_config(
                    volatility_low_percentile=low,
                    volatility_high_percentile=high
                )
                print(f"✅ Updated volatility range to {low}-{high}%")
            except ValueError:
                print("❌ Invalid input. Please enter integers.")
        
        elif choice == '5':
            try:
                current = config_manager.momentum_strategy.required_eps_quarters
                print(f"Current EPS quarters required: {current}/4")
                new_value = int(input("Enter required quarters (1-4): "))
                if 1 <= new_value <= 4:
                    config_manager.update_momentum_strategy_config(required_eps_quarters=new_value)
                    print(f"✅ Updated EPS quarters required to {new_value}/4")
                else:
                    print("❌ Please enter a value between 1 and 4.")
            except ValueError:
                print("❌ Invalid input. Please enter an integer.")
        
        elif choice == '6':
            config_manager.save_config()
        
        elif choice == '7':
            config_manager.load_config()
            config_manager.momentum_strategy = config_manager._load_momentum_strategy_config()
            print("✅ Configuration reloaded")
        
        elif choice == '8':
            print("Goodbye!")
            break
        
        else:
            print("❌ Invalid choice. Please try again.")


if __name__ == "__main__":
    main()
