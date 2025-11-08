
# ============================================================================
# FILE 6: add_new_stock.py (Add stocks to your trading list)
# ============================================================================
"""
Save this as: add_new_stock.py
Run: python add_new_stock.py
Add new stocks to your system
"""

from easy_trader import EasyTrader

# ========== CUSTOMIZE THIS SECTION ==========
NEW_STOCKS = ["META", "AMZN"]  # Add any stocks you want
# ============================================

trader = EasyTrader()
trader.load_all()

print(f"\nAdding {len(NEW_STOCKS)} new stocks: {', '.join(NEW_STOCKS)}")

for ticker in NEW_STOCKS:
    if ticker not in trader.tickers:
        trader.tickers.append(ticker)

# Run setup for new stocks only
trader.full_setup(
    tickers=NEW_STOCKS,
    optimize=True,
    period="5y"
)

trader.save_all()

print("\n✅ New stocks added successfully!")