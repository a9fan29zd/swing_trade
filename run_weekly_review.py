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