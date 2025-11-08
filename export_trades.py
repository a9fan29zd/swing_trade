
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

