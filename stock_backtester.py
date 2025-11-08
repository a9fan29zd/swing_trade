"""
3. BACKTESTER - Enhanced with transaction costs and realistic P&L
"""
import pandas as pd
import numpy as np
from sklearn.model_selection import TimeSeriesSplit
import matplotlib.pyplot as plt

class Backtester:
    def __init__(self, analyzer, commission=0.001, slippage=0.0005):
        """
        Initialize backtester with realistic transaction costs
        
        Args:
            analyzer: Instance of PatternAnalyzer
            commission: Commission per trade (0.001 = 0.1%)
            slippage: Slippage per trade (0.0005 = 0.05%)
        """
        self.analyzer = analyzer
        self.commission = commission
        self.slippage = slippage
        self.total_transaction_cost = commission + slippage
        self.results = None
        self.portfolio_value = []
        
    def walk_forward_test(self, df, train_window=252, retrain_frequency=5, initial_capital=10000):
        """
        Walk-forward backtesting with realistic execution
        
        Args:
            df: DataFrame with all historical data
            train_window: Number of days to train on (252 = ~1 year)
            retrain_frequency: Retrain every N days (5 recommended, higher = faster but less adaptive)
            initial_capital: Starting capital in dollars
        
        Returns:
            DataFrame with backtest results including P&L
        """
        print(f"Starting walk-forward backtest with transaction costs...")
        print(f"Commission: {self.commission*100:.2f}%, Slippage: {self.slippage*100:.2f}%")
        print(f"Total cost per trade: {self.total_transaction_cost*100:.2f}%")
        print(f"Training window: {train_window} days, Retrain every: {retrain_frequency} days")
        
        # Prepare features and validate data
        X, y, df_clean = self.analyzer.prepare_features(df)
        
        if len(X) < train_window + 50:
            raise ValueError(f"Insufficient data: need at least {train_window + 50} samples, got {len(X)}")
        
        total_samples = len(X)
        estimated_retrains = (total_samples - train_window) // retrain_frequency
        
        if estimated_retrains > 100:
            print(f"\n⚠️  Warning: This backtest will retrain {estimated_retrains} times.")
            print(f"   This may take 10-30 minutes. Consider increasing retrain_frequency to 10-20.")
            response = input("   Continue? [y/N]: ")
            if response.lower() != 'y':
                print("Backtest cancelled.")
                return None
        
        results = []
        total_samples = len(X)
        capital = initial_capital
        days_since_retrain = 0
        
        # Walk forward through the data
        for i in range(train_window, total_samples - 1):
            # Progress indicator
            if i % 50 == 0:
                print(f"Progress: {i-train_window}/{total_samples - train_window - 1} | Capital: ${capital:.2f}")
            
            # Retrain periodically (not every day)
            if days_since_retrain == 0:
                X_train = X.iloc[i-train_window:i]
                y_train = y.iloc[i-train_window:i]
                
                X_train_scaled = self.analyzer.scaler.fit_transform(X_train)
                self.analyzer.model.fit(X_train_scaled, y_train)
            
            days_since_retrain = (days_since_retrain + 1) % retrain_frequency
            
            # Get prediction for this day
            X_test = X.iloc[[i]]
            X_test_scaled = self.analyzer.scaler.transform(X_test)
            
            prediction = self.analyzer.model.predict(X_test_scaled)[0]
            proba = self.analyzer.model.predict_proba(X_test_scaled)[0]
            confidence = max(proba) * 100
            
            # Get market conditions
            volatility = df_clean['volatility_regime'].iloc[i]
            trend = df_clean['trend_regime'].iloc[i]
            expected_move = df_clean['avg_abs_change'].iloc[i]
            
            # Calculate position size
            position_size = self.analyzer._calculate_position_size(confidence, volatility, trend)
            
            # Trading decision
            should_trade = (
                confidence >= self.analyzer.min_confidence and
                expected_move >= self.analyzer.min_movement and
                volatility != 'high'
            )
            
            # Calculate actual return
            actual_return = df_clean['next_day_return'].iloc[i]
            actual_direction = 1 if actual_return > 0 else 0
            
            # Calculate P&L if we trade
            if should_trade and position_size > 0:
                # Position value
                position_value = capital * position_size
                
                # Transaction costs (buy + sell)
                transaction_cost = position_value * self.total_transaction_cost * 2
                
                # Gross profit/loss
                if prediction == 1:  # Predicted UP, go long
                    gross_pnl = position_value * (actual_return / 100)
                else:  # Predicted DOWN, go short
                    # Short: profit when price goes down
                    # If actual_return = -2% (price down), we profit +2%
                    gross_pnl = position_value * (-actual_return / 100)
                
                # Net profit/loss after costs
                net_pnl = gross_pnl - transaction_cost
                
                # Update capital
                capital += net_pnl
                
                traded = True
            else:
                gross_pnl = 0
                net_pnl = 0
                transaction_cost = 0
                traded = False
            
            # Store results
            results.append({
                'date': df_clean.index[i],
                'close_price': df_clean['Close'].iloc[i],
                'actual_return': actual_return,
                'actual_direction': actual_direction,
                'predicted_direction': prediction,
                'confidence': confidence,
                'position_size': position_size,
                'traded': traded,
                'correct': prediction == actual_direction,
                'gross_pnl': gross_pnl,
                'transaction_cost': transaction_cost,
                'net_pnl': net_pnl,
                'capital': capital,
                'volatility_regime': volatility,
                'trend_regime': trend
            })
        
        self.results = pd.DataFrame(results)
        self.initial_capital = initial_capital
        self.final_capital = capital
        
        print(f"\n{'='*60}")
        print("Backtest complete!")
        print(f"Initial Capital: ${initial_capital:.2f}")
        print(f"Final Capital: ${capital:.2f}")
        print(f"Total Return: {((capital - initial_capital) / initial_capital * 100):.2f}%")
        print(f"{'='*60}")
        
        return self.results
    
    def calculate_metrics(self):
        """Calculate comprehensive performance metrics"""
        if self.results is None:
            print("No backtest results available. Run backtest first.")
            return None
        
        df = self.results
        
        # Filter only trades that were executed
        trades = df[df['traded'] == True]
        
        if len(trades) == 0:
            print("No trades executed in backtest!")
            return None
        
        # Basic accuracy metrics
        total_predictions = len(trades)
        correct_predictions = trades['correct'].sum()
        accuracy = correct_predictions / total_predictions
        
        # UP and DOWN prediction accuracy
        up_trades = trades[trades['predicted_direction'] == 1]
        down_trades = trades[trades['predicted_direction'] == 0]
        
        up_accuracy = up_trades['correct'].mean() if len(up_trades) > 0 else 0
        down_accuracy = down_trades['correct'].mean() if len(down_trades) > 0 else 0
        
        # Financial metrics
        total_gross_pnl = trades['gross_pnl'].sum()
        total_transaction_costs = trades['transaction_cost'].sum()
        total_net_pnl = trades['net_pnl'].sum()
        
        winning_trades = trades[trades['net_pnl'] > 0]
        losing_trades = trades[trades['net_pnl'] < 0]
        
        win_rate = len(winning_trades) / len(trades) if len(trades) > 0 else 0
        avg_win = winning_trades['net_pnl'].mean() if len(winning_trades) > 0 else 0
        avg_loss = losing_trades['net_pnl'].mean() if len(losing_trades) > 0 else 0
        
        # Calculate buy-and-hold comparison
        buy_hold_return = ((df['close_price'].iloc[-1] - df['close_price'].iloc[0]) / 
                          df['close_price'].iloc[0] * 100)
        
        strategy_return = ((self.final_capital - self.initial_capital) / 
                          self.initial_capital * 100)
        
        # Risk metrics
        returns_series = df['net_pnl'] / self.initial_capital
        sharpe_ratio = (returns_series.mean() / returns_series.std() * np.sqrt(252)) if returns_series.std() > 0 else 0
        
        # Maximum drawdown
        cumulative_returns = (1 + returns_series).cumprod()
        running_max = cumulative_returns.expanding().max()
        drawdown = (cumulative_returns - running_max) / running_max
        max_drawdown = drawdown.min() * 100
        
        metrics = {
            # Prediction accuracy
            'total_trades': total_predictions,
            'correct_predictions': correct_predictions,
            'prediction_accuracy': accuracy * 100,
            'up_trades': len(up_trades),
            'up_accuracy': up_accuracy * 100,
            'down_trades': len(down_trades),
            'down_accuracy': down_accuracy * 100,
            
            # Financial performance
            'initial_capital': self.initial_capital,
            'final_capital': self.final_capital,
            'total_return': strategy_return,
            'buy_hold_return': buy_hold_return,
            'outperformance': strategy_return - buy_hold_return,
            
            # Trade statistics
            'total_gross_pnl': total_gross_pnl,
            'total_transaction_costs': total_transaction_costs,
            'total_net_pnl': total_net_pnl,
            'cost_as_pct_of_gross': (total_transaction_costs / abs(total_gross_pnl) * 100) if total_gross_pnl != 0 else 0,
            
            # Win/Loss metrics
            'win_rate': win_rate * 100,
            'winning_trades': len(winning_trades),
            'losing_trades': len(losing_trades),
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'profit_factor': abs(winning_trades['net_pnl'].sum() / losing_trades['net_pnl'].sum()) if len(losing_trades) > 0 and losing_trades['net_pnl'].sum() != 0 else 0,
            
            # Risk metrics
            'sharpe_ratio': sharpe_ratio,
            'max_drawdown': max_drawdown,
            
            # Trading frequency
            'days_in_backtest': len(df),
            'trade_frequency': (total_predictions / len(df)) * 100
        }
        
        return metrics
    
    def print_metrics(self):
        """Print backtest metrics in detailed, readable format"""
        metrics = self.calculate_metrics()
        if metrics is None:
            return
        
        print("\n" + "="*70)
        print("COMPREHENSIVE BACKTEST RESULTS")
        print("="*70)
        
        print("\n📊 PREDICTION ACCURACY")
        print(f"   Total Trades: {metrics['total_trades']}")
        print(f"   Correct Predictions: {metrics['correct_predictions']}")
        print(f"   Overall Accuracy: {metrics['prediction_accuracy']:.2f}%")
        print(f"   UP Predictions: {metrics['up_trades']} (Accuracy: {metrics['up_accuracy']:.2f}%)")
        print(f"   DOWN Predictions: {metrics['down_trades']} (Accuracy: {metrics['down_accuracy']:.2f}%)")
        
        print("\n💰 FINANCIAL PERFORMANCE")
        print(f"   Initial Capital: ${metrics['initial_capital']:,.2f}")
        print(f"   Final Capital: ${metrics['final_capital']:,.2f}")
        print(f"   Total Return: {metrics['total_return']:+.2f}%")
        print(f"   Buy & Hold Return: {metrics['buy_hold_return']:+.2f}%")
        print(f"   Outperformance: {metrics['outperformance']:+.2f}%")
        
        print("\n💸 PROFIT & LOSS")
        print(f"   Gross P&L: ${metrics['total_gross_pnl']:+,.2f}")
        print(f"   Transaction Costs: ${metrics['total_transaction_costs']:,.2f}")
        print(f"   Net P&L: ${metrics['total_net_pnl']:+,.2f}")
        print(f"   Costs as % of Gross: {metrics['cost_as_pct_of_gross']:.1f}%")
        
        print("\n🎯 WIN/LOSS STATISTICS")
        print(f"   Win Rate: {metrics['win_rate']:.2f}%")
        print(f"   Winning Trades: {metrics['winning_trades']}")
        print(f"   Losing Trades: {metrics['losing_trades']}")
        print(f"   Average Win: ${metrics['avg_win']:+,.2f}")
        print(f"   Average Loss: ${metrics['avg_loss']:+,.2f}")
        print(f"   Profit Factor: {metrics['profit_factor']:.2f}")
        
        print("\n⚠️  RISK METRICS")
        print(f"   Sharpe Ratio: {metrics['sharpe_ratio']:.2f}")
        print(f"   Maximum Drawdown: {metrics['max_drawdown']:.2f}%")
        
        print("\n📈 TRADING ACTIVITY")
        print(f"   Days in Backtest: {metrics['days_in_backtest']}")
        print(f"   Trade Frequency: {metrics['trade_frequency']:.1f}% of days")
        
        # Reality check warnings
        print("\n⚠️  REALITY CHECK")
        if metrics['prediction_accuracy'] < 52:
            print("   ❌ Accuracy below breakeven threshold!")
        elif metrics['prediction_accuracy'] < 55:
            print("   ⚠️  Accuracy marginal - transaction costs eating profits")
        else:
            print("   ✓ Accuracy above breakeven threshold")
        
        if metrics['total_return'] < metrics['buy_hold_return']:
            print("   ❌ Underperformed buy-and-hold!")
        else:
            print("   ✓ Outperformed buy-and-hold")
        
        if metrics['sharpe_ratio'] < 1.0:
            print("   ⚠️  Low risk-adjusted returns (Sharpe < 1.0)")
        else:
            print("   ✓ Good risk-adjusted returns")
        
        print("="*70)
        
        return metrics
    
    def plot_results(self, save_path='backtest_results.png'):
        """Visualize backtest results with P&L"""
        if self.results is None:
            print("No backtest results available.")
            return
        
        fig, axes = plt.subplots(4, 1, figsize=(14, 12))
        
        # 1. Portfolio value over time
        axes[0].plot(self.results['date'], self.results['capital'], label='Strategy', linewidth=2)
        
        # Add buy-and-hold comparison
        initial_shares = self.initial_capital / self.results['close_price'].iloc[0]
        buy_hold_value = initial_shares * self.results['close_price']
        axes[0].plot(self.results['date'], buy_hold_value, label='Buy & Hold', linewidth=2, alpha=0.7)
        
        axes[0].axhline(y=self.initial_capital, color='gray', linestyle='--', alpha=0.5)
        axes[0].set_title('Portfolio Value Over Time', fontsize=12, fontweight='bold')
        axes[0].set_ylabel('Portfolio Value ($)')
        axes[0].legend()
        axes[0].grid(True, alpha=0.3)
        
        # 2. Cumulative P&L
        self.results['cumulative_pnl'] = self.results['net_pnl'].cumsum()
        axes[1].plot(self.results['date'], self.results['cumulative_pnl'], color='green', linewidth=2)
        axes[1].axhline(y=0, color='red', linestyle='--', alpha=0.5)
        axes[1].fill_between(self.results['date'], self.results['cumulative_pnl'], 0, 
                            where=self.results['cumulative_pnl'] >= 0, alpha=0.3, color='green')
        axes[1].fill_between(self.results['date'], self.results['cumulative_pnl'], 0,
                            where=self.results['cumulative_pnl'] < 0, alpha=0.3, color='red')
        axes[1].set_title('Cumulative Net P&L', fontsize=12, fontweight='bold')
        axes[1].set_ylabel('Cumulative P&L ($)')
        axes[1].grid(True, alpha=0.3)
        
        # 3. Rolling accuracy (20-day window)
        trades_only = self.results[self.results['traded'] == True].copy()
        if len(trades_only) > 20:
            trades_only['rolling_accuracy'] = trades_only['correct'].rolling(window=20).mean() * 100
            axes[2].plot(trades_only['date'], trades_only['rolling_accuracy'], linewidth=2)
            axes[2].axhline(y=50, color='red', linestyle='--', label='Random (50%)', alpha=0.7)
            axes[2].axhline(y=55, color='orange', linestyle='--', label='Breakeven (55%)', alpha=0.7)
            axes[2].set_title('Rolling Prediction Accuracy (20-trade window)', fontsize=12, fontweight='bold')
            axes[2].set_ylabel('Accuracy (%)')
            axes[2].legend()
            axes[2].grid(True, alpha=0.3)
        
        # 4. Trade P&L distribution
        axes[3].hist(trades_only['net_pnl'], bins=50, edgecolor='black', alpha=0.7)
        axes[3].axvline(x=0, color='red', linestyle='--', linewidth=2)
        axes[3].set_title('Trade P&L Distribution', fontsize=12, fontweight='bold')
        axes[3].set_xlabel('Net P&L per Trade ($)')
        axes[3].set_ylabel('Frequency')
        axes[3].grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"\nResults plotted and saved to {save_path}")
        plt.show()


# Example usage
if __name__ == "__main__":
    from stock_data_harvest import StockDataHarvester
    from stock_pattern_analyzer import PatternAnalyzer
    
    # Get data
    harvester = StockDataHarvester("AAPL")
    all_data = harvester.harvest_all_data(period="5y")
    df = harvester.add_technical_features(all_data['daily'])
    
    # Create analyzer with risk management
    analyzer = PatternAnalyzer(model_type="random_forest", min_confidence=55, min_movement=0.5)
    
    # Run backtest with transaction costs
    backtester = Backtester(
        analyzer,
        commission=0.001,    # 0.1% commission
        slippage=0.0005      # 0.05% slippage
    )
    
    results = backtester.walk_forward_test(
        df,
        train_window=252,
        retrain_frequency=5,
        initial_capital=10000
    )
    
    # Print comprehensive metrics
    metrics = backtester.print_metrics()
    
    # Plot results
    backtester.plot_results()
