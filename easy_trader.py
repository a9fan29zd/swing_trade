"""
EASY TRADER - Your one-stop control panel
This file makes everything simple - you barely need to touch other files

USAGE:
1. First time: trader.full_setup(tickers=["AAPL", "MSFT"], initial_capital=10000)
2. Daily: trader.predict_all_stocks(news_sentiments={...})
3. Weekly: trader.generate_weekly_report()
"""

import os
import pickle
import pandas as pd
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

from stock_data_harvest import StockDataHarvester
from stock_pattern_analyzer import PatternAnalyzer
from stock_backtester import Backtester
from stock_feedback_optimizer import FeedbackOptimizer
from stock_portfolio_manager import PortfolioManager


class EasyTrader:
    def __init__(self, initial_capital=10000, commission=0.001, slippage=0.0005):
        """
        Your trading system control panel
        
        Args:
            initial_capital: Starting capital
            commission: Broker commission (0.001 = 0.1%)
            slippage: Slippage estimate (0.0005 = 0.05%)
        """
        self.initial_capital = initial_capital
        self.commission = commission
        self.slippage = slippage
        
        self.tickers = []
        self.predictors = {}  # {ticker: (harvester, analyzer, backtester)}
        self.portfolio = PortfolioManager(
            initial_capital=initial_capital,
            max_positions=5,
            max_position_size=0.25
        )
        
        self.latest_predictions = {}
        self.paper_trading = False
        self.paper_trades = []
        
        # Create folders
        os.makedirs('models', exist_ok=True)
        os.makedirs('data', exist_ok=True)
        os.makedirs('reports', exist_ok=True)
    
    def full_setup(self, tickers, initial_capital=None, optimize=True, period="5y"):
        """
        Complete setup for all stocks - run this once
        
        Args:
            tickers: List of stock tickers ["AAPL", "MSFT", "GOOGL"]
            initial_capital: Starting capital (optional, uses default if None)
            optimize: Run optimization (takes longer but better results)
            period: Historical data period ("1y", "2y", "5y", "max")
        """
        if initial_capital:
            self.initial_capital = initial_capital
            self.portfolio.initial_capital = initial_capital
            self.portfolio.current_capital = initial_capital
        
        self.tickers = tickers
        
        print(f"\n{'='*70}")
        print(f"🚀 SETTING UP EASY TRADER")
        print(f"{'='*70}")
        print(f"Stocks: {', '.join(tickers)}")
        print(f"Capital: ${self.initial_capital:,.2f}")
        print(f"Optimization: {'Enabled' if optimize else 'Disabled'}")
        print(f"{'='*70}\n")
        
        for i, ticker in enumerate(tickers, 1):
            print(f"\n{'#'*70}")
            print(f"PROCESSING {ticker} ({i}/{len(tickers)})")
            print(f"{'#'*70}")
            
            try:
                # Setup components for this stock
                harvester = StockDataHarvester(ticker)
                analyzer = PatternAnalyzer(
                    model_type="random_forest",
                    min_confidence=55,
                    min_movement=0.5
                )
                backtester = Backtester(analyzer, commission=self.commission, slippage=self.slippage)
                optimizer = FeedbackOptimizer(analyzer, backtester)
                
                # Get data
                print(f"\n[1/4] Downloading data...")
                all_data = harvester.harvest_all_data(period=period)
                
                # Get SPY data with error handling
                try:
                    spy_data = harvester.get_spy_data(period=period)
                    print("✓ SPY data downloaded for relative strength")
                except Exception as e:
                    print(f"⚠️  SPY data failed: {e}. Continuing without relative strength features.")
                    spy_data = None
                
                df = harvester.add_technical_features(all_data['daily'], spy_data)
                harvester.validate_data_quality(df)
            
            # Train
            print(f"\n[2/4] Training model...")
            analyzer.train(df, show_validation=True)
            
            # Backtest
            print(f"\n[3/4] Backtesting...")
            backtester.walk_forward_test(
                df,
                train_window=252,
                retrain_frequency=5,
                initial_capital=self.initial_capital
            )
            metrics = backtester.print_metrics()
            
            # Optimize
            if optimize:
                print(f"\n[4/4] Optimizing...")
                optimizer.iterative_improvement(df, iterations=2, initial_capital=self.initial_capital)
                
                # Final backtest
                backtester.walk_forward_test(
                    df,
                    train_window=252,
                    retrain_frequency=5,
                    initial_capital=self.initial_capital
                )
                final_metrics = backtester.print_metrics()
                
                # Save plot
                backtester.plot_results(save_path=f'reports/{ticker}_backtest.png')
            else:
                print(f"\n[4/4] Optimization skipped")
            
            # Save model
            analyzer.save_model(f'models/{ticker}_model.pkl')
            
            # Store
            self.predictors[ticker] = {
                'harvester': harvester,
                'analyzer': analyzer,
                'backtester': backtester,
                'df': df
            }
        
        print(f"\n{'='*70}")
        print("✅ SETUP COMPLETE!")
        print(f"{'='*70}")
        print(f"Models trained: {len(self.tickers)}")
        print(f"Models saved to: models/")
        print(f"Backtest reports: reports/")
        print(f"\nNext step: Run predict_all_stocks() daily")
        print(f"{'='*70}")
    
    def load_all(self):
        """Load all saved models"""
        # Load portfolio state
        self.portfolio.load_portfolio()
        
        # Try to load model config
        try:
            with open('models/config.pkl', 'rb') as f:
                config = pickle.load(f)
                self.tickers = config['tickers']
                self.initial_capital = config['initial_capital']
        except FileNotFoundError:
            print("⚠️  No config found. Please run full_setup() first or specify tickers manually.")
            return
        
        print(f"Loading models for: {', '.join(self.tickers)}")
        
        for ticker in self.tickers:
            harvester = StockDataHarvester(ticker)
            analyzer = PatternAnalyzer()
            
            # Load model
            model_file = f'models/{ticker}_model.pkl'
            if os.path.exists(model_file):
                analyzer.load_model(model_file)
                
                # Get fresh data (last year is enough for prediction)
                all_data = harvester.harvest_all_data(period="1y")
                
                # Get SPY data for relative strength
                try:
                    spy_data = harvester.get_spy_data(period="1y")
                except:
                    spy_data = None
                
                df = harvester.add_technical_features(all_data['daily'], spy_data)
                
                self.predictors[ticker] = {
                    'harvester': harvester,
                    'analyzer': analyzer,
                    'df': df
                }
                
                print(f"✓ Loaded {ticker}")
            else:
                print(f"⚠️  Model not found for {ticker}")
        
        print(f"\n✓ All models loaded successfully")
    
    def save_all(self):
        """Save all models and config"""
        # Save config
        config = {
            'tickers': self.tickers,
            'initial_capital': self.initial_capital,
            'commission': self.commission,
            'slippage': self.slippage
        }
        
        with open('models/config.pkl', 'wb') as f:
            pickle.dump(config, f)
        
        # Save portfolio
        self.portfolio.save_portfolio()
        
        print("✓ All models and config saved")
    
    def predict_all_stocks(self, news_sentiments=None):
        """
        Get predictions for all stocks
        
        Args:
            news_sentiments: Dict {ticker: True/False/None}
                            True = positive news, False = negative, None = neutral
        
        Returns:
            Dict of predictions
        """
        if not self.predictors:
            print("⚠️  No models loaded. Run load_all() or full_setup() first.")
            return {}
        
        predictions = {}
        
        print(f"\n{'='*70}")
        print(f"📊 PREDICTIONS FOR {datetime.now().strftime('%Y-%m-%d')}")
        print(f"{'='*70}")
        
        for ticker in self.tickers:
            if ticker not in self.predictors:
                print(f"⚠️  No model for {ticker}")
                continue
            
            try:
                predictor = self.predictors[ticker]
                df = predictor['df']
                analyzer = predictor['analyzer']
                
                # Get pattern prediction with complete error handling
                pattern_pred = analyzer.predict_next_day(df, return_full_analysis=True)
                
                # Validate prediction result
                if not pattern_pred or not isinstance(pattern_pred, dict):
                    print(f"⚠️  {ticker}: Invalid prediction result, skipping")
                    continue
                
                if 'prediction' not in pattern_pred:
                    print(f"⚠️  {ticker}: Missing prediction key, skipping")
                    continue
            
            # Integrate news sentiment if provided
            news_sentiment = news_sentiments.get(ticker) if news_sentiments else None
            
            if news_sentiment is not None:
                pattern_says_up = pattern_pred['prediction'] == 'UP'
                
                if pattern_says_up == news_sentiment:
                    final_prediction = 'UP' if news_sentiment else 'DOWN'
                    confidence_boost = min(95, pattern_pred['confidence'] + 8)
                    position_multiplier = 1.15
                else:
                    if pattern_pred['confidence'] > 70:
                        final_prediction = pattern_pred['prediction']
                        confidence_boost = pattern_pred['confidence'] - 5
                        position_multiplier = 0.8
                    else:
                        final_prediction = 'UP' if news_sentiment else 'DOWN'
                        confidence_boost = 58
                        position_multiplier = 0.6
            else:
                final_prediction = pattern_pred['prediction']
                confidence_boost = pattern_pred['confidence']
                position_multiplier = 1.0
            
            final_position = min(pattern_pred['position_size'] * position_multiplier, 1.0)
            should_trade = (
                pattern_pred['should_trade'] and
                confidence_boost >= analyzer.min_confidence and
                final_position > 0
            )
            
            predictions[ticker] = {
                'prediction': final_prediction,
                'confidence': confidence_boost,
                'position_size': final_position,
                'should_trade': should_trade,
                'risk_level': pattern_pred.get('risk_level', 'MEDIUM'),
                'expected_move': pattern_pred.get('expected_movement', 0),
                'volatility': pattern_pred.get('volatility_regime', 'normal'),
                'trend': pattern_pred.get('trend_regime', 'sideways'),
                # Exit timing
                'best_exit_day': pattern_pred.get('best_exit_day', 2),
                'exit_confidence': pattern_pred.get('exit_confidence', 50),
                'current_price': pattern_pred.get('current_price', 0),
                'price_targets': pattern_pred.get('price_targets', {}),
                'peak_return_estimate': pattern_pred.get('peak_return_estimate', 0)
            }
            
            # Print individual stock prediction
            status = "✓ TRADE" if should_trade else "✗ SKIP"
            print(f"\n{ticker}: {status}")
            print(f"  Direction: {final_prediction}")
            print(f"  Confidence: {confidence_boost:.1f}%")
            if should_trade:
                print(f"  Position: {final_position*100:.0f}%")
                print(f"  Expected: {pattern_pred.get('expected_movement', 0):+.2f}%")
                print(f"  Exit Day: {pattern_pred.get('best_exit_day', 'N/A')} (confidence: {pattern_pred.get('exit_confidence', 0):.1f}%)")
                
                # Safe target price access
                price_targets = pattern_pred.get('price_targets', {})
                target_key = f"day{pattern_pred.get('best_exit_day', 1)}"
                target_price = price_targets.get(target_key, 0)
                if target_price > 0:
                    print(f"  Target: ${target_price:.2f}")
        
        self.latest_predictions = predictions
        print(f"\n{'='*70}")
        
        return predictions
    
    def print_trade_recommendations(self):
        """Print actionable trade recommendations"""
        if not self.latest_predictions:
            print("No predictions available. Run predict_all_stocks() first.")
            return
        
        print(f"\n{'='*70}")
        print("🎯 TRADE RECOMMENDATIONS")
        print(f"{'='*70}")
        
        # Rank opportunities
        opportunities = self.portfolio.rank_opportunities(self.latest_predictions)
        
        if not opportunities:
            print("No trades recommended today.")
            print("Market conditions not favorable or confidence too low.")
            return
        
        # Select trades
        selected = self.portfolio.select_trades(opportunities)
        
        if not selected:
            print("All opportunities filtered out by position sizing rules.")
            return
        
        print(f"\nFound {len(opportunities)} opportunities, selected {len(selected)} best trades:")
        
        for i, trade in enumerate(selected, 1):
            ticker = trade['ticker']
            pred = trade['prediction']
            value = trade['position_value']
            
            print(f"\n{i}. {ticker} - {pred['prediction']}")
            print(f"   Entry Confidence: {pred['confidence']:.1f}%")
            print(f"   Position Size: ${value:.2f} ({value/self.initial_capital*100:.1f}% of capital)")
            print(f"   Expected Return: {pred['expected_move']:+.2f}%")
            print(f"   Risk: {pred['risk_level']}")
            
            # NEW: Exit strategy
            print(f"   📅 Exit Strategy:")
            print(f"      Exit Day: {pred.get('best_exit_day', 'N/A')} (confidence: {pred.get('exit_confidence', 0):.1f}%)")
            if 'current_price' in pred and 'price_targets' in pred:
                current_price = pred['current_price']
                price_targets = pred['price_targets']
                target_key = f"day{pred.get('best_exit_day', 1)}"
                target_price = price_targets.get(target_key, 0)
                
                print(f"      Current: ${current_price:.2f}")
                if target_price > 0:
                    print(f"      Target: ${target_price:.2f}")
            
            print(f"   Score: {trade['score']:.2f}")
        
        print(f"\n{'='*70}")
    
    def generate_orders(self):
        """Generate executable orders"""
        if not self.latest_predictions:
            print("No predictions. Run predict_all_stocks() first.")
            return []
        
        # Rank and select
        opportunities = self.portfolio.rank_opportunities(self.latest_predictions)
        selected = self.portfolio.select_trades(opportunities)
        
        if not selected:
            return []
        
        # Get current prices
        current_prices = {}
        for ticker in [s['ticker'] for s in selected]:
            predictor = self.predictors[ticker]
            current_prices[ticker] = predictor['df']['Close'].iloc[-1]
        
        # Generate orders
        orders = self.portfolio.generate_orders(selected, current_prices)
        
        return orders
    
    def enable_paper_trading(self):
        """Enable paper trading mode (track without real money)"""
        self.paper_trading = True
        print("✓ Paper trading mode enabled")
    
    def execute_paper_trades(self):
        """Record trades in paper trading mode"""
        if not self.paper_trading:
            print("Paper trading not enabled. Call enable_paper_trading() first.")
            return
        
        orders = self.generate_orders()
        
        if not orders:
            print("No orders to execute")
            return
        
        for order in orders:
            self.paper_trades.append({
                'date': datetime.now(),
                'ticker': order['ticker'],
                'action': order['action'],
                'shares': order['shares'],
                'price': order['price'],
                'confidence': order['confidence']
            })
            
            print(f"📝 Paper trade: {order['action']} {order['shares']} {order['ticker']} @ ${order['price']:.2f}")
        
        # Save paper trades
        pd.DataFrame(self.paper_trades).to_csv('data/paper_trades.csv', index=False)
        print(f"✓ Paper trades saved to data/paper_trades.csv")
    
    def show_paper_trading_results(self):
        """Show paper trading performance"""
        if not self.paper_trades:
            print("No paper trades recorded yet.")
            return
        
        df = pd.DataFrame(self.paper_trades)
        
        print(f"\n{'='*70}")
        print("📊 PAPER TRADING RESULTS")
        print(f"{'='*70}")
        print(f"Total Paper Trades: {len(df)}")
        print(f"Date Range: {df['date'].min()} to {df['date'].max()}")
        print(f"\nTrades by Stock:")
        print(df['ticker'].value_counts())
        print(f"\nAverage Confidence: {df['confidence'].mean():.1f}%")
        print(f"{'='*70}")
    
    def generate_weekly_report(self):
        """Generate weekly performance report"""
        report_date = datetime.now().strftime("%Y-%m-%d")
        
        print(f"\n{'='*70}")
        print(f"📈 WEEKLY REPORT - {report_date}")
        print(f"{'='*70}")
        
        # Portfolio summary
        self.portfolio.print_portfolio_summary()
        
        # Recent trades
        if self.portfolio.trade_history:
            recent_trades = pd.DataFrame(self.portfolio.trade_history).tail(10)
            print("\n📋 Recent Trades:")
            print(recent_trades[['date', 'ticker', 'action', 'shares', 'price']].to_string(index=False))
        
        # Performance by stock
        if self.predictors:
            print("\n📊 Performance by Stock:")
            for ticker in self.tickers:
                if ticker in self.predictors and 'backtester' in self.predictors[ticker]:
                    backtester = self.predictors[ticker]['backtester']
                    if backtester.results is not None:
                        metrics = backtester.calculate_metrics()
                        print(f"\n  {ticker}:")
                        print(f"    Accuracy: {metrics['prediction_accuracy']:.1f}%")
                        print(f"    Return: {metrics['total_return']:+.2f}%")
        
        print(f"\n{'='*70}")
        
        # Save report
        report_file = f"reports/weekly_report_{report_date}.txt"
        # You can expand this to save to file
    
    def retrain_all_models(self):
        """Retrain all models with latest data (run monthly)"""
        print("\n🔄 Retraining all models with latest data...")
        
        for ticker in self.tickers:
            print(f"\nRetraining {ticker}...")
            
            predictor = self.predictors[ticker]
            harvester = predictor['harvester']
            analyzer = predictor['analyzer']
            
            # Get fresh data
            all_data = harvester.harvest_all_data(period="2y")
            df = harvester.add_technical_features(all_data['daily'])
            
            # Retrain
            analyzer.train(df, show_validation=True)
            
            # Save updated model
            analyzer.save_model(f'models/{ticker}_model.pkl')
            
            # Update stored df
            predictor['df'] = df
        
        print("\n✓ All models retrained and saved")


# MAIN ENTRY POINT
def main():
    """
    Example of complete workflow
    """
    trader = EasyTrader(initial_capital=10000)
    
    # ========================================
    # FIRST TIME SETUP (Run once)
    # ========================================
    print("This is your first time setup. This will take 5-10 minutes.")
    print("After this, daily predictions take only 30 seconds.\n")
    
    trader.full_setup(
        tickers=["AAPL", "MSFT", "GOOGL"],
        optimize=True,
        period="5y"
    )
    
    trader.save_all()
    
    # ========================================
    # DAILY USAGE (Run this every day)
    # ========================================
    # trader = EasyTrader()
    # trader.load_all()
    
    # predictions = trader.predict_all_stocks(
    #     news_sentiments={
    #         "AAPL": True,   # Positive news
    #         "MSFT": None,   # Neutral
    #         "GOOGL": False  # Negative news
    #     }
    # )
    
    # trader.print_trade_recommendations()
    
    # # Enable paper trading
    # trader.enable_paper_trading()
    # trader.execute_paper_trades()


if __name__ == "__main__":
    main()
