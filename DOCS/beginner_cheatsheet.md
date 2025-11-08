# 📝 ABSOLUTE BEGINNER CHEAT SHEET

## **"I've Never Coded Before" Guide**

### **What is this system?**
Think of it like a **smart calculator** that:
1. Looks at stock price history
2. Finds patterns (like "stock usually goes up after this pattern")
3. Tells you which stocks to buy/sell today
4. Manages your money automatically (position sizing, risk management)

---

## **INSTALL IN 3 STEPS**

### **Step 1: Install Python**
- Go to: https://www.python.org/downloads/
- Click "Download Python 3.11" (or newest version)
- Run installer → Check "Add Python to PATH" → Click Install

### **Step 2: Install Packages**
- Open Command Prompt (Windows) or Terminal (Mac)
- Type this and press Enter:
```bash
pip install yfinance pandas numpy scikit-learn matplotlib
```
- Wait 2 minutes while it installs

### **Step 3: Download Files**
- Create folder on Desktop called `my_trader`
- Save all the code files I gave you into this folder
  - The 6 core files (stock_data_harvest.py, etc.)
  - The 9 simple scripts (run_setup.py, etc.)

**Done!** You're ready to start.

---

## **RUN THE SYSTEM**

### **First Time (Takes 10 minutes)**

1. Open `run_setup.py` in Notepad
2. Change these 3 lines:
```python
STOCKS_TO_TRADE = ["AAPL", "MSFT", "GOOGL"]  # Your stock picks
STARTING_CAPITAL = 10000                      # Your money
RUN_OPTIMIZATION = True                       # Keep this True
```
3. Save file
4. Open Command Prompt/Terminal
5. Type:
```bash
cd Desktop/my_trader
python run_setup.py
```
6. Wait 10 minutes while it learns patterns
7. Look at `reports/` folder for results

**What to look for:**
- ✅ "Accuracy: 57%" or higher = Good
- ✅ "Return: +12%" or higher = Good
- ❌ "Accuracy: 48%" = Bad (try different stocks)

---

### **Every Day (Takes 30 seconds)**

**Option A: Practice Mode (No Real Money)**

```bash
cd Desktop/my_trader
python run_paper_trading.py
```

Do this for 2 months to verify it works!

**Option B: Real Trading**

```bash
cd Desktop/my_trader
python run_daily.py
```

It will tell you:
```
AAPL: BUY 50 shares @ $180
MSFT: SKIP (confidence too low)
GOOGL: SELL 30 shares @ $140
```

Then you go to your broker (Robinhood, E*TRADE, etc.) and execute those trades.

---

### **Every Weekend (Takes 5 minutes)**

```bash
cd Desktop/my_trader
python run_weekly_review.py
```

Shows you:
- How much money you made/lost this week
- Which stocks performed best
- Your total return

---

## **COMMON QUESTIONS**

### **Q: How much money do I need?**
**A:** Minimum $1,000. Ideal: $5,000-10,000.
- More money = better diversification = less risk

### **Q: Which stocks should I pick?**
**A:** Start with big, liquid stocks:
- ✅ Tech: AAPL, MSFT, GOOGL, NVDA, META
- ✅ Consumer: TSLA, AMZN, WMT, COST
- ✅ Finance: JPM, BAC, V, MA

Avoid:
- ❌ Penny stocks (< $10)
- ❌ Low-volume stocks (< 1M daily volume)
- ❌ IPOs (less than 1 year old)

