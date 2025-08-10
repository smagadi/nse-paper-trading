<!-- Use this file to provide workspace-specific custom instructions to Copilot. For more details, visit https://code.visualstudio.com/docs/copilot/copilot-customization#_use-a-githubcopilotinstructionsmd-file -->

# NSE Paper Trading App - Copilot Instructions

This is a Python-based paper trading application for NSE (National Stock Exchange) India stocks.

## Project Context
- **Purpose**: Educational paper trading platform for Indian stock market
- **Target Market**: NSE (National Stock Exchange) India
- **Database**: SQLite for local data storage
- **Architecture**: Modular Python application

## Code Style Guidelines
- Follow PEP 8 Python style guidelines
- Use type hints for function parameters and return values
- Include comprehensive docstrings for all classes and functions
- Handle exceptions gracefully with informative error messages
- Use meaningful variable and function names

## Database Guidelines
- All stock symbols should be in uppercase (e.g., "RELIANCE", "TCS")
- Use parameterized queries to prevent SQL injection
- Include proper indexing for performance
- Always use context managers for database connections

## Stock Market Specific Guidelines
- Stock prices should be stored as REAL (floating-point) in database
- All prices are in Indian Rupees (INR)
- Stock symbols follow NSE naming convention
- Include proper error handling for market data API failures
- Add rate limiting for external API calls to avoid being blocked

## Module Structure
- `src/database/`: Database operations and schema management
- `src/nse_database/`: NSE stock database management (NSE Top 50)
- `src/strategies/`: Trading strategies (Momentum strategy)
- `src/portfolio/`: Portfolio management (planned)
- `src/orders/`: Order management (planned)
- `tests/`: Unit tests for all modules

## External APIs
- Yahoo Finance for stock price data (using yfinance library)
- NSE official data sources when available
- Always include fallback mechanisms for API failures

## Development Priorities
1. Data integrity and consistency
2. Error handling and logging
3. Performance optimization for database operations
4. Modular and extensible code structure
5. Comprehensive testing coverage
6. Strategy backtesting and validation
7. Risk management in strategies

## Strategy Guidelines
- All strategies should be modular and well-documented
- Include comprehensive filtering and risk management
- Store strategy results in separate database tables
- Provide clear filter tracking and elimination reasons
- Use proper statistical methods for momentum and volatility calculations
- Include edge case handling for insufficient data

## Future Enhancements
- Real-time data streaming
- Technical analysis indicators
- Portfolio performance tracking
- Strategy backtesting framework
- Web interface for better user experience
