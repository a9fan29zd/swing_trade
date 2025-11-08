"""
MAIN PIPELINE - Complete trading system with risk management
"""
import sys
import warnings
warnings.filterwarnings('ignore')

from stock_data_harvest import StockDataHarvester
from stock_pattern_analyzer import PatternAnalyzer
from stock_backtester import Backtester
from stock_feedback_optimizer import FeedbackOptimizer

class StockPredictor:
    def __init__(self, ticker, commission=0.001, slippage=0.0005):
        """
        Main stock prediction pipeline with realistic constraints
        
        Args:
            ticker: Stock ticker symbol (e.g., "AAPL")
            commission: Commission per trade (0.001 = 0.1%)
            slippage: Slippage per trade (0.0005 = 0.05%)
        """
        self.ticker = ticker
        self.commission = commission
        self.slippage = slippage
        
        self.harvester = StockDataHarvester(ticker)
        self.analyzer = PatternAnalyzer(
            model_type="random_forest",
            min_confidence=55,  # Only trade above 55% confidence
            min_movement=0.5    # Only trade if expecting >0.5% movement
        )
        self.backtester = Backtester(self.analyzer, commission=commission, slippage=slippage)
        self.optimizer = FeedbackOptimizer(self.analyzer, self.backtester)
        
        self.df = None
        self.is_trained = False
        self.backtest_results = None
    
    def setup(self, period="5y", optimize=True, initial_capital=10000):
        """
        Setup the entire pipeline: harvest data, train, backtest, optimize
        
        Args:
            period: How much historical data to use
            optimize: Whether to run optimization (takes longer but better results)
            initial_capital: Starting capital for backtest
        """
        print(f"\n{'='*70}")
        print(f"SETTING UP PREDICTOR FOR {self.ticker}")
        print(f"{'='*70}")
        
        # 1. Harvest data
        print("\n[1/4] HARVESTING DATA")
        print("-"*70)
        all_data = self.harvester.harvest_all_data(period=period)
        self.df = self.harvester.add_technical_features(all_data['daily'])
        print(f"Loaded {len(self.df)} days of data")
        
        # Validate data quality
        self.harvester.validate_data_quality(self.df)
        
        # 2. Initial training
        print("\n[2/4] INITIAL TRAINING")
        print("-"*70)
        self.analyzer.train(self.df, show_validation=True)
        self.is_trained = True
        
        # 3. Backtest
        print("\n[3/4] BACKTESTING")
        print("-"*70)
        self.backtester.walk_forward_test(
            self.df,
            train_window=252,
            retrain_frequency=5,
            initial_capital=initial_capital
        )
        initial_metrics = self.backtester.print_metrics()
        
        # 4. Optimize (if enabled)
        if optimize:
            print("\n[4/4] OPTIMIZATION (this may take a few minutes...)")
            print("-"*70)
            self.optimizer.iterative_improvement(
                self.df,
                iterations=2,
                initial_capital=initial_capital
            )
            
            # Final backtest after optimization
            print("\n" + "="*70)
            print("FINAL BACKTEST AFTER OPTIMIZATION")
            print("="*70)
            self.backtester.walk_forward_test(
                self.df,
                train_window=252,
                retrain_frequency=5,
                initial_capital=initial_capital
            )
            final_metrics = self.backtester.print_metrics()
            
            # Show improvement
            if initial_metrics and final_metrics:
                improvement = final_metrics['total_return'] - initial_metrics['total_return']
                print(f"\n💡 Optimization improved returns by {improvement:+.2f}%")
        else:
            print("\n[4/4] OPTIMIZATION SKIPPED")
            final_metrics = initial_metrics
        
        self.backtest_results = final_metrics
        
        print("\n" + "="*70)
        print("SETUP COMPLETE!")
        print("="*70)
        print(f"✓ Model trained and optimized")
        print(f"✓ Backtest complete")
        print(f"✓ Ready for predictions")
        
        # Reality check
        self._print_reality_check(final_metrics)
    
    def _print_reality_check(self, metrics):
        """Print honest assessment of strategy viability"""
        print("\n" + "="*70)
        print("⚠️  REALITY CHECK - Is This Strategy Worth Trading?")
        print("="*70)
        
        score = 0
        max_score = 5
        
        # Check 1: Prediction accuracy
        if metrics['prediction_accuracy'] > 55:
            print("✓ Prediction accuracy above breakeven (>55%)")
            score += 1
        else:
            print("❌ Prediction accuracy too low")
        
        # Check 2: Outperforms buy-and-hold
        if metrics['outperformance'] > 0:
            print(f"✓ Outperforms buy-and-hold by {metrics['outperformance']:.2f}%")
            score += 1
        else:
            print(f"❌ Underperforms buy-and-hold by {abs(metrics['outperformance']):.2f}%")
        
        # Check 3: Positive returns
        if metrics['total_return'] > 5:
            print(f"✓ Positive returns: {metrics['total_return']:.2f}%")
            score += 1
        else:
            print(f"❌ Returns too low: {metrics['total_return']:.2f}%")
        
        # Check 4: Good risk-adjusted returns
        if metrics['sharpe_ratio'] > 1.0:
            print(f"✓ Good risk-adjusted returns (Sharpe: {metrics['sharpe_ratio']:.2f})")
            score += 1
        else:
            print(f"⚠️  Low risk-adjusted returns (Sharpe: {metrics['sharpe_ratio']:.2f})")
        
        # Check 5: Acceptable drawdown
        if metrics['max_drawdown'] > -20:
            print(f"✓ Acceptable drawdown: {metrics['max_drawdown']:.2f}%")
            score += 1
        else:
            print(f"❌ Excessive drawdown: {metrics['max_drawdown']:.2f}%")
        
        print(f"\nScore: {score}/{max_score}")
        
        if score >= 4:
            print("\n✅ VERDICT: Strategy shows promise - proceed to paper trading")
        elif score >= 3:
            print("\n⚠️  VERDICT: Strategy marginal - paper trade with caution")
        else:
            print("\n❌ VERDICT: Strategy needs more work before trading")
        
        print("="*70)
    
    def predict_tomorrow(self, news_sentiment_boolean=None, show_reasoning=True):
        """
        Predict if tomorrow will be UP or DOWN with full risk assessment
        
        Args:
            news_sentiment_boolean: Your AI-powered news sentiment
                                   True=positive, False=negative, None=ignore
            show_reasoning: Print detailed reasoning
        
        Returns:
            Final decision dict with prediction, position size, and risk assessment
        """
        if not self.is_trained:
            raise Exception("Model not trained. Run setup() first.")
        
        # Get prediction from pattern analysis
        pattern_prediction = self.analyzer.predict_next_day(self.df, return_full_analysis=True)
        
        if show_reasoning:
            print("\n" + "="*70)
            print("TOMORROW'S PREDICTION")
            print("="*70)
            
            print(f"\n📊 PATTERN ANALYSIS:")
            print(f"   Direction: {pattern_prediction['prediction']}")
            print(f"   Confidence: {pattern_prediction['confidence']:.1f}%")
            print(f"   UP probability: {pattern_prediction['up_probability']:.1f}%")
            print(f"   DOWN probability: {pattern_prediction['down_probability']:.1f}%")
            print(f"   Market Volatility: {pattern_prediction['volatility_regime'].upper()}")
            print(f"   Market Trend: {pattern_prediction['trend_regime'].upper()}")
            print(f"   Risk Level: {pattern_prediction['risk_level']}")
        
        # Integrate news sentiment
        if news_sentiment_boolean is not None:
            news_signal = "POSITIVE (UP)" if news_sentiment_boolean else "NEGATIVE (DOWN)"
            if show_reasoning:
                print(f"\n📰 NEWS SENTIMENT: {news_signal}")
            
            pattern_says_up = pattern_prediction['prediction'] == 'UP'
            
            # Decision logic
            if pattern_says_up == news_sentiment_boolean:
                # Both agree - boost confidence
                final_prediction = 'UP' if news_sentiment_boolean else 'DOWN'
                confidence_boost = min(95, pattern_prediction['confidence'] + 8)
                position_multiplier = 1.15  # Slightly larger position
                reasoning = "✓ Pattern and news AGREE - strong signal"
            else:
                # They disagree - be cautious
                if pattern_prediction['confidence'] > 70:
                    # Trust high-confidence pattern
                    final_prediction = pattern_prediction['prediction']
                    confidence_boost = pattern_prediction['confidence'] - 5
                    position_multiplier = 0.8  # Reduce position
                    reasoning = "⚠️  Pattern HIGH confidence, news disagrees - following pattern but cautious"
                else:
                    # Low pattern confidence, trust news
                    final_prediction = 'UP' if news_sentiment_boolean else 'DOWN'
                    confidence_boost = 58  # Medium-low confidence
                    position_multiplier = 0.6  # Small position
                    reasoning = "⚠️  Pattern LOW confidence, news disagrees - following news but very cautious"
        else:
            # No news sentiment
            final_prediction = pattern_prediction['prediction']
            confidence_boost = pattern_prediction['confidence']
            position_multiplier = 1.0
            reasoning = "Pattern analysis only (no news sentiment provided)"
        
        # Calculate final position size
        base_position = pattern_prediction['position_size']
        final_position = min(base_position * position_multiplier, 1.0)
        
        # Final trading decision
        should_trade = (
            pattern_prediction['should_trade'] and
            confidence_boost >= self.analyzer.min_confidence and
            final_position > 0
        )
        
        # Estimate expected return (for sizing)
        expected_return = pattern_prediction['expected_movement']
        if final_prediction == 'DOWN':
            expected_return = -expected_return
        
        # Calculate transaction costs impact
        total_cost = (self.commission + self.slippage) * 2 * 100  # Round trip as %
        breakeven_move = total_cost
        
        final_decision = {
            'ticker': self.ticker,
            'prediction': final_prediction,
            'confidence': confidence_boost,
            'position_size': final_position,
            'should_trade': should_trade,
            'pattern_prediction': pattern_prediction['prediction'],
            'pattern_confidence': pattern_prediction['confidence'],
            'news_sentiment': news_sentiment_boolean,
            'reasoning': reasoning,
            'risk_level': pattern_prediction['risk_level'],
            'volatility_regime': pattern_prediction['volatility_regime'],
            'trend_regime': pattern_prediction['trend_regime'],
            'expected_move': expected_return,
            'breakeven_move': breakeven_move,
            'expected_profit_after_costs': expected_return - breakeven_move
        }
        
        if show_reasoning:
            print(f"\n🎯 FINAL DECISION: {final_prediction}")
            print(f"   Confidence: {confidence_boost:.1f}%")
            print(f"   Position Size: {final_position*100:.0f}%")
            print(f"   Should Trade: {'YES ✓' if should_trade else 'NO ✗'}")
            print(f"   Expected Move: {expected_return:+.2f}%")
            print(f"   Transaction Costs: {breakeven_move:.2f}%")
            print(f"   Net Expected Profit: {final_decision['expected_profit_after_costs']:+.2f}%")
            print(f"\n💡 Reasoning: {reasoning}")
            
            if not should_trade:
                print(f"\n⚠️  TRADE REJECTED:")
                if confidence_boost < self.analyzer.min_confidence:
                    print(f"   - Confidence too low ({confidence_boost:.1f}% < {self.analyzer.min_confidence}%)")
                if pattern_prediction['volatility_regime'] == 'high':
                    print(f"   - Volatility too high")
                if final_position == 0:
                    print(f"   - Position size = 0")
            
            print("="*70)
        
        return final_decision
    
    def save_model(self, filename=None):
        """Save trained model and settings"""
        if filename is None:
            filename = f"{self.ticker}_model.pkl"
        self.analyzer.save_model(filename)
        print(f"✓ Model saved to {filename}")
    
    def load_model(self, filename=None):
        """Load trained model"""
        if filename is None:
            filename = f"{self.ticker}_model.pkl"
        self.analyzer.load_model(filename)
        self.is_trained = True
        print(f"✓ Model loaded from {filename}")
    
    def quick_update_and_predict(self, news_sentiment=None):
        """
        Quick daily update: fetch latest data and predict
        (Use this after initial setup for daily predictions)
        
        Args:
            news_sentiment: Your news sentiment boolean
        
        Returns:
            Prediction dict
        """
        print(f"\nFetching latest data for {self.ticker}...")
        
        # Get fresh data
        all_data = self.harvester.harvest_all_data(period="1y")
        self.df = self.harvester.add_technical_features(all_data['daily'])
        
        print(f"Latest data: {self.df.index[-1].date()}")
        print(f"Current price: ${self.df['Close'].iloc[-1]:.2f}")
        
        # Make prediction
        return self.predict_tomorrow(news_sentiment_boolean=news_sentiment)


def main():
    """
    Example usage of the complete pipeline
    """
    # ========================================
    # CONFIGURATION
    # ========================================
    TICKER = "AAPL"  # Stock to trade
    INITIAL_CAPITAL = 10000  # Starting capital
    COMMISSION = 0.001  # 0.1% per trade (adjust for your broker)
    SLIPPAGE = 0.0005  # 0.05% slippage
    
    # Your AI news scanner result (True=positive, False=negative, None=ignore)
    NEWS_SENTIMENT = True
    
    # ========================================
    # OPTION 1: FULL SETUP (First time use)
    # ========================================
    print("Starting full pipeline setup...")
    print("(This will take a few minutes...)\n")
    
    predictor = StockPredictor(
        TICKER,
        commission=COMMISSION,
        slippage=SLIPPAGE
    )
    
    # Setup with optimization
    predictor.setup(
        period="5y",
        optimize=True,  # Set to False to skip optimization (faster)
        initial_capital=INITIAL_CAPITAL
    )
    
    # Make prediction with news sentiment
    decision = predictor.predict_tomorrow(news_sentiment_boolean=NEWS_SENTIMENT)
    
    # Save the trained model for future use
    predictor.save_model()
    
    # Plot backtest results
    predictor.backtester.plot_results()
    
    # ========================================
    # OPTION 2: QUICK DAILY PREDICTION
    # (After initial setup, use this daily)
    # ========================================
    # predictor = StockPredictor(TICKER)
    # predictor.load_model()
    # decision = predictor.quick_update_and_predict(news_sentiment=NEWS_SENTIMENT)
    
    # ========================================
    # YOUR TRADING LOGIC
    # ========================================
    print("\n" + "="*70)
    print("📈 RECOMMENDED ACTION")
    print("="*70)
    
    if decision['should_trade']:
        action = "BUY" if decision['prediction'] == "UP" else "SELL/SHORT"
        position_dollars = INITIAL_CAPITAL * decision['position_size']
        
        print(f"✓ TRADE: {action} {TICKER}")
        print(f"  Position Size: ${position_dollars:.2f} ({decision['position_size']*100:.0f}% of capital)")
        print(f"  Confidence: {decision['confidence']:.1f}%")
        print(f"  Expected Profit (after costs): {decision['expected_profit_after_costs']:+.2f}%")
        print(f"  Risk Level: {decision['risk_level']}")
        
        print(f"\n⚠️  RISK MANAGEMENT:")
        print(f"  - Set stop loss at: {-decision['expected_move']*0.5:.1f}%")
        print(f"  - Take profit at: {decision['expected_move']*1.5:.1f}%")
        print(f"  - Hold period: 1-3 days")
    else:
        print(f"✗ NO TRADE - Conditions not met")
        print(f"  Reason: {decision['reasoning']}")
        print(f"  Confidence: {decision['confidence']:.1f}%")
        print(f"\n  Stay in cash and wait for better opportunity")
    
    print("="*70)
    
    return decision


if __name__ == "__main__":
    decision = main()
