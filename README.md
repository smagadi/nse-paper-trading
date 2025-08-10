# NSE Paper Trading App 📈

A comprehensive Python-based paper trading application for NSE (National Stock Exchange) India stocks with advanced momentum strategy and intelligent data caching.

## 🎯 Features

- **NSE Top 50 Stock Universe**: Complete stock database with real-time price management
- **Advanced Momentum Strategy**: 7-stage filtering system with monthly rebalancing
- **Smart Data Caching**: Current week freshness logic to minimize API calls
- **External Configuration**: Easily tune strategy parameters via INI files
- **Batch Price Updates**: Weekend batch processing for optimal performance
- **SQLite Database**: Local data storage with efficient querying
- **Comprehensive Filtering**: Volume surge, drawdown, fundamental, and volatility filters

## 🏗️ Architecture

```
NSETrader/
├── main.py                 # Main application entry point
├── config/
│   └── strategy_config.ini # External configuration
├── src/
│   ├── config_manager.py   # Configuration management
│   ├── price_manager.py    # Smart price data caching
│   ├── database/
│   │   └── db_manager.py   # Database operations
│   ├── nse_database/
│   │   └── nse_database.py # NSE stock management
│   ├── strategies/
│   │   └── momentum_strategy.py # 7-stage momentum strategy
│   └── universe_selection/
│       └── nse_universe.py # Stock universe management
├── data/
│   └── nse_trading.db      # SQLite database
└── tests/                  # Unit tests
```

## 🚀 Quick Start

### Prerequisites

- Python 3.9+
- Virtual environment (recommended)

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/nse-paper-trading.git
   cd nse-paper-trading
   ```

2. **Create and activate virtual environment**
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the application**
   ```bash
   python main.py
   ```

## 🏗️ Project Structure

```
NSETrader/
├── src/                          # Source code
│   ├── database/                 # Database management
│   │   ├── __init__.py
│   │   └── db_manager.py        # SQLite database operations
│   ├── nse_database/             # NSE stock database management
│   │   ├── __init__.py
│   │   └── nse_database.py      # NSE Top 50 stocks handler
│   ├── strategies/               # Trading strategies
│   │   ├── __init__.py
│   │   └── momentum_strategy.py # Monthly momentum strategy
│   └── __init__.py
├── data/                         # Database and data files
├── tests/                        # Unit tests
├── .github/                      # GitHub specific files
├── .vscode/                      # VS Code configuration
├── main.py                       # Main application entry point
├── requirements.txt              # Python dependencies
└── README.md                     # This file
```

## 🚀 Getting Started

### Prerequisites
- Python 3.8 or higher
- pip (Python package installer)

### Installation

1. **Clone or setup the project**
   ```bash
   cd /path/to/NSETrader
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the application**
   ```bash
   python main.py
   ```

## 📦 Dependencies

- **requests**: HTTP library for API calls
- **pandas**: Data manipulation and analysis
- **python-dotenv**: Environment variable management
- **yfinance**: Yahoo Finance API wrapper
- **beautifulsoup4**: Web scraping utility
- **lxml**: XML/HTML parser
- **numpy**: Numerical computing for strategy calculations

## 🎮 Usage

### Running the Main Application

```bash
python main.py
```

The main menu provides the following options:
1. **NSE Database Setup**: Set up NSE Top 50 stocks in the database
2. **View Current NSE Database**: Display all stocks in your NSE database
3. **Update Stock Prices**: Fetch latest prices from Yahoo Finance
4. **Run Momentum Strategy**: Execute monthly momentum strategy with filtering
5. **View Strategy Results**: Display latest momentum strategy results
6. **Database Statistics**: View current database stats
7. **Exit**: Close the application

### Running NSE Database Module Directly

```bash
python src/nse_database/nse_database.py
```

### Running Momentum Strategy Directly

```bash
python src/strategies/momentum_strategy.py
```

## 🎯 Momentum Strategy

The application includes a sophisticated monthly momentum strategy with 7-stage filtering:

### Strategy Overview
- **Rebalancing**: Monthly (last trading day after market close)
- **Universe**: NSE Top 50 stocks
- **Objective**: Select high-momentum stocks with controlled risk

