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
