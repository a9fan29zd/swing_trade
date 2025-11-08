# ============================================================================
# FILE 1: run_setup.py (Run ONCE at the beginning)
# ============================================================================
"""
Save this as: run_setup.py
Run: python run_setup.py
Time: 5-10 minutes
"""

from easy_trader import EasyTrader

print("="*70)
print("INITIAL SETUP - This runs once and takes 5-10 minutes")
print("="*70)

# ========== CUSTOMIZE THIS SECTION ==========
STOCKS_TO_TRADE = ["AAPL", "MSFT", "GOOGL", "TSLA", "NVDA", "AMD", "DDOG", 'IBM', 'SPY', 'COST']
STARTING_CAPITAL = 100000
RUN_OPTIMIZATION = True  # Set False to skip optimization (faster but less accurate)
# ============================================

trader = EasyTrader(initial_capital=STARTING_CAPITAL)

trader.full_setup(
    tickers=STOCKS_TO_TRADE,
    optimize=RUN_OPTIMIZATION,
    period="5y"
)

trader.save_all()

print("\n✅ SETUP COMPLETE!")
print("Next steps:")
print("1. Review the reports in the 'reports/' folder")
print("2. Run 'python run_daily.py' every trading day")
print("3. Run 'python run_weekly_review.py' every weekend")