### 7-Stage Filtering Process

1. **12-Month Momentum Ranking**
   - Calculate total return over prior 12 months (excluding latest month)
   - Rank all stocks by this metric
   - Select top 70% for next stage

2. **Short-Term Momentum Filter**
   - Calculate 3-month and 6-month returns
   - Keep only stocks above median return in both periods

3. **Volume Surge Filter**
   - Retain stocks where current week volume > 150% of 60-day average
   - Identifies stocks with increasing interest

4. **Drawdown Filter**
   - Exclude stocks with max drawdown > 15% in last 3 months
   - Risk management filter

5. **Fundamental Filter**
   - Keep only stocks with positive EPS growth in all 4 quarters
   - Ensures fundamental strength

6. **Volatility Percentile Filter**
   - Keep stocks in 40th-80th volatility percentile
   - Avoids extremely low/high volatility stocks

7. **Event-Driven Volatility Exclusion**
   - Exclude stocks with recent exceptional price swings
   - Filters out event-driven anomalies

### Strategy Database Tables

- **momentum_strategy_results**: Final selected stocks with metrics
- **momentum_filter_tracking**: Tracks each filter stage
- **stock_price_history**: Historical price data for calculations

## 🗄️ Database Schema

### Stocks Table
- `id`: Primary key (auto-increment)
- `symbol`: Stock symbol (e.g., "RELIANCE")
- `company_name`: Full company name
- `sector`: Industry sector
- `market_cap`: Market capitalization
- `last_price`: Latest stock price
- `volume`: Trading volume
- `is_nse_top50`: Boolean flag for NSE Top 50 inclusion
- `created_at`: Record creation timestamp
- `updated_at`: Last update timestamp

## 📊 NSE Top 50 Stocks

The application includes the following NSE Top 50 (Nifty 50) stocks:

**Banking & Financial Services:**
- HDFCBANK, ICICIBANK, SBIN, KOTAKBANK, AXISBANK, BAJFINANCE, BAJAJFINSV, HDFCLIFE, SBILIFE, INDUSINDBK

**IT Services:**
- TCS, INFY, HCLTECH, WIPRO, TECHM, LTIM

**FMCG & Consumer:**
- HINDUNILVR, ITC, NESTLEIND, BRITANNIA, TATACONSUM

**Oil & Gas:**
- RELIANCE, ONGC, BPCL

**Automobile:**
- MARUTI, M&M, TATAMOTORS, EICHERMOT, HEROMOTOCO, BAJAJ-AUTO

**Pharma:**
- SUNPHARMA, CIPLA, DRREDDY, DIVISLAB

**Metals & Steel:**
- HINDALCO, JSWSTEEL, TATASTEEL

**And many more...**

## 🔧 Development

### Running Tests
```bash
python -m pytest tests/
```

### Code Structure
- **Database Layer**: `src/database/db_manager.py`
- **NSE Data Management**: `src/nse_database/nse_database.py`
- **Strategy Engine**: `src/strategies/momentum_strategy.py`
- **Main Application**: `main.py`

### Adding New Features
1. Create new modules in the `src/` directory
2. Update `main.py` to include new functionality
3. Add tests in the `tests/` directory
4. Update requirements.txt if new dependencies are needed

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/new-feature`)
3. Make your changes
4. Add tests for new functionality
5. Commit your changes (`git commit -am 'Add new feature'`)
6. Push to the branch (`git push origin feature/new-feature`)
7. Create a Pull Request

## 📝 License

This project is open source and available under the [MIT License](LICENSE).

## ⚠️ Disclaimer

This is a paper trading application for educational and practice purposes only. It should not be used for actual trading decisions. Always consult with financial advisors for real investment decisions.

## 🔮 Roadmap

- [ ] Portfolio management system
- [ ] Order management (Buy/Sell orders)
- [ ] P&L calculation and tracking
- [ ] Technical indicators integration
- [ ] Strategy backtesting framework
- [ ] Web interface using Flask/FastAPI
- [ ] Real-time data streaming
- [ ] Advanced charting capabilities

## 📞 Support

For questions, issues, or suggestions, please create an issue in the project repository.

---

**Happy Paper Trading! 📈🚀**
