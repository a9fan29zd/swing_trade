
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