#!/usr/bin/env python3
"""
Backtesting Framework for AI Stock Agent Analysis
Tests historical performance of the 8-agent system
"""

import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from ai_stock_agent_analysis import (
    agent_alchemy_screen,
    agent_ricci_peers,
    agent_deltalag_signal,
    agent_magnet_confirmation,
    agent_mshgfn_timing,
    agent_dynamic_ml_vote,
    agent_finrs_risk
)
import json

# ==============================================================================
# BACKTESTING CONFIGURATION
# ==============================================================================
BACKTEST_CONFIG = {
    'start_date': '2024-01-01',
    'end_date': '2025-11-25',
    'initial_capital': 100000,
    'position_size': 0.10,  # 10% per position
    'max_positions': 5,
    'holding_period_days': 30,
    'rebalance_frequency': 'weekly',  # 'daily', 'weekly', 'monthly'
    'commission': 0.001,  # 0.1% per trade
}

# ==============================================================================
# BACKTESTING ENGINE
# ==============================================================================
class Backtester:
    def __init__(self, config=BACKTEST_CONFIG):
        self.config = config
        self.portfolio = {
            'cash': config['initial_capital'],
            'positions': {},
            'history': [],
            'trades': [],
        }
        self.performance = {
            'total_return': 0,
            'sharpe_ratio': 0,
            'max_drawdown': 0,
            'win_rate': 0,
            'total_trades': 0,
        }
    
    def run_backtest(self, universe):
        """Run backtest on a stock universe"""
        print(f"\n{'='*70}")
        print("AI Stock Agent Analysis - Backtesting Framework")
        print('='*70)
        print(f"Start Date: {self.config['start_date']}")
        print(f"End Date: {self.config['end_date']}")
        print(f"Initial Capital: ${self.config['initial_capital']:,.2f}")
        print(f"Universe: {len(universe)} stocks")
        print('='*70)
        
        # Generate trading dates
        start = pd.to_datetime(self.config['start_date'])
        end = pd.to_datetime(self.config['end_date'])
        
        if self.config['rebalance_frequency'] == 'daily':
            dates = pd.bdate_range(start, end)
        elif self.config['rebalance_frequency'] == 'weekly':
            dates = pd.bdate_range(start, end, freq='W-MON')
        else:  # monthly
            dates = pd.bdate_range(start, end, freq='MS')
        
        # Run analysis for each date
        for current_date in dates:
            self._analyze_and_rebalance(universe, current_date)
            self._update_portfolio_value(current_date)
        
        # Calculate final performance
        self._calculate_performance()
        self._print_results()
        
        return self.performance
    
    def _analyze_and_rebalance(self, universe, current_date):
        """Run agent analysis and rebalance portfolio on a specific date"""
        print(f"\n[{current_date.strftime('%Y-%m-%d')}] Running analysis...")
        
        try:
            # Close expired positions
            self._close_expired_positions(current_date)
            
            # Run screening with historical data
            candidates = self._run_historical_screening(universe, current_date)
            
            if not candidates:
                print("  No candidates passed screening")
                return
            
            # Get buy signals
            buy_signals = []
            for ticker in candidates[:20]:  # Limit to top 20 to save time
                score = self._evaluate_stock(ticker, current_date)
                if score >= 2:  # Same threshold as live system
                    buy_signals.append((ticker, score))
            
            # Execute trades
            if buy_signals:
                print(f"  Found {len(buy_signals)} buy signals")
                self._execute_trades(buy_signals, current_date)
            else:
                print("  No buy signals generated")
        
        except Exception as e:
            print(f"  Error during analysis: {e}")
    
    def _run_historical_screening(self, universe, date):
        """Run Alchemy screening with historical data"""
        candidates = []
        
        for ticker in universe:
            try:
                # Get historical fundamentals (simplified - use latest available)
                stock = yf.Ticker(ticker)
                info = stock.info
                
                mcap = info.get('marketCap', 0)
                if mcap > 0 and mcap < 100e9:
                    candidates.append(ticker)
            except:
                continue
        
        return candidates
    
    def _evaluate_stock(self, ticker, date):
        """Evaluate stock using agents (simplified for backtesting)"""
        score = 0
        
        try:
            # Download historical price data
            end_date = date
            start_date = date - timedelta(days=90)
            data = yf.download(ticker, start=start_date, end=end_date, progress=False)
            
            if len(data) < 20:
                return 0
            
            # Simplified technical scoring
            # 1. Momentum check (MS-HGFN style)
            if len(data) >= 60:
                short_ret = (data['Close'].iloc[-5:].pct_change().mean()) * 100
                mid_ret = (data['Close'].iloc[-20:].pct_change().mean()) * 100
                long_ret = (data['Close'].iloc[-60:].pct_change().mean()) * 100
                
                if short_ret > 2 and mid_ret > 5 and long_ret > 10:
                    score += 1
            
            # 2. Volume check
            if data['Volume'].iloc[-1] > data['Volume'].iloc[-20:].mean():
                score += 0.5
            
            # 3. ML-style momentum
            returns = data['Close'].pct_change().dropna()
            if len(returns) >= 5:
                recent_momentum = returns.iloc[-5:].mean()
                if recent_momentum > 0:
                    score += 0.5
            
        except Exception as e:
            pass
        
        return score
    
    def _execute_trades(self, signals, date):
        """Execute trades based on buy signals"""
        available_slots = self.config['max_positions'] - len(self.portfolio['positions'])
        
        if available_slots <= 0:
            return
        
        # Sort by score and take top N
        signals = sorted(signals, key=lambda x: x[1], reverse=True)
        
        for ticker, score in signals[:available_slots]:
            # Calculate position size
            position_value = self.portfolio['cash'] * self.config['position_size']
            
            if position_value < 100:  # Minimum position
                continue
            
            try:
                # Get entry price
                data = yf.download(ticker, start=date, end=date + timedelta(days=1), progress=False)
                if data.empty:
                    continue
                
                entry_price = data['Close'].iloc[0]
                shares = int(position_value / entry_price)
                
                if shares < 1:
                    continue
                
                # Execute buy
                cost = shares * entry_price
                commission = cost * self.config['commission']
                total_cost = cost + commission
                
                if total_cost > self.portfolio['cash']:
                    continue
                
                # Update portfolio
                self.portfolio['cash'] -= total_cost
                self.portfolio['positions'][ticker] = {
                    'shares': shares,
                    'entry_price': entry_price,
                    'entry_date': date,
                    'score': score,
                }
                
                # Record trade
                self.portfolio['trades'].append({
                    'date': date,
                    'ticker': ticker,
                    'action': 'BUY',
                    'shares': shares,
                    'price': entry_price,
                    'commission': commission,
                })
                
                print(f"  BUY {ticker}: {shares} shares @ ${entry_price:.2f} (Score: {score})")
            
            except Exception as e:
                print(f"  Failed to buy {ticker}: {e}")
    
    def _close_expired_positions(self, date):
        """Close positions that have reached holding period"""
        to_close = []
        
        for ticker, position in self.portfolio['positions'].items():
            days_held = (date - position['entry_date']).days
            if days_held >= self.config['holding_period_days']:
                to_close.append(ticker)
        
        for ticker in to_close:
            self._close_position(ticker, date, reason='HOLD_PERIOD')
    
    def _close_position(self, ticker, date, reason='MANUAL'):
        """Close a position"""
        if ticker not in self.portfolio['positions']:
            return
        
        position = self.portfolio['positions'][ticker]
        
        try:
            # Get exit price
            data = yf.download(ticker, start=date, end=date + timedelta(days=1), progress=False)
            if data.empty:
                return
            
            exit_price = data['Close'].iloc[0]
            shares = position['shares']
            
            # Calculate P&L
            proceeds = shares * exit_price
            commission = proceeds * self.config['commission']
            net_proceeds = proceeds - commission
            
            cost = shares * position['entry_price']
            pnl = net_proceeds - cost
            pnl_pct = (pnl / cost) * 100
            
            # Update portfolio
            self.portfolio['cash'] += net_proceeds
            del self.portfolio['positions'][ticker]
            
            # Record trade
            self.portfolio['trades'].append({
                'date': date,
                'ticker': ticker,
                'action': 'SELL',
                'shares': shares,
                'price': exit_price,
                'commission': commission,
                'pnl': pnl,
                'pnl_pct': pnl_pct,
                'reason': reason,
            })
            
            print(f"  SELL {ticker}: {shares} shares @ ${exit_price:.2f} (P&L: ${pnl:,.2f} / {pnl_pct:.1f}%)")
        
        except Exception as e:
            print(f"  Failed to close {ticker}: {e}")
    
    def _update_portfolio_value(self, date):
        """Update total portfolio value"""
        positions_value = 0
        
        for ticker, position in list(self.portfolio['positions'].items()):
            try:
                data = yf.download(ticker, start=date, end=date + timedelta(days=1), progress=False)
                if not data.empty:
                    current_price = data['Close'].iloc[0]
                    positions_value += position['shares'] * current_price
            except:
                pass
        
        total_value = self.portfolio['cash'] + positions_value
        
        self.portfolio['history'].append({
            'date': date,
            'cash': self.portfolio['cash'],
            'positions_value': positions_value,
            'total_value': total_value,
        })
    
    def _calculate_performance(self):
        """Calculate performance metrics"""
        if not self.portfolio['history']:
            return
        
        # Total return
        initial = self.config['initial_capital']
        final = self.portfolio['history'][-1]['total_value']
        total_return = ((final - initial) / initial) * 100
        
        # Sharpe ratio (simplified)
        values = [h['total_value'] for h in self.portfolio['history']]
        returns = pd.Series(values).pct_change().dropna()
        if len(returns) > 0 and returns.std() > 0:
            sharpe = (returns.mean() / returns.std()) * np.sqrt(252)
        else:
            sharpe = 0
        
        # Max drawdown
        peak = pd.Series(values).expanding().max()
        drawdown = (pd.Series(values) - peak) / peak
        max_dd = drawdown.min() * 100
        
        # Win rate
        closed_trades = [t for t in self.portfolio['trades'] if t['action'] == 'SELL']
        if closed_trades:
            wins = sum(1 for t in closed_trades if t.get('pnl', 0) > 0)
            win_rate = (wins / len(closed_trades)) * 100
        else:
            win_rate = 0
        
        self.performance = {
            'total_return': total_return,
            'sharpe_ratio': sharpe,
            'max_drawdown': max_dd,
            'win_rate': win_rate,
            'total_trades': len(closed_trades),
            'final_value': final,
        }
    
    def _print_results(self):
        """Print backtest results"""
        print(f"\n{'='*70}")
        print("BACKTEST RESULTS")
        print('='*70)
        print(f"Initial Capital:    ${self.config['initial_capital']:,.2f}")
        print(f"Final Value:        ${self.performance['final_value']:,.2f}")
        print(f"Total Return:       {self.performance['total_return']:.2f}%")
        print(f"Sharpe Ratio:       {self.performance['sharpe_ratio']:.2f}")
        print(f"Max Drawdown:       {self.performance['max_drawdown']:.2f}%")
        print(f"Win Rate:           {self.performance['win_rate']:.1f}%")
        print(f"Total Trades:       {self.performance['total_trades']}")
        print(f"Open Positions:     {len(self.portfolio['positions'])}")
        print('='*70)
    
    def save_results(self, filename='backtest_results.json'):
        """Save backtest results to file"""
        results = {
            'config': self.config,
            'performance': self.performance,
            'trades': self.portfolio['trades'],
            'portfolio_history': self.portfolio['history'],
        }
        
        # Convert dates to strings
        def convert_dates(obj):
            if isinstance(obj, dict):
                return {k: convert_dates(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [convert_dates(item) for item in obj]
            elif isinstance(obj, pd.Timestamp):
                return obj.strftime('%Y-%m-%d')
            else:
                return obj
        
        results = convert_dates(results)
        
        with open(filename, 'w') as f:
            json.dump(results, f, indent=2, default=str)
        
        print(f"\n[✓] Results saved to {filename}")


# ==============================================================================
# MAIN
# ==============================================================================
if __name__ == "__main__":
    from ai_stock_agent_analysis import get_growth_stocks
    
    # Get test universe
    universe = get_growth_stocks()[:30]  # Limit to 30 stocks for faster testing
    
    # Run backtest
    backtester = Backtester()
    results = backtester.run_backtest(universe)
    
    # Save results
    backtester.save_results()
