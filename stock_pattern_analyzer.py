"""
2. PATTERN ANALYZER - Enhanced with ensemble models and exit timing
"""
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
import pickle
import warnings
warnings.filterwarnings('ignore')

class PatternAnalyzer:
    def __init__(self, model_type="ensemble", min_confidence=55, min_movement=0.5):
        """
        Initialize the pattern analyzer with ensemble approach
        
        Args:
            model_type: "ensemble" (recommended), "random_forest", or "gradient_boost"
            min_confidence: Minimum confidence % to generate a signal (default 55%)
            min_movement: Minimum expected movement % to trade (default 0.5%)
        """
        self.model_type = model_type
        self.min_confidence = min_confidence
        self.min_movement = min_movement
        
        # HIGH PRIORITY IMPROVEMENT: ENSEMBLE MODELS
        self.models = {}
        self.model_weights = {}
        self.exit_predictor = None  # Predicts best exit day
        
        self.scaler = StandardScaler()
        self.feature_importance = None
        self.training_metrics = {}
        
        # Initialize ensemble
        if model_type == "ensemble":
            self.models = {
                'rf': RandomForestClassifier(
                    n_estimators=100,
                    max_depth=10,
                    min_samples_split=20,
                    min_samples_leaf=10,
                    random_state=42,
                    n_jobs=-1,
                    class_weight='balanced'
                ),
                'gb': GradientBoostingClassifier(
                    n_estimators=100,
                    max_depth=5,
                    learning_rate=0.05,
                    min_samples_split=20,
                    min_samples_leaf=10,
                    random_state=42
                ),
                'lr': LogisticRegression(
                    max_iter=1000,
                    random_state=42,
                    class_weight='balanced'
                )
            }
            # Initial equal weights, will be adjusted based on performance
            self.model_weights = {'rf': 0.5, 'gb': 0.3, 'lr': 0.2}
        else:
            # Single model
            if model_type == "random_forest":
                self.model = RandomForestClassifier(
                    n_estimators=100,
                    max_depth=10,
                    min_samples_split=20,
                    min_samples_leaf=10,
                    random_state=42,
                    n_jobs=-1,
                    class_weight='balanced'
                )
            elif model_type == "gradient_boost":
                self.model = GradientBoostingClassifier(
                    n_estimators=100,
                    max_depth=5,
                    learning_rate=0.05,
                    min_samples_split=20,
                    min_samples_leaf=10,
                    random_state=42
                )
    
    def prepare_features(self, df):
        """
        Prepare ENHANCED features for the model
        Returns X (features), y (target), and clean dataframe
        """
        # Enhanced feature set with new additions
        feature_cols = [
            # Basic price
            'price_change_pct', 'MA5', 'MA10', 'MA20', 'MA50',
            
            # Volume
            'volume_ratio', 'order_imbalance', 'volume_surge',
            
            # Volatility
            'daily_range_pct', 'volatility_20d',
            
            # Technical
            'RSI', 'MACD', 'MACD_signal', 'MACD_histogram',
            'BB_width', 'BB_position',
            
            # NEW: Overnight patterns
            'overnight_return', 'overnight_momentum_3d', 'overnight_momentum_5d',
            'intraday_return', 'gap_up', 'gap_down',
            
            # NEW: Microstructure
            'closing_strength', 'opening_strength',
            
            # NEW: Relative strength (if available)
            'relative_strength', 'relative_strength_5d', 'beta_to_market',
            
            # Momentum
            'momentum_3d', 'momentum_5d', 'momentum_10d',
            
            # Trend
            'above_ma20', 'above_ma50', 'ma_cross',
            
            # Position
            'price_position', 'consecutive_up', 'consecutive_down'
        ]
        
        df = df.copy()
        
        # Only use features that exist in dataframe
        feature_cols = [col for col in feature_cols if col in df.columns]
        
        # Drop rows with NaN values
        df_clean = df.dropna()
        
        X = df_clean[feature_cols]
        y = df_clean['next_day_up']
        
        return X, y, df_clean
    
    def prepare_exit_features(self, df):
        """
        Prepare features for exit timing prediction
        Predicts which day (1-5) will have the best exit
        """
        X, _, df_clean = self.prepare_features(df)
        
        # Check if we have the required columns for exit timing
        required_cols = ['next_day_return', 'day2_return', 'day3_return', 'day5_return']
        missing_cols = [col for col in required_cols if col not in df_clean.columns]
        
        if missing_cols:
            print(f"⚠️  Missing columns for exit timing: {missing_cols}")
            # Return dummy data that won't be used
            y_exit = pd.Series([0] * len(X), index=X.index)
            return X, y_exit, df_clean
        
        # Target: which day has the best return (highest absolute value)
        returns = df_clean[required_cols].fillna(0)
        
        # Best exit day (0-3 representing days 1-5)
        y_exit = returns.abs().idxmax(axis=1).map({
            'next_day_return': 0,
            'day2_return': 1,
            'day3_return': 2,
            'day5_return': 3
        }).fillna(0).astype(int)
        
        return X, y_exit, df_clean
    
    def train(self, df, show_validation=True):
        """
        Train the model(s) on historical data with validation
        
        Args:
            df: DataFrame with features and targets
            show_validation: Show train/validation split metrics
        
        Returns:
            Dictionary with training metrics
        """
        print("Preparing features...")
        X, y, df_clean = self.prepare_features(df)
        
        # Validate we have enough data
        if len(X) < 100:
            raise ValueError(f"Insufficient data: need at least 100 samples, got {len(X)}")
        
        # Check for NaN or inf values
        if X.isnull().any().any():
            print("⚠️  Warning: NaN values detected in features, filling with 0")
            X = X.fillna(0)
        
        if np.isinf(X.values).any():
            print("⚠️  Warning: Inf values detected in features, replacing with max/min")
            X = X.replace([np.inf, -np.inf], [X.replace([np.inf, -np.inf], np.nan).max().max(), 
                                               X.replace([np.inf, -np.inf], np.nan).min().min()])
        
        print(f"Training on {len(X)} samples with {len(X.columns)} features...")
        print(f"Class distribution: UP={y.sum()} ({y.mean()*100:.1f}%), DOWN={len(y)-y.sum()} ({(1-y.mean())*100:.1f}%)")
        
        # Time-based train/validation split
        split_idx = int(len(X) * 0.8)
        X_train, X_val = X.iloc[:split_idx], X.iloc[split_idx:]
        y_train, y_val = y.iloc[:split_idx], y.iloc[split_idx:]
        
        # Scale features
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_val_scaled = self.scaler.transform(X_val)
        
        # Train ensemble or single model
        if self.model_type == "ensemble":
            print("\n🎯 Training ensemble of 3 models...")
            
            model_performances = {}
            
            for name, model in self.models.items():
                print(f"  Training {name.upper()}...")
                model.fit(X_train_scaled, y_train)
                
                train_acc = model.score(X_train_scaled, y_train)
                val_acc = model.score(X_val_scaled, y_val)
                
                model_performances[name] = val_acc
                print(f"    Train: {train_acc:.2%} | Val: {val_acc:.2%}")
            
            # Update model weights based on validation performance
            total_perf = sum(model_performances.values())
            if total_perf > 0:
                self.model_weights = {
                    name: perf / total_perf 
                    for name, perf in model_performances.items()
                }
            else:
                # Fallback to equal weights if all perform poorly
                self.model_weights = {'rf': 0.5, 'gb': 0.3, 'lr': 0.2}
            
            print(f"\n  Ensemble weights: {self.model_weights}")
            
            # Calculate ensemble performance
            val_preds_proba = self._ensemble_predict_proba(X_val_scaled)
            val_preds = (val_preds_proba[:, 1] > 0.5).astype(int)
            val_acc = (val_preds == y_val).mean()
            
            train_preds_proba = self._ensemble_predict_proba(X_train_scaled)
            train_preds = (train_preds_proba[:, 1] > 0.5).astype(int)
            train_acc = (train_preds == y_train).mean()
            
            # Feature importance: weighted average from RF and GB
            importances = []
            weights_sum = 0
            
            if 'rf' in self.models and hasattr(self.models['rf'], 'feature_importances_'):
                importances.append(self.models['rf'].feature_importances_ * self.model_weights.get('rf', 0))
                weights_sum += self.model_weights.get('rf', 0)
            
            if 'gb' in self.models and hasattr(self.models['gb'], 'feature_importances_'):
                importances.append(self.models['gb'].feature_importances_ * self.model_weights.get('gb', 0))
                weights_sum += self.model_weights.get('gb', 0)
            
            if importances and weights_sum > 0:
                avg_importance = np.sum(importances, axis=0) / weights_sum
                self.feature_importance = pd.DataFrame({
                    'feature': X.columns,
                    'importance': avg_importance
                }).sort_values('importance', ascending=False)
        else:
            # Single model
            self.model.fit(X_train_scaled, y_train)
            
            train_acc = self.model.score(X_train_scaled, y_train)
            val_acc = self.model.score(X_val_scaled, y_val)
            
            if hasattr(self.model, 'feature_importances_'):
                self.feature_importance = pd.DataFrame({
                    'feature': X.columns,
                    'importance': self.model.feature_importances_
                }).sort_values('importance', ascending=False)
        
        # Train exit timing predictor
        print("\n🎯 Training exit timing predictor...")
        try:
            X_exit, y_exit, _ = self.prepare_exit_features(df)
            
            # Ensure we have enough data
            if len(X_exit) < split_idx + 50:
                print("  ⚠️  Not enough data for exit predictor, using defaults")
                self.exit_predictor = None
                exit_acc = 0
            else:
                X_exit_train = self.scaler.transform(X_exit.iloc[:split_idx])
                X_exit_val = self.scaler.transform(X_exit.iloc[split_idx:])
                y_exit_train = y_exit.iloc[:split_idx]
                y_exit_val = y_exit.iloc[split_idx:]
                
                self.exit_predictor = RandomForestClassifier(
                    n_estimators=50,
                    max_depth=8,
                    random_state=42,
                    n_jobs=-1
                )
                self.exit_predictor.fit(X_exit_train, y_exit_train)
                
                exit_acc = self.exit_predictor.score(X_exit_val, y_exit_val)
                print(f"  Exit timing accuracy: {exit_acc:.2%}")
        except Exception as e:
            print(f"  ⚠️  Exit predictor training failed: {e}")
            self.exit_predictor = None
            exit_acc = 0
        
        # Feature importance
        if self.feature_importance is not None:
            print("\nTop 10 most important features:")
            print(self.feature_importance.head(10).to_string(index=False))
        
        # Check for overfitting
        overfit_gap = train_acc - val_acc
        
        self.training_metrics = {
            'train_accuracy': train_acc,
            'validation_accuracy': val_acc,
            'overfit_gap': overfit_gap,
            'exit_accuracy': exit_acc,
            'n_samples': len(X),
            'n_features': len(X.columns)
        }
        
        print(f"\nEntry prediction - Train: {train_acc:.2%} | Val: {val_acc:.2%}")
        
        if overfit_gap > 0.10:
            print(f"⚠️  WARNING: Possible overfitting detected (gap: {overfit_gap:.2%})")
        else:
            print(f"✓ Overfitting check passed (gap: {overfit_gap:.2%})")
        
        return self.training_metrics
    
    def _ensemble_predict_proba(self, X_scaled):
        """Get weighted ensemble prediction probabilities"""
        # Ensure X_scaled is 2D
        if len(X_scaled.shape) == 1:
            X_scaled = X_scaled.reshape(1, -1)
        
        predictions = []
        weights = []
        
        for name, model in self.models.items():
            pred = model.predict_proba(X_scaled)
            predictions.append(pred)
            weights.append(self.model_weights[name])
        
        # Weighted average
        ensemble_pred = np.average(predictions, axis=0, weights=weights)
        
        return ensemble_pred
    
    def predict_next_day(self, df, return_full_analysis=True):
        """
        Predict entry AND exit timing with confidence levels
        
        Returns:
            Dictionary with entry prediction, exit timing, and expected returns
        """
        X, _, df_clean = self.prepare_features(df)
        
        # Use only the last row
        X_last = X.iloc[[-1]]
        
        # CRITICAL: Check if features match what model was trained on
        if hasattr(self.scaler, 'feature_names_in_'):
            expected_features = list(self.scaler.feature_names_in_)
            current_features = list(X_last.columns)
            
            if set(expected_features) != set(current_features):
                print(f"⚠️  Feature mismatch detected!")
                print(f"   Model expects: {len(expected_features)} features")
                print(f"   Data has: {len(current_features)} features")
                
                # Try to align features
                missing = set(expected_features) - set(current_features)
                extra = set(current_features) - set(expected_features)
                
                if missing:
                    print(f"   Missing features: {missing}")
                    # Add missing features with zeros
                    for feat in missing:
                        X_last[feat] = 0
                
                if extra:
                    print(f"   Extra features (will be dropped): {extra}")
                
                # Reorder to match expected
                X_last = X_last[expected_features]
        
        X_scaled = self.scaler.transform(X_last)
        
        # Entry prediction (ensemble or single)
        if self.model_type == "ensemble":
            proba = self._ensemble_predict_proba(X_scaled)[0]
            prediction = 1 if proba[1] > 0.5 else 0
        else:
            prediction = self.model.predict(X_scaled)[0]
            proba = self.model.predict_proba(X_scaled)[0]
        
        confidence = max(proba) * 100
        
        # Exit timing prediction
        if self.exit_predictor is not None:
            try:
                exit_day_pred = self.exit_predictor.predict(X_scaled)[0]
                exit_probs = self.exit_predictor.predict_proba(X_scaled)[0]
                
                # Map to actual days
                day_map = {0: 1, 1: 2, 2: 3, 3: 5}
                best_exit_day = day_map.get(exit_day_pred, 2)  # Default to day 2
                exit_confidence = max(exit_probs) * 100
            except:
                # Fallback if prediction fails
                best_exit_day = 2
                exit_confidence = 50.0
        else:
            # No exit predictor trained
            best_exit_day = 2
            exit_confidence = 50.0
        
        # Estimate returns for each exit day (with safety checks)
        current_price = df_clean['Close'].iloc[-1]
        
        # Use historical patterns to estimate
        avg_returns = {}
        for day, col in [(1, 'next_day_return'), (2, 'day2_return'), 
                         (3, 'day3_return'), (5, 'day5_return')]:
            if col in df_clean.columns:
                avg_returns[day] = df_clean[col].mean() if not df_clean[col].isna().all() else 0.0
            else:
                avg_returns[day] = 0.0
        
        peak_estimate = df_clean['peak_return_5d'].mean() if 'peak_return_5d' in df_clean.columns and not df_clean['peak_return_5d'].isna().all() else 1.0
        
        # Get current market conditions - with safety checks
        current_volatility = df_clean['volatility_regime'].iloc[-1] if 'volatility_regime' in df_clean.columns else 'normal'
        current_trend = df_clean['trend_regime'].iloc[-1] if 'trend_regime' in df_clean.columns else 'sideways'
        expected_movement = df_clean['avg_abs_change'].iloc[-1] if 'avg_abs_change' in df_clean.columns else 0.5
        
        # Calculate position size
        position_size = self._calculate_position_size(
            confidence, current_volatility, current_trend
        )
        
        # Trading decision
        should_trade = (
            confidence >= self.min_confidence and
            expected_movement >= self.min_movement and
            current_volatility != 'high'
        )
        
        result = {
            # Entry
            'prediction': 'UP' if prediction == 1 else 'DOWN',
            'confidence': confidence,
            'up_probability': proba[1] * 100,
            'down_probability': proba[0] * 100,
            'position_size': position_size if should_trade else 0,
            'should_trade': should_trade,
            
            # Exit timing (NEW)
            'best_exit_day': best_exit_day,
            'exit_confidence': exit_confidence,
            'estimated_returns_by_day': avg_returns,
            'peak_return_estimate': peak_estimate,
            
            # Price targets (NEW) - Using consistent structure
            'current_price': current_price,
            'price_targets': {
                'day1': current_price * (1 + avg_returns.get(1, 0)/100),
                'day2': current_price * (1 + avg_returns.get(2, 0)/100),
                'day3': current_price * (1 + avg_returns.get(3, 0)/100),
                'day5': current_price * (1 + avg_returns.get(5, 0)/100),
                'peak': current_price * (1 + peak_estimate/100)
            },
            
            # Market conditions
            'volatility_regime': current_volatility,
            'trend_regime': current_trend,
            'expected_movement': expected_movement,
            'risk_level': self._assess_risk_level(confidence, current_volatility)
        }
        
        return result
    
    def _calculate_position_size(self, confidence, volatility_regime, trend_regime):
        """Calculate position size based on confidence and market conditions"""
        if confidence < 55:
            base_size = 0.0
        elif confidence < 60:
            base_size = 0.25
        elif confidence < 70:
            base_size = 0.50
        elif confidence < 80:
            base_size = 0.75
        else:
            base_size = 1.0
        
        # Adjust for volatility
        if volatility_regime == 'high':
            base_size *= 0.5
        elif volatility_regime == 'low':
            base_size *= 1.0
        
        # Small boost for trending markets
        if trend_regime in ['bull', 'bear']:
            base_size *= 1.1
        
        return min(base_size, 1.0)
    
    def _assess_risk_level(self, confidence, volatility_regime):
        """Assess overall risk level"""
        if confidence < 60 or volatility_regime == 'high':
            return 'HIGH'
        elif confidence < 70 or volatility_regime == 'normal':
            return 'MEDIUM'
        else:
            return 'LOW'
    
    def save_model(self, filename="pattern_model.pkl"):
        """Save trained model with version info"""
        model_data = {
            'version': '2.0',  # Model version for compatibility check
            'models' if self.model_type == 'ensemble' else 'model': self.models if self.model_type == 'ensemble' else self.model,
            'model_weights': self.model_weights,
            'exit_predictor': self.exit_predictor,
            'scaler': self.scaler,
            'feature_importance': self.feature_importance,
            'training_metrics': self.training_metrics,
            'model_type': self.model_type,
            'min_confidence': self.min_confidence,
            'min_movement': self.min_movement,
            'feature_names': list(self.scaler.feature_names_in_) if hasattr(self.scaler, 'feature_names_in_') else None
        }
        
        with open(filename, 'wb') as f:
            pickle.dump(model_data, f)
        print(f"Model saved to {filename}")
    
    def load_model(self, filename="pattern_model.pkl"):
        """Load trained model with compatibility check"""
        with open(filename, 'rb') as f:
            data = pickle.load(f)
            
            # Version check
            version = data.get('version', '1.0')
            if version != '2.0':
                print(f"⚠️  Warning: Model version {version} (current: 2.0)")
                print("   Model may be incompatible. Consider retraining.")
            
            self.model_type = data.get('model_type', 'random_forest')
            
            if self.model_type == 'ensemble':
                self.models = data['models']
                self.model_weights = data.get('model_weights', {'rf': 0.5, 'gb': 0.3, 'lr': 0.2})
            else:
                self.model = data['model']
            
            self.exit_predictor = data.get('exit_predictor')
            self.scaler = data['scaler']
            self.feature_importance = data.get('feature_importance')
            self.training_metrics = data.get('training_metrics', {})
            self.min_confidence = data.get('min_confidence', 55)
            self.min_movement = data.get('min_movement', 0.5)
        
        print(f"Model loaded from {filename}")


