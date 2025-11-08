# ============================================================================
# FILE 3: run_paper_trading.py (Practice without real money)
# ============================================================================
"""
Save this as: run_paper_trading.py
Run: python run_paper_trading.py
Time: 30 seconds
Use this for 1-2 months before real trading!
"""

from easy_trader import EasyTrader

trader = EasyTrader()
trader.load_all()
trader.enable_paper_trading()

# Get predictions
predictions = trader.predict_all_stocks()

# Show recommendations
trader.print_trade_recommendations()

# Record paper trades
trader.execute_paper_trades()

# Show cumulative performance
trader.show_paper_trading_results()

print("\n✅ Paper trades recorded!")
print("Keep running this daily for 1-2 months to verify strategy works")