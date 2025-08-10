#!/usr/bin/env python3
"""
Weekend Batch Price Update Script for NSE Paper Trading App
Run this script weekly to update all stock prices in bulk
"""

import sys
import os
from datetime import datetime, timedelta

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.database.db_manager import DatabaseManager
from src.price_manager import PriceManager


def main():
    """Main batch update function"""
    print("🔄 NSE Paper Trading App - Weekend Batch Price Update")
    print("=" * 60)
    print(f"📅 Update Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # Initialize components
    db_manager = DatabaseManager()
    price_manager = PriceManager(db_manager)
    
    # Check current data status
    print("📊 Checking current data status...")
    freshness_check = price_manager.check_data_freshness(max_age_days=7)
    
    print(f"   Total symbols: {freshness_check['total_symbols']}")
    print(f"   Fresh data: {freshness_check['fresh_count']}")
    print(f"   Stale data: {freshness_check['stale_count']}")
    
    if freshness_check['stale_count'] > 0:
        print(f"\n📋 Symbols needing update:")
        for item in freshness_check['stale_symbols'][:10]:  # Show first 10
            print(f"   {item['symbol']}: last updated {item['latest_date']}")
        if len(freshness_check['stale_symbols']) > 10:
            print(f"   ... and {len(freshness_check['stale_symbols']) - 10} more")
    
    print()
    
    # Ask for confirmation
    if freshness_check['stale_count'] == 0:
        print("✅ All data is fresh. Update anyway? (y/N): ", end="")
        response = input().strip().lower()
        if response != 'y':
            print("👋 No update needed. Exiting.")
            return
    else:
        print(f"🔄 Found {freshness_check['stale_count']} stocks with stale data.")
        print("📥 Proceed with batch update? (Y/n): ", end="")
        response = input().strip().lower()
        if response == 'n':
            print("👋 Update cancelled. Exiting.")
            return
    
    # Perform batch update
    print("\n🚀 Starting batch price update...")
    print("⚠️  This may take several minutes. Please wait...\n")
    
    # Update with longer period for more historical data
    stats = price_manager.batch_update_all_prices(period="2y", rate_limit=0.3)
    
    if 'error' in stats:
        print(f"❌ Batch update failed: {stats['error']}")
        return
    
    # Display results
    print("\n" + "=" * 60)
    print("📊 BATCH UPDATE SUMMARY")
    print("=" * 60)
    print(f"📅 Date: {stats['start_time'].strftime('%Y-%m-%d')}")
    print(f"⏱️  Duration: {stats['duration']}")
    print(f"📈 Total symbols: {stats['total_symbols']}")
    print(f"✅ Successful updates: {stats['successful_updates']}")
    print(f"❌ Failed updates: {stats['failed_updates']}")
    print(f"📊 Total records added/updated: {stats['total_records_added']}")
    
    if stats['errors']:
        print(f"\n❌ Errors encountered:")
        for error in stats['errors'][:5]:  # Show first 5 errors
            print(f"   {error['symbol']}: {error['error']}")
        if len(stats['errors']) > 5:
            print(f"   ... and {len(stats['errors']) - 5} more errors")
    
    # Success rate
    success_rate = (stats['successful_updates'] / stats['total_symbols']) * 100
    print(f"\n📊 Success Rate: {success_rate:.1f}%")
    
    if success_rate >= 90:
        print("🎉 Excellent! Batch update completed successfully.")
    elif success_rate >= 75:
        print("✅ Good! Most stocks updated successfully.")
    else:
        print("⚠️  Warning: Many updates failed. Check network connection and try again.")
    
    print(f"\n💡 Next steps:")
    print(f"   - Run momentum strategy to use fresh data")
    print(f"   - Schedule this script to run weekly for best results")
    print(f"   - Check update logs in the database for details")
    print("\n✅ Batch update completed!")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⏹️  Update cancelled by user.")
        print("👋 Goodbye!")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        print("💡 Please check your configuration and try again.")
        sys.exit(1)
