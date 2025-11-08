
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