"""
PORTFOLIO MANAGER - Trade multiple stocks like a quant fund
This is what separates retail from professional quants
"""
import pandas as pd
import numpy as np
from datetime import datetime
import json
import os

class PortfolioManager:
    def __init__(self, initial_capital=10000, max_positions=5, max_position_size=0.25):
        """
        Manage a portfolio of multiple stocks
        
        Args:
            initial_capital: Starting capital (must be > 0)
            max_positions: Maximum number of simultaneous positions
            max_position_size: Max % of capital per position (0.25 = 25%)
        """
        if initial_capital <= 0:
            raise ValueError(f"initial_capital must be > 0, got {initial_capital}")
        if max_positions <= 0:
            raise ValueError(f"max_positions must be > 0, got {max_positions}")
        if not 0 < max_position_size <= 1:
            raise ValueError(f"max_position_size must be between 0 and 1, got {max_position_size}")
        
        self.initial_capital = initial_capital
        self.current_capital = initial_capital
        self.max_positions = max_positions
        self.max_position_size = max_position_size
        
        self.positions = {}  # Currently held positions
        self.trade_history = []
        self.daily_values = []
        
    def rank_opportunities(self, predictions_dict):
        """
        Rank all stock predictions by quality
        This is what quants do - they don't trade everything, they pick the best
        
        Args:
            predictions_dict: Dict of {ticker: prediction_dict}
        
        Returns:
            Ranked list of opportunities
        """
        opportunities = []
        
        for ticker, pred in predictions_dict.items():
            if pred['should_trade']:
                # Calculate opportunity score
                # Score = confidence * expected_return * (1 / risk_level)
                risk_multiplier = {'LOW': 1.2, 'MEDIUM': 1.0, 'HIGH': 0.7}[pred['risk_level']]
                
                score = (
                    pred['confidence'] / 100 *
                    abs(pred['expected_move']) *
                    risk_multiplier *
                    pred['position_size']
                )
                
                opportunities.append({
                    'ticker': ticker,
                    'score': score,
                    'prediction': pred
                })
        
        # Sort by score (best first)
        opportunities.sort(key=lambda x: x['score'], reverse=True)
        
        return opportunities
    
    def select_trades(self, opportunities):
        """
        Select which trades to execute based on capital and position limits
        
        Returns:
            List of selected trades
        """
        selected = []
        available_capital = self.current_capital
        
        # Don't use all capital - keep 20% as reserve
        available_capital *= 0.8
        
        for opp in opportunities:
            # Check if we have room for more positions
            if len(selected) + len(self.positions) >= self.max_positions:
                break
            
            pred = opp['prediction']
            position_size = min(
                pred['position_size'],
                self.max_position_size
            )
            
            position_value = available_capital * position_size
            
            # Need at least $100 position
            if position_value >= 100:
                selected.append({
                    'ticker': opp['ticker'],
                    'prediction': pred,
                    'position_value': position_value,
                    'score': opp['score']
                })
                
                available_capital -= position_value
        
        return selected
    
    def generate_orders(self, selected_trades, current_prices):
        """
        Generate actual buy/sell orders with validation
        
        Args:
            selected_trades: List from select_trades()
            current_prices: Dict of {ticker: current_price}
        
        Returns:
            List of validated orders to execute
        """
        orders = []
        
        for trade in selected_trades:
            # Validate trade dict structure
            if not isinstance(trade, dict):
                print(f"⚠️  Invalid trade object, skipping")
                continue
            
            ticker = trade.get('ticker')
            pred = trade.get('prediction')
            position_value = trade.get('position_value')
            
            if not ticker or not pred or not position_value:
                print(f"⚠️  Incomplete trade data, skipping")
                continue
            
            if ticker not in current_prices:
                print(f"⚠️  No price data for {ticker}, skipping")
                continue
            
            price = current_prices[ticker]
            
            # Validate price
            if not isinstance(price, (int, float)) or price <= 0:
                print(f"⚠️  Invalid price for {ticker}: {price}, skipping")
                continue
            
            shares = int(position_value / price)
            
            if shares <= 0:
                continue
            
            prediction_direction = pred.get('prediction', 'UP')
            action = "BUY" if prediction_direction == 'UP' else "SHORT"
            
            orders.append({
                'ticker': ticker,
                'action': action,
                'shares': shares,
                'price': price,
                'value': shares * price,
                'confidence': pred.get('confidence', 50),
                'expected_return': pred.get('expected_move', 0)
            })
        
        return orders
    
    def execute_order(self, order, date=None):
        """
        Execute an order and update portfolio
        
        Args:
            order: Order dict from generate_orders()
            date: Trade date (default: today)
        """
        if date is None:
            date = datetime.now()
        
        ticker = order['ticker']
        action = order['action']
        shares = order['shares']
        price = order['price']
        value = order['value']
        
        # Record trade
        self.trade_history.append({
            'date': date,
            'ticker': ticker,
            'action': action,
            'shares': shares,
            'price': price,
            'value': value
        })
        
        # Update positions
        if action == "BUY":
            self.positions[ticker] = {
                'shares': shares,
                'entry_price': price,
                'entry_date': date,
                'side': 'long'
            }
            self.current_capital -= value
        
        elif action == "SHORT":
            self.positions[ticker] = {
                'shares': shares,
                'entry_price': price,
                'entry_date': date,
                'side': 'short'
            }
            # For short, we get cash but need to track obligation
            self.current_capital += value
        
        print(f"✓ Executed: {action} {shares} shares of {ticker} @ ${price:.2f}")
    
    def close_position(self, ticker, current_price, date=None):
        """
        Close an existing position
        
        Args:
            ticker: Stock ticker
            current_price: Current market price
            date: Close date (default: today)
        
        Returns:
            P&L for this trade
        """
        if ticker not in self.positions:
            print(f"⚠️  No position in {ticker}")
            return 0
        
        if date is None:
            date = datetime.now()
        
        pos = self.positions[ticker]
        shares = pos['shares']
        entry_price = pos['entry_price']
        side = pos['side']
        
        # Calculate P&L
        if side == 'long':
            pnl = shares * (current_price - entry_price)
            self.current_capital += shares * current_price
        else:  # short
            pnl = shares * (entry_price - current_price)
            self.current_capital -= shares * current_price
        
        # Record close
        self.trade_history.append({
            'date': date,
            'ticker': ticker,
            'action': 'CLOSE',
            'shares': shares,
            'price': current_price,
            'value': shares * current_price,
            'pnl': pnl
        })
        
        # Remove position
        del self.positions[ticker]
        
        print(f"✓ Closed {ticker}: P&L = ${pnl:+.2f}")
        
        return pnl
    
    def update_portfolio_value(self, current_prices, date=None):
        """
        Calculate total portfolio value
        
        Args:
            current_prices: Dict of {ticker: price}
            date: Valuation date
        """
        if date is None:
            date = datetime.now()
        
        position_value = 0
        
        for ticker, pos in self.positions.items():
            if ticker in current_prices:
                price = current_prices[ticker]
                shares = pos['shares']
                entry_price = pos['entry_price']
                
                if pos['side'] == 'long':
                    position_value += shares * price
                else:  # short
                    # For shorts, value is what we owe
                    position_value += shares * (2 * entry_price - price)
        
        total_value = self.current_capital + position_value
        
        self.daily_values.append({
            'date': date,
            'cash': self.current_capital,
            'positions_value': position_value,
            'total_value': total_value,
            'return': ((total_value - self.initial_capital) / self.initial_capital) * 100
        })
        
        return total_value
    
    def get_portfolio_summary(self):
        """Get current portfolio status"""
        if len(self.daily_values) == 0:
            total_value = self.current_capital
        else:
            total_value = self.daily_values[-1]['total_value']
        
        total_return = ((total_value - self.initial_capital) / self.initial_capital) * 100
        
        summary = {
            'initial_capital': self.initial_capital,
            'current_capital': self.current_capital,
            'total_value': total_value,
            'total_return': total_return,
            'num_positions': len(self.positions),
            'num_trades': len(self.trade_history),
            'positions': self.positions
        }
        
        return summary
    
    def print_portfolio_summary(self):
        """Print portfolio summary"""
        summary = self.get_portfolio_summary()
        
        print("\n" + "="*60)
        print("📊 PORTFOLIO SUMMARY")
        print("="*60)
        print(f"Initial Capital: ${summary['initial_capital']:,.2f}")
        print(f"Current Cash: ${summary['current_capital']:,.2f}")
        print(f"Total Value: ${summary['total_value']:,.2f}")
        print(f"Total Return: {summary['total_return']:+.2f}%")
        print(f"\nOpen Positions: {summary['num_positions']}")
        print(f"Total Trades: {summary['num_trades']}")
        
        if summary['positions']:
            print("\n📋 Current Positions:")
            for ticker, pos in summary['positions'].items():
                print(f"  {ticker}: {pos['side'].upper()} {pos['shares']} shares @ ${pos['entry_price']:.2f}")
        
        print("="*60)
    
    def save_portfolio(self, filename="portfolio_state.json"):
        """Save portfolio state"""
        state = {
            'current_capital': self.current_capital,
            'positions': {
                k: {
                    'shares': v['shares'],
                    'entry_price': v['entry_price'],
                    'entry_date': v['entry_date'].isoformat() if isinstance(v['entry_date'], datetime) else v['entry_date'],
                    'side': v['side']
                } for k, v in self.positions.items()
            },
            'trade_history': [
                {
                    'date': t['date'].isoformat() if isinstance(t['date'], datetime) else t['date'],
                    'ticker': t['ticker'],
                    'action': t['action'],
                    'shares': t['shares'],
                    'price': t['price'],
                    'value': t['value'],
                    'pnl': t.get('pnl', 0)
                } for t in self.trade_history
            ]
        }
        
        os.makedirs('data', exist_ok=True)
        with open(f'data/{filename}', 'w') as f:
            json.dump(state, f, indent=2)
        
        print(f"✓ Portfolio saved to data/{filename}")
    
    def load_portfolio(self, filename="portfolio_state.json"):
        """Load portfolio state"""
        try:
            with open(f'data/{filename}', 'r') as f:
                state = json.load(f)
            
            self.current_capital = state['current_capital']
            self.positions = {
                k: {
                    'shares': v['shares'],
                    'entry_price': v['entry_price'],
                    'entry_date': pd.to_datetime(v['entry_date']),
                    'side': v['side']
                } for k, v in state['positions'].items()
            }
            
            self.trade_history = [
                {
                    'date': pd.to_datetime(t['date']),
                    'ticker': t['ticker'],
                    'action': t['action'],
                    'shares': t['shares'],
                    'price': t['price'],
                    'value': t['value'],
                    'pnl': t.get('pnl', 0)
                } for t in state['trade_history']
            ]
            
            print(f"✓ Portfolio loaded from data/{filename}")
            
        except FileNotFoundError:
            print(f"No saved portfolio found. Starting fresh.")


