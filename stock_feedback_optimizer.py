"""
4. FEEDBACK OPTIMIZER - Improved with better validation and realistic constraints
"""
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.model_selection import RandomizedSearchCV, TimeSeriesSplit
import json

class FeedbackOptimizer:
    def __init__(self, analyzer, backtester):
        """
        Initialize optimizer with analyzer and backtester
        
        Args:
            analyzer: Instance of PatternAnalyzer
            backtester: Instance of Backtester
        """
        self.analyzer = analyzer
        self.backtester = backtester
        self.optimization_history = []
        
    def optimize_hyperparameters(self, df, n_iter=15):
        """
        Optimize model hyperparameters using time-series cross-validation
        
        Args:
            df: Historical data
            n_iter: Number of iterations for random search
        
        Returns:
            Best parameters and their performance
        """
        print("Optimizing hyperparameters with time-series validation...")
        
        X, y, _ = self.analyzer.prepare_features(df)
        X_scaled = self.analyzer.scaler.fit_transform(X)
        
        # Use TimeSeriesSplit for proper time-based validation
        tscv = TimeSeriesSplit(n_splits=5)
        
        # Define parameter grid (more conservative to prevent overfitting)
        if self.analyzer.model_type == "random_forest":
            param_grid = {
                'n_estimators': [50, 100, 150, 200],
                'max_depth': [5, 8, 10, 15],
                'min_samples_split': [20, 30, 50],
                'min_samples_leaf': [10, 15, 20],
                'max_features': ['sqrt', 'log2']
            }
        elif self.analyzer.model_type == "gradient_boost":
            param_grid = {
                'n_estimators': [50, 100, 150],
                'max_depth': [3, 5, 7],
                'learning_rate': [0.01, 0.05, 0.1],
                'subsample': [0.7, 0.8, 0.9],
                'min_samples_split': [20, 30, 50]
            }
        
        # Random search with time-series CV
        search = RandomizedSearchCV(
            self.analyzer.model,
            param_grid,
            n_iter=n_iter,
            cv=tscv,  # Time-series aware CV
            scoring='accuracy',
            n_jobs=-1,
            verbose=1,
            random_state=42
        )
        
        print("Running hyperparameter search...")
        search.fit(X_scaled, y)
        
        print(f"\nBest parameters found:")
        print(json.dumps(search.best_params_, indent=2))
        print(f"Best cross-validation accuracy: {search.best_score_:.2%}")
        
        # Update analyzer with best model
        self.analyzer.model = search.best_estimator_
        
        # Store optimization results
        self.optimization_history.append({
            'timestamp': pd.Timestamp.now(),
            'best_params': search.best_params_,
            'best_score': search.best_score_,
        })
        
        return search.best_params_, search.best_score_
    
    def optimize_trading_thresholds(self):
        """
        Find optimal confidence and position sizing thresholds based on backtest
        
        Returns:
            Optimal thresholds and expected performance
        """
        if self.backtester.results is None:
            print("No backtest results available. Run backtest first.")
            return None
        
        results = self.backtester.results
        trades = results[results['traded'] == True]
        
        if len(trades) == 0:
            print("No trades in backtest results.")
            return None
        
        print("\nOptimizing trading thresholds...")
        
        # Test different confidence thresholds
        thresholds = range(50, 85, 5)
        threshold_performance = []
        
        for threshold in thresholds:
            # Filter trades by confidence threshold
            filtered_trades = trades[trades['confidence'] >= threshold]
            
            if len(filtered_trades) > 10:  # Need at least 10 trades
                accuracy = filtered_trades['correct'].mean()
                net_pnl = filtered_trades['net_pnl'].sum()
                trade_count = len(filtered_trades)
                avg_pnl_per_trade = net_pnl / trade_count
                
                # Calculate return on initial capital
                roi = (net_pnl / self.backtester.initial_capital) * 100
                
                threshold_performance.append({
                    'threshold': threshold,
                    'accuracy': accuracy * 100,
                    'trades': trade_count,
                    'pct_kept': (trade_count / len(trades)) * 100,
                    'total_pnl': net_pnl,
                    'avg_pnl_per_trade': avg_pnl_per_trade,
                    'roi': roi
                })
        
        df_thresholds = pd.DataFrame(threshold_performance)
        
        print("\nConfidence Threshold Analysis:")
        print(df_thresholds.to_string(index=False))
        
        # Find optimal threshold (maximize ROI while keeping reasonable trade count)
        # Weight: 70% ROI, 30% trade frequency
        df_thresholds['score'] = (df_thresholds['roi'] * 0.7 + 
                                  df_thresholds['pct_kept'] * 0.3)
        
        optimal = df_thresholds.loc[df_thresholds['score'].idxmax()]
        
        print(f"\n{'='*60}")
        print("OPTIMAL THRESHOLD FOUND")
        print(f"{'='*60}")
        print(f"Confidence Threshold: {optimal['threshold']}%")
        print(f"Expected Accuracy: {optimal['accuracy']:.2f}%")
        print(f"Trade Frequency: {optimal['pct_kept']:.1f}% of opportunities")
        print(f"Expected ROI: {optimal['roi']:+.2f}%")
        print(f"Avg P&L per Trade: ${optimal['avg_pnl_per_trade']:+.2f}")
        print(f"{'='*60}")
        
        # Update analyzer with optimal threshold
        self.analyzer.min_confidence = optimal['threshold']
        
        return optimal
    
    def analyze_market_regimes(self):
        """
        Analyze performance across different market regimes
        """
        if self.backtester.results is None:
            print("No backtest results available.")
            return None
        
        results = self.backtester.results
        trades = results[results['traded'] == True]
        
        print("\n" + "="*60)
        print("MARKET REGIME ANALYSIS")
        print("="*60)
        
        # Analyze by volatility regime
        print("\n📊 Performance by Volatility Regime:")
        for regime in ['low', 'normal', 'high']:
            regime_trades = trades[trades['volatility_regime'] == regime]
            if len(regime_trades) > 0:
                accuracy = regime_trades['correct'].mean() * 100
                avg_pnl = regime_trades['net_pnl'].mean()
                total_pnl = regime_trades['net_pnl'].sum()
                print(f"\n   {regime.upper()} Volatility:")
                print(f"      Trades: {len(regime_trades)}")
                print(f"      Accuracy: {accuracy:.2f}%")
                print(f"      Avg P&L: ${avg_pnl:+.2f}")
                print(f"      Total P&L: ${total_pnl:+.2f}")
        
        # Analyze by trend regime
        print("\n📈 Performance by Trend Regime:")
        for regime in ['bull', 'bear', 'sideways']:
            regime_trades = trades[trades['trend_regime'] == regime]
            if len(regime_trades) > 0:
                accuracy = regime_trades['correct'].mean() * 100
                avg_pnl = regime_trades['net_pnl'].mean()
                total_pnl = regime_trades['net_pnl'].sum()
                print(f"\n   {regime.upper()} Trend:")
                print(f"      Trades: {len(regime_trades)}")
                print(f"      Accuracy: {accuracy:.2f}%")
                print(f"      Avg P&L: ${avg_pnl:+.2f}")
                print(f"      Total P&L: ${total_pnl:+.2f}")
        
        # Recommendations based on regime analysis
        print("\n💡 RECOMMENDATIONS:")
        
        # Find best volatility regime
        vol_performance = {}
        for regime in ['low', 'normal', 'high']:
            regime_trades = trades[trades['volatility_regime'] == regime]
            if len(regime_trades) > 5:
                vol_performance[regime] = regime_trades['net_pnl'].mean()
        
        if vol_performance:
            best_vol = max(vol_performance, key=vol_performance.get)
            worst_vol = min(vol_performance, key=vol_performance.get)
            print(f"   - Trade most in {best_vol.upper()} volatility")
            print(f"   - Avoid {worst_vol.upper()} volatility")
        
        print("="*60)
    
    def iterative_improvement(self, df, iterations=2, initial_capital=10000):
        """
        Run multiple cycles of: train -> backtest -> optimize -> repeat
        
        Args:
            df: Historical data
            iterations: Number of improvement cycles
            initial_capital: Starting capital for backtests
        
        Returns:
            Improvement history
        """
        print(f"\n{'='*70}")
        print(f"STARTING {iterations} ITERATIONS OF IMPROVEMENT")
        print(f"{'='*70}")
        
        improvement_history = []
        
        for i in range(iterations):
            print(f"\n{'='*70}")
            print(f"ITERATION {i+1}/{iterations}")
            print(f"{'='*70}")
            
            # 1. Train current model
            print("\n[Step 1/5] Training model...")
            train_metrics = self.analyzer.train(df, show_validation=True)
            
            # 2. Backtest
            print("\n[Step 2/5] Running backtest...")
            self.backtester.walk_forward_test(
                df,
                train_window=252,
                retrain_frequency=5,
                initial_capital=initial_capital
            )
            backtest_metrics = self.backtester.calculate_metrics()
            
            # 3. Optimize hyperparameters
            print("\n[Step 3/5] Optimizing hyperparameters...")
            best_params, best_cv_score = self.optimize_hyperparameters(df, n_iter=10)
            
            # 4. Optimize trading thresholds
            print("\n[Step 4/5] Optimizing trading thresholds...")
            optimal_threshold = self.optimize_trading_thresholds()
            
            # 5. Analyze market regimes
            print("\n[Step 5/5] Analyzing market regimes...")
            self.analyze_market_regimes()
            
            # Re-run backtest with optimized settings
            print("\n[Final] Re-running backtest with optimized settings...")
            self.backtester.walk_forward_test(
                df,
                train_window=252,
                retrain_frequency=5,
                initial_capital=initial_capital
            )
            final_metrics = self.backtester.calculate_metrics()
            
            # Store results
            improvement_history.append({
                'iteration': i + 1,
                'train_accuracy': train_metrics['validation_accuracy'],
                'initial_backtest_return': backtest_metrics['total_return'],
                'final_backtest_return': final_metrics['total_return'],
                'cv_accuracy': best_cv_score * 100,
                'best_params': best_params,
                'optimal_threshold': optimal_threshold['threshold'] if optimal_threshold else None,
                'final_sharpe': final_metrics['sharpe_ratio'],
                'final_max_drawdown': final_metrics['max_drawdown']
            })
            
            print(f"\n{'='*70}")
            print(f"ITERATION {i+1} SUMMARY")
            print(f"{'='*70}")
            print(f"Initial Backtest Return: {backtest_metrics['total_return']:+.2f}%")
            print(f"Final Backtest Return: {final_metrics['total_return']:+.2f}%")
            print(f"Improvement: {final_metrics['total_return'] - backtest_metrics['total_return']:+.2f}%")
            print(f"Sharpe Ratio: {final_metrics['sharpe_ratio']:.2f}")
            print(f"{'='*70}")
        
        # Print overall improvement summary
        print(f"\n{'='*70}")
        print("OVERALL IMPROVEMENT SUMMARY")
        print(f"{'='*70}")
        
        df_history = pd.DataFrame(improvement_history)
        print(df_history[['iteration', 'final_backtest_return', 'cv_accuracy', 'final_sharpe']].to_string(index=False))
        
        if len(improvement_history) > 0:
            first_return = improvement_history[0]['initial_backtest_return']
            final_return = improvement_history[-1]['final_backtest_return']
            total_improvement = final_return - first_return
            
            print(f"\nInitial Return: {first_return:+.2f}%")
            print(f"Final Return: {final_return:+.2f}%")
            print(f"Total Improvement: {total_improvement:+.2f}%")
        
        print(f"{'='*70}")
        
        return improvement_history
    
    def save_optimization_history(self, filename="optimization_history.json"):
        """Save optimization history to file"""
        with open(filename, 'w') as f:
            # Convert non-serializable objects
            history = []
            for record in self.optimization_history:
                serializable_record = {
                    'timestamp': record['timestamp'].isoformat(),
                    'best_params': record['best_params'],
                    'best_score': float(record['best_score'])
                }
                history.append(serializable_record)
            
            json.dump(history, f, indent=2)
        print(f"Optimization history saved to {filename}")


# Example usage
if __name__ == "__main__":
    from stock_data_harvest import StockDataHarvester
    from stock_pattern_analyzer import PatternAnalyzer
    from stock_backtester import Backtester
    
    # Get data
    print("Harvesting data...")
    harvester = StockDataHarvester("AAPL")
    all_data = harvester.harvest_all_data(period="5y")
    df = harvester.add_technical_features(all_data['daily'])
    
    # Create components
    analyzer = PatternAnalyzer(model_type="random_forest", min_confidence=55, min_movement=0.5)
    backtester = Backtester(analyzer, commission=0.001, slippage=0.0005)
    optimizer = FeedbackOptimizer(analyzer, backtester)
    
    # Run iterative improvement
    history = optimizer.iterative_improvement(df, iterations=2, initial_capital=10000)
    
    # Save optimized model
    analyzer.save_model("optimized_model.pkl")
    optimizer.save_optimization_history()
    
    # Plot final results
    backtester.plot_results()
