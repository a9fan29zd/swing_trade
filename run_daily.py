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