"""
COPY THESE INTO SEPARATE FILES AND JUST RUN THEM
No editing needed - these are your daily/weekly commands
"""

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
STARTING_CAPITAL = 10000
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


# ============================================================================
# FILE 2: run_daily.py (Run EVERY TRADING DAY)
# ============================================================================
"""
Save this as: run_daily.py
Run: python run_daily.py
Time: 30 seconds
"""

from easy_trader import EasyTrader

# NEW: Import news sentiment analyzer
try:
    from news_sentiment_analyzer import get_news_sentiments_for_trading
    NEWS_AVAILABLE = True
except ImportError:
    NEWS_AVAILABLE = False
    print("⚠️  News sentiment not available (optional)")

trader = EasyTrader()
trader.load_all()

# ========== CUSTOMIZE THIS SECTION ==========
# Get your stock list
STOCKS_TO_TRADE = trader.tickers  # Auto-loads from your setup

# Option 1: With automatic news sentiment (RECOMMENDED)
if NEWS_AVAILABLE:
    print("Fetching news sentiment...")
    news_sentiments = get_news_sentiments_for_trading(STOCKS_TO_TRADE)
    predictions = trader.predict_all_stocks(news_sentiments=news_sentiments)
else:
    # Option 2: Without news (just patterns)
    predictions = trader.predict_all_stocks()

# Option 3: Manual news sentiment (if you have your own source)
# predictions = trader.predict_all_stocks(
#     news_sentiments={
#         "AAPL": True,   # Your source says positive
#         "MSFT": None,   # Neutral
#         "GOOGL": False  # Negative
#     }
# )
# ============================================

# Show recommendations
trader.print_trade_recommendations()

# Generate orders (optional - review before executing)
orders = trader.generate_orders()

if orders:
    print("\n" + "="*70)
    print("📋 ORDERS TO EXECUTE TODAY")
    print("="*70)
    for order in orders:
        print(f"{order['action']:6s} {order['shares']:4d} shares of {order['ticker']:6s} @ ${order['price']:.2f}")
        print(f"  Value: ${order['value']:.2f} | Confidence: {order['confidence']:.1f}%")
        
        # Show exit strategy for this order
        if order['ticker'] in predictions:
            pred = predictions[order['ticker']]
            exit_day = pred.get('best_exit_day', 'N/A')
            price_targets = pred.get('price_targets', {})
            target_key = f"day{exit_day}" if isinstance(exit_day, int) else "day1"
            target_price = price_targets.get(target_key, 0)
            
            if target_price > 0:
                print(f"  📅 Exit Plan: Day {exit_day} | Target: ${target_price:.2f}")
    print("="*70)
    
    # Enable this when you're ready for live trading
    # for order in orders:
    #     # YOUR BROKER API CALL HERE
    #     # Example: broker.place_order(order['ticker'], order['action'], order['shares'])
    #     print(f"✓ Executed: {order['action']} {order['ticker']}")
else:
    print("\n❌ No trades today - market conditions not favorable")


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


# ============================================================================
# FILE 4: run_weekly_review.py (Run EVERY WEEKEND)
# ============================================================================
"""
Save this as: run_weekly_review.py
Run: python run_weekly_review.py
Time: 2-3 minutes
"""

from easy_trader import EasyTrader

trader = EasyTrader()
trader.load_all()

# Generate weekly report
trader.generate_weekly_report()

# Optional: Retrain models (recommended once per month)
import datetime
today = datetime.date.today()

if today.day <= 7:  # First week of month
    print("\n" + "="*70)
    print("🔄 MONTHLY RETRAINING")
    print("="*70)
    response = input("Run monthly retraining? (takes 5-10 min) [y/N]: ")
    
    if response.lower() == 'y':
        trader.retrain_all_models()
        trader.save_all()
        print("✅ Models retrained and saved")
    else:
        print("Skipped retraining")


# ============================================================================
# FILE 5: quick_check.py (Quick status check anytime)
# ============================================================================
"""
Save this as: quick_check.py
Run: python quick_check.py
Time: 5 seconds
Check your portfolio status anytime
"""

from easy_trader import EasyTrader

trader = EasyTrader()
trader.load_all()

# Quick portfolio summary
trader.portfolio.print_portfolio_summary()

# Show latest predictions if available
if trader.latest_predictions:
    print("\n📊 Latest Predictions:")
    for ticker, pred in trader.latest_predictions.items():
        status = "TRADE ✓" if pred['should_trade'] else "SKIP ✗"
        print(f"  {ticker}: {pred['prediction']} | Confidence: {pred['confidence']:.1f}% | {status}")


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


# ============================================================================
# FILE 7: export_trades.py (Export trade history to Excel)
# ============================================================================
"""
Save this as: export_trades.py
Run: python export_trades.py
Export your trades for tax purposes or review
"""

from easy_trader import EasyTrader
import pandas as pd

trader = EasyTrader()
trader.load_all()

if trader.portfolio.trade_history:
    df = pd.DataFrame(trader.portfolio.trade_history)
    
    filename = f"data/trades_export_{pd.Timestamp.now().strftime('%Y%m%d')}.csv"
    df.to_csv(filename, index=False)
    
    print(f"✅ Trades exported to {filename}")
    print(f"Total trades: {len(df)}")
    
    # Summary
    print("\n📊 Trade Summary:")
    print(f"  Buys: {len(df[df['action']=='BUY'])}")
    print(f"  Sells: {len(df[df['action']=='SHORT'])}")
    print(f"  Closes: {len(df[df['action']=='CLOSE'])}")
    
    if 'pnl' in df.columns:
        total_pnl = df['pnl'].sum()
        print(f"  Total P&L: ${total_pnl:+,.2f}")
else:
    print("No trades recorded yet")


# ============================================================================
# FILE 8: emergency_close_all.py (Close all positions immediately)
# ============================================================================
"""
Save this as: emergency_close_all.py
Run: python emergency_close_all.py
Use this to close all positions in emergency (market crash, etc)
"""

from easy_trader import EasyTrader

print("⚠️  EMERGENCY: CLOSING ALL POSITIONS")
print("="*70)

trader = EasyTrader()
trader.load_all()

if not trader.portfolio.positions:
    print("No open positions to close")
else:
    response = input(f"Close {len(trader.portfolio.positions)} positions? [y/N]: ")
    
    if response.lower() == 'y':
        # Get current prices
        current_prices = {}
        for ticker in trader.portfolio.positions.keys():
            if ticker in trader.predictors:
                current_prices[ticker] = trader.predictors[ticker]['df']['Close'].iloc[-1]
        
        # Close all
        for ticker in list(trader.portfolio.positions.keys()):
            if ticker in current_prices:
                trader.portfolio.close_position(ticker, current_prices[ticker])
        
        trader.portfolio.save_portfolio()
        
        print("\n✅ All positions closed")
        trader.portfolio.print_portfolio_summary()
    else:
        print("Cancelled")


# ============================================================================
# FILE 9: performance_dashboard.py (Visual performance report)
# ============================================================================
"""
Save this as: performance_dashboard.py
Run: python performance_dashboard.py
See visual charts of your performance
"""

from easy_trader import EasyTrader
import matplotlib.pyplot as plt
import pandas as pd

trader = EasyTrader()
trader.load_all()

if not trader.portfolio.daily_values:
    print("No performance data yet. Trade for a few days first.")
else:
    df = pd.DataFrame(trader.portfolio.daily_values)
    
    fig, axes = plt.subplots(2, 1, figsize=(12, 8))
    
    # Portfolio value over time
    axes[0].plot(df['date'], df['total_value'], linewidth=2, color='green')
    axes[0].axhline(y=trader.initial_capital, color='gray', linestyle='--')
    axes[0].set_title('Portfolio Value Over Time', fontsize=14, fontweight='bold')
    axes[0].set_ylabel('Value ($)')
    axes[0].grid(True, alpha=0.3)
    
    # Cumulative return
    axes[1].plot(df['date'], df['return'], linewidth=2, color='blue')
    axes[1].axhline(y=0, color='red', linestyle='--')
    axes[1].fill_between(df['date'], df['return'], 0, alpha=0.3)
    axes[1].set_title('Cumulative Return', fontsize=14, fontweight='bold')
    axes[1].set_ylabel('Return (%)')
    axes[1].set_xlabel('Date')
    axes[1].grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig('reports/performance_dashboard.png', dpi=300)
    print("✅ Dashboard saved to reports/performance_dashboard.png")
    plt.show()


# ============================================================================
# INSTRUCTIONS
# ============================================================================
"""
HOW TO USE THESE SCRIPTS:

1. Copy each section above into separate .py files with the names shown
2. Edit ONLY the "CUSTOMIZE THIS SECTION" parts
3. Run the scripts in this order:

   FIRST TIME:
   python run_setup.py

   DAILY (before market opens):
   python run_daily.py
   
   OR paper trade first:
   python run_paper_trading.py  (for 1-2 months)
   
   WEEKLY (weekends):
   python run_weekly_review.py
   
   ANYTIME:
   python quick_check.py
   
   AS NEEDED:
   python add_new_stock.py
   python export_trades.py
   python performance_dashboard.py
   python emergency_close_all.py

That's it! You barely touch any code after setup.
"""