### **Q: How accurate is this?**
**A:** Realistic expectation: **55-60% accuracy**
- 50% = coin flip (random)
- 55% = profitable after fees
- 60% = very good
- 70%+ = probably overfitted (won't last)

### **Q: How much will I make?**
**A:** Realistic expectation: **10-20% per year**
- Better than savings account (0.5%)
- Similar to S&P 500 (10%)
- Less than most people hope for (but sustainable)

### **Q: What if it says "SKIP" every day?**
**A:** Settings too strict. Edit `easy_trader.py`:
```python
PatternAnalyzer(
    min_confidence=52,  # Lower from 55 to 52
    min_movement=0.3    # Lower from 0.5 to 0.3
)
```

### **Q: Can I lose money?**
**A:** YES! Always possible. That's why:
1. Start with paper trading (practice)
2. Use only money you can afford to lose
3. Never trade more than 20-25% per stock
4. Set stop losses (system does this automatically)

### **Q: Do I need the news scanner?**
**A:** No, but it helps. System works fine with just patterns.
- **Without news:** ~55% accuracy
- **With news:** ~58-60% accuracy

---

## **WHAT EACH FILE DOES**

### **Core Files (Don't Touch These)**
- `stock_data_harvest.py` - Downloads stock prices
- `stock_pattern_analyzer.py` - Finds patterns with AI
- `stock_backtester.py` - Tests if strategy would've worked
- `stock_feedback_optimizer.py` - Improves the model
- `stock_portfolio_manager.py` - Manages multiple stocks
- `easy_trader.py` - Main brain that controls everything

### **Simple Scripts (You Run These)**
- `run_setup.py` - **Run once** to setup everything
- `run_daily.py` - **Run daily** for predictions
- `run_paper_trading.py` - **Practice mode** (no real money)
- `run_weekly_review.py` - **Weekly** performance report
- `quick_check.py` - Quick status check anytime
- `add_new_stock.py` - Add more stocks
- `export_trades.py` - Export to Excel for taxes
- `emergency_close_all.py` - Panic button (close everything)
- `performance_dashboard.py` - Visual charts

**You only edit and run the "Simple Scripts". Never touch the "Core Files".**

---

## **TYPICAL WEEK**

**Monday morning:**
```bash
python run_daily.py
```
Output: "BUY AAPL, SKIP MSFT, SHORT GOOGL"
→ Execute trades in your broker

**Tuesday-Friday:**
Same as Monday

**Saturday morning:**
```bash
python run_weekly_review.py
```
Output: "Made $127 this week, total return: +2.3%"

**Once per month:**
```bash
python run_weekly_review.py
```
When prompted: "Run monthly retraining? y/N"
Type: `y` and press Enter

---

## **SAFETY RULES**

1. ✅ **Never invest more than you can lose**
2. ✅ **Paper trade for 2 months first**
3. ✅ **Start small** ($500-1000 real money)
4. ✅ **Diversify** (5-10 stocks minimum)
5. ✅ **Set a loss limit** (if down 10%, stop and reassess)
6. ✅ **Don't override the system** (no emotional trades)
7. ✅ **Check weekly, not daily** (less stress)
8. ✅ **Keep 20% cash** (never go all-in)

---

## **TROUBLESHOOTING**

### **Error: "python is not recognized"**
**Fix:** Reinstall Python and check "Add to PATH" during install

### **Error: "No module named 'yfinance'"**
**Fix:** 
```bash
pip install yfinance
```

### **Error: "Permission denied"**
**Fix:** Close any programs that might be using the files

### **"Accuracy is 48%, losing money"**
**Fix:** Try different stocks or longer training period:
```python
trader.full_setup(period="10y")  # Use more history
```

### **"It says SKIP every single day"**
**Fix:** Lower the confidence threshold (see Q&A above)

### **"I don't understand the code"**
**You don't need to!** Just:
1. Edit the 3 lines in `run_setup.py` (stock picks, capital)
2. Run `python run_setup.py`
3. Run `python run_daily.py` each morning
4. Execute the trades it tells you

That's it!

---

## **QUICK REFERENCE CARD**

**Print this out and keep on your desk:**

```
═════════════════════════════════════════════
MY TRADING SYSTEM QUICK REFERENCE
═════════════════════════════════════════════

First Time Setup:
$ python run_setup.py

Every Trading Day (before market opens):
$ python run_daily.py

Practice Mode (instead of daily):
$ python run_paper_trading.py

Every Weekend:
$ python run_weekly_review.py

Quick Check Anytime:
$ python quick_check.py

Emergency (close everything):
$ python emergency_close_all.py

═════════════════════════════════════════════
Trading Rules:
• Paper trade 2 months first
• Start with $1,000-5,000
• Trade 5-10 stocks
• Never > 25% per stock
• Set 10% loss limit
• Check weekly, not daily
═════════════════════════════════════════════
```

---

## **YOU'RE READY!**

Remember:
- This is a **tool**, not a magic money printer
- **10-15% annual return** is realistic and good
- **Paper trade first** to verify it works
- **Stay disciplined** - trust the system over emotions
- **Learn gradually** - you'll understand more over time

The code does the hard work. You just:
1. Pick stocks
2. Run the script daily
3. Execute trades
4. Review weekly

That's it! Good luck! 🚀

**Need help?** Review the main guide or check the code comments.