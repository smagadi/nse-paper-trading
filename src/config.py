"""
Configuration settings for NSE Paper Trading App
"""

import os
from pathlib import Path

# Project root directory
PROJECT_ROOT = Path(__file__).parent.parent

# Database configuration
DATABASE_DIR = PROJECT_ROOT / "data"
DATABASE_PATH = DATABASE_DIR / "nse_trading.db"

# API configuration
YAHOO_FINANCE_BASE_URL = "https://query1.finance.yahoo.com/v8/finance/chart"
NSE_SUFFIX = ".NS"  # Yahoo Finance suffix for NSE stocks

# Rate limiting (seconds between API calls)
API_RATE_LIMIT = 0.5

# Stock market configuration
MARKET_HOURS = {
    'start': '09:15',
    'end': '15:30',
    'timezone': 'Asia/Kolkata'
}

# NSE Top 50 configuration
NSE_TOP_50_NAME = "Nifty 50"
NSE_TOP_50_DESCRIPTION = "Top 50 stocks by market capitalization on NSE"

# Logging configuration
LOG_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

# Application metadata
APP_NAME = "NSE Paper Trading App"
APP_VERSION = "1.0.0"
APP_DESCRIPTION = "Educational paper trading platform for NSE India stocks"