# Example usage
if __name__ == "__main__":
    # Initialize portfolio
    portfolio = PortfolioManager(
        initial_capital=10000,
        max_positions=5,
        max_position_size=0.25
    )
    
    # Simulate predictions for multiple stocks
    predictions = {
        'AAPL': {
            'should_trade': True,
            'prediction': 'UP',
            'confidence': 68,
            'expected_move': 1.2,
            'position_size': 0.25,
            'risk_level': 'MEDIUM'
        },
        'MSFT': {
            'should_trade': True,
            'prediction': 'UP',
            'confidence': 72,
            'expected_move': 0.9,
            'position_size': 0.20,
            'risk_level': 'LOW'
        },
        'GOOGL': {
            'should_trade': False,
            'prediction': 'DOWN',
            'confidence': 52,
            'expected_move': 0.3,
            'position_size': 0,
            'risk_level': 'HIGH'
        }
    }
    
    # Rank opportunities
    opportunities = portfolio.rank_opportunities(predictions)
    print(f"\n{len(opportunities)} trading opportunities found")
    
    # Select best trades
    selected = portfolio.select_trades(opportunities)
    print(f"Selected {len(selected)} trades")
    
    # Generate orders
    current_prices = {'AAPL': 180, 'MSFT': 400, 'GOOGL': 140}
    orders = portfolio.generate_orders(selected, current_prices)
    
    print("\n📋 Orders to execute:")
    for order in orders:
        print(f"  {order['action']} {order['shares']} shares of {order['ticker']} @ ${order['price']:.2f}")
    
    # Execute orders
    for order in orders:
        portfolio.execute_order(order)
    
    # Update value
    portfolio.update_portfolio_value(current_prices)
    
    # Show summary
    portfolio.print_portfolio_summary()
    
    # Save state
    portfolio.save_portfolio()