# Example usage
if __name__ == "__main__":
    from stock_data_harvest import StockDataHarvester
    
    # Get data
    harvester = StockDataHarvester("AAPL")
    all_data = harvester.harvest_all_data(period="2y")
    spy_data = harvester.get_spy_data(period="2y")
    df = harvester.add_technical_features(all_data['daily'], spy_data)
    
    # Train with ensemble
    analyzer = PatternAnalyzer(
        model_type="ensemble",
        min_confidence=55,
        min_movement=0.5
    )
    analyzer.train(df)
    
    # Predict with exit timing
    prediction = analyzer.predict_next_day(df)
    
    print("\n" + "="*70)
    print("ENTRY & EXIT PREDICTION")
    print("="*70)
    print(f"\n📊 ENTRY:")
    print(f"   Direction: {prediction['prediction']}")
    print(f"   Confidence: {prediction['confidence']:.1f}%")
    print(f"   Should Trade: {'YES' if prediction['should_trade'] else 'NO'}")
    
    print(f"\n🎯 EXIT TIMING:")
    print(f"   Best Exit Day: Day {prediction['best_exit_day']}")
    print(f"   Exit Confidence: {prediction['exit_confidence']:.1f}%")
    
    print(f"\n💰 PRICE TARGETS:")
    print(f"   Current: ${prediction['current_price']:.2f}")
    print(f"   Day 1: ${prediction['target_price_day1']:.2f} ({prediction['estimated_returns_by_day'][1]:+.1f}%)")
    print(f"   Day 2: ${prediction['target_price_day2']:.2f} ({prediction['estimated_returns_by_day'][2]:+.1f}%)")
    print(f"   Day 3: ${prediction['target_price_day3']:.2f} ({prediction['estimated_returns_by_day'][3]:+.1f}%)")
    print(f"   Day 5: ${prediction['target_price_day5']:.2f} ({prediction['estimated_returns_by_day'][5]:+.1f}%)")
    print(f"   Peak Est: ${prediction['peak_price_estimate']:.2f} ({prediction['peak_return_estimate']:+.1f}%)")
