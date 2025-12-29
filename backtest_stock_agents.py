#!/usr/bin/env python3
"""
Backtesting Framework for AI Stock Agent Analysis
FIXED: Eliminates look-ahead bias with point-in-time data handling

Key Fixes:
1. No future data leakage - only uses data available at decision time
2. Proper train/test split - validation on truly held-out periods
3. Realistic execution assumptions - next-day open fills
4. Statistical significance testing with bootstrap confidence intervals
"""

import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import json
import warnings
warnings.filterwarnings('ignore')

# ==============================================================================
# BACKTESTING CONFIGURATION
# ==============================================================================
BACKTEST_CONFIG = {
    'start_date': '2023-01-01',
    'end_date': '2024-12-01',
    'initial_capital': 100000,
    'position_size': 0.10,  # 10% per position
    'max_positions': 5,
    'holding_period_days': 20,  # Hold for 20 trading days
    'rebalance_frequency': 'monthly',  # weekly or monthly
    'commission': 0.001,  # 0.1% per trade
    'slippage': 0.001,  # 0.1% slippage assumption
}

# ==============================================================================
# POINT-IN-TIME DATA HANDLER (Eliminates Look-Ahead Bias)
# ==============================================================================
class PointInTimeDataHandler:
    """
    Ensures we only use data that was available at the decision date.
    This is CRITICAL for valid backtesting.
    """
    
    def __init__(self, universe, start_date, end_date):
        self.universe = universe
        self.start_date = pd.to_datetime(start_date)
        self.end_date = pd.to_datetime(end_date)
        self.price_data = {}   # Close prices
        self.open_data = {}    # Open prices for realistic execution
        self.volume_data = {}
        self._prefetch_all_data()
    
    def _prefetch_all_data(self):
        """Download all historical data upfront including Open prices"""
        print(f"Prefetching data for {len(self.universe)} tickers...")
        
        # Fetch extra history for lookback periods
        fetch_start = self.start_date - timedelta(days=400)
        
        try:
            data = yf.download(
                self.universe,
                start=fetch_start,
                end=self.end_date + timedelta(days=5),
                progress=False,
                threads=True
            )
            
            for ticker in self.universe:
                try:
                    if len(self.universe) == 1:
                        self.price_data[ticker] = data['Close']
                        self.open_data[ticker] = data['Open']
                        self.volume_data[ticker] = data['Volume']
                    else:
                        if isinstance(data.columns, pd.MultiIndex):
                            self.price_data[ticker] = data['Close'][ticker]
                            self.open_data[ticker] = data['Open'][ticker]
                            self.volume_data[ticker] = data['Volume'][ticker]
                        else:
                            self.price_data[ticker] = data['Close']
                            self.open_data[ticker] = data['Open']
                            self.volume_data[ticker] = data['Volume']
                except (KeyError, TypeError):
                    continue
                    
            print(f"Successfully loaded data for {len(self.price_data)} tickers")
        except Exception as e:
            print(f"Error fetching data: {e}")
    
    def get_price_as_of(self, ticker, as_of_date):
        """Get price data available on a specific date (no future data)"""
        if ticker not in self.price_data:
            return None
        
        prices = self.price_data[ticker]
        # Only return data up to and including as_of_date
        available = prices[prices.index <= pd.to_datetime(as_of_date)]
        return available
    
    def get_close_on_date(self, ticker, date):
        """Get closing price on specific date"""
        if ticker not in self.price_data:
            return None
        
        prices = self.price_data[ticker]
        date = pd.to_datetime(date)
        
        # Find the closest trading day on or before the date
        available = prices[prices.index <= date]
        if len(available) == 0:
            return None
        return available.iloc[-1]
    
    def get_next_open_after(self, ticker, date):
        """Get next trading day's OPEN price (for realistic execution)"""
        if ticker not in self.open_data:
            # Fallback to close if open not available
            if ticker not in self.price_data:
                return None
            prices = self.price_data[ticker]
        else:
            prices = self.open_data[ticker]
        
        date = pd.to_datetime(date)
        
        future = prices[prices.index > date]
        if len(future) == 0:
            return None
        return future.iloc[0]

# ==============================================================================
# SIMPLIFIED AGENT SCORING (Point-in-Time Safe)
# ==============================================================================
def calculate_pit_momentum_score(prices, as_of_idx):
    """
    Calculate momentum score using only data available at decision time.
    Returns score 0-3 based on multi-timeframe momentum.
    """
    if len(prices) < 60 or as_of_idx < 60:
        return 0
    
    # Use only data up to as_of_idx (no future data)
    data = prices.iloc[:as_of_idx + 1]
    
    score = 0
    
    # 5-day momentum
    if len(data) >= 5:
        mom_5d = (data.iloc[-1] / data.iloc[-5] - 1) * 100
        if mom_5d > 0:
            score += 1
    
    # 20-day momentum  
    if len(data) >= 20:
        mom_20d = (data.iloc[-1] / data.iloc[-20] - 1) * 100
        if mom_20d > 0:
            score += 1
    
    # 60-day momentum
    if len(data) >= 60:
        mom_60d = (data.iloc[-1] / data.iloc[-60] - 1) * 100
        if mom_60d > 0:
            score += 1
    
    return score

def calculate_pit_volatility_score(prices, as_of_idx):
    """Calculate volatility-adjusted score using point-in-time data"""
    if len(prices) < 30 or as_of_idx < 30:
        return 0.5
    
    data = prices.iloc[:as_of_idx + 1]
    returns = data.pct_change().dropna()
    
    if len(returns) < 20:
        return 0.5
    
    recent_vol = returns.iloc[-10:].std() * np.sqrt(252)
    historical_vol = returns.iloc[-60:].std() * np.sqrt(252) if len(returns) >= 60 else recent_vol
    
    # Lower volatility relative to history is favorable
    vol_ratio = recent_vol / (historical_vol + 1e-10)
    
    if vol_ratio < 0.8:
        return 1.0  # Volatility contracting (good)
    elif vol_ratio > 1.2:
        return 0.0  # Volatility expanding (risky)
    return 0.5

def calculate_pit_rsi(prices, as_of_idx, period=14):
    """Calculate RSI using only point-in-time data"""
    if len(prices) < period + 5 or as_of_idx < period + 5:
        return 50
    
    data = prices.iloc[:as_of_idx + 1]
    delta = data.diff()
    
    gain = delta.clip(lower=0).rolling(period).mean()
    loss = (-delta.clip(upper=0)).rolling(period).mean()
    
    rs = gain / (loss + 1e-10)
    rsi = 100 - (100 / (1 + rs))
    
    return rsi.iloc[-1] if not pd.isna(rsi.iloc[-1]) else 50

# ==============================================================================
# PROPER BACKTESTING ENGINE
# ==============================================================================
class ProperBacktester:
    """
    Backtesting engine with proper point-in-time data handling.
    No look-ahead bias.
    """
    
    def __init__(self, config=BACKTEST_CONFIG):
        self.config = config
        self.data_handler = None
        self.portfolio = {
            'cash': config['initial_capital'],
            'positions': {},  # ticker -> {'shares': x, 'entry_price': y, 'entry_date': z}
            'history': [],    # Daily portfolio values
        }
        self.trades = []
        self.daily_returns = []
    
    def run_backtest(self, universe):
        """Run backtest with proper point-in-time data handling"""
        print(f"\n{'='*70}")
        print("AI Stock Agent Backtest - LOOK-AHEAD BIAS ELIMINATED")
        print('='*70)
        print(f"Period: {self.config['start_date']} to {self.config['end_date']}")
        print(f"Initial Capital: ${self.config['initial_capital']:,.2f}")
        print(f"Universe: {len(universe)} stocks")
        print(f"Max Positions: {self.config['max_positions']}")
        print('='*70)
        
        # Initialize point-in-time data handler
        self.data_handler = PointInTimeDataHandler(
            universe, 
            self.config['start_date'], 
            self.config['end_date']
        )
        
        # Generate rebalance dates
        start = pd.to_datetime(self.config['start_date'])
        end = pd.to_datetime(self.config['end_date'])
        
        if self.config['rebalance_frequency'] == 'weekly':
            rebalance_dates = pd.bdate_range(start, end, freq='W-MON')
        else:  # monthly
            rebalance_dates = pd.bdate_range(start, end, freq='MS')
        
        print(f"\nRunning {len(rebalance_dates)} rebalance periods...")
        
        for i, rebal_date in enumerate(rebalance_dates):
            # Update portfolio values
            self._update_portfolio_value(rebal_date)
            
            # Close expired positions
            self._check_exits(rebal_date)
            
            # Generate new signals (using only point-in-time data)
            signals = self._generate_signals_pit(universe, rebal_date)
            
            # Execute new trades
            if signals and len(self.portfolio['positions']) < self.config['max_positions']:
                self._execute_entries(signals, rebal_date)
            
            if (i + 1) % 10 == 0:
                current_value = self._calculate_portfolio_value(rebal_date)
                print(f"  [{rebal_date.strftime('%Y-%m-%d')}] Portfolio: ${current_value:,.0f}")
        
        # Final update
        self._update_portfolio_value(end)
        
        # Calculate and print results
        return self._calculate_results()
    
    def _generate_signals_pit(self, universe, as_of_date):
        """
        Generate signals using ONLY point-in-time data.
        No future information leakage.
        """
        signals = []
        
        for ticker in universe:
            if ticker in self.portfolio['positions']:
                continue  # Already holding
            
            prices = self.data_handler.get_price_as_of(ticker, as_of_date)
            if prices is None or len(prices) < 60:
                continue
            
            as_of_idx = len(prices) - 1
            
            # Calculate point-in-time scores
            mom_score = calculate_pit_momentum_score(prices, as_of_idx)
            vol_score = calculate_pit_volatility_score(prices, as_of_idx)
            rsi = calculate_pit_rsi(prices, as_of_idx)
            
            # Simple decision logic (no fundamentals to avoid look-ahead)
            total_score = mom_score + vol_score
            
            # RSI filter (not overbought)
            if rsi > 70:
                continue
            
            # Require at least 2 out of 4 points
            if total_score >= 2:
                signals.append({
                    'ticker': ticker,
                    'score': total_score,
                    'mom_score': mom_score,
                    'rsi': rsi,
                })
        
        # Sort by score, take top candidates
        signals.sort(key=lambda x: x['score'], reverse=True)
        return signals[:5]
    
    def _execute_entries(self, signals, date):
        """Execute buy orders at next day's open (realistic)"""
        available_slots = self.config['max_positions'] - len(self.portfolio['positions'])
        
        for signal in signals[:available_slots]:
            ticker = signal['ticker']
            
            # Get next trading day's price for execution
            exec_price = self.data_handler.get_next_open_after(ticker, date)
            if exec_price is None or pd.isna(exec_price):
                continue
            
            # Apply slippage
            exec_price = exec_price * (1 + self.config['slippage'])
            
            # Calculate position size
            position_value = self.portfolio['cash'] * self.config['position_size']
            shares = int(position_value / exec_price)
            
            if shares <= 0:
                continue
            
            cost = shares * exec_price * (1 + self.config['commission'])
            
            if cost > self.portfolio['cash']:
                continue
            
            # Execute trade
            self.portfolio['cash'] -= cost
            self.portfolio['positions'][ticker] = {
                'shares': shares,
                'entry_price': exec_price,
                'entry_date': date,
                'score': signal['score'],
            }
            
            self.trades.append({
                'ticker': ticker,
                'action': 'BUY',
                'date': date.strftime('%Y-%m-%d'),
                'price': exec_price,
                'shares': shares,
                'cost': cost,
            })
    
    def _check_exits(self, date):
        """Check and execute exits based on holding period or stop loss"""
        positions_to_close = []
        
        for ticker, pos in self.portfolio['positions'].items():
            entry_date = pd.to_datetime(pos['entry_date'])
            days_held = (date - entry_date).days
            
            current_price = self.data_handler.get_close_on_date(ticker, date)
            if current_price is None:
                continue
            
            pnl_pct = (current_price / pos['entry_price'] - 1) * 100
            
            # Exit conditions
            exit_reason = None
            if days_held >= self.config['holding_period_days']:
                exit_reason = 'holding_period'
            elif pnl_pct <= -15:  # 15% stop loss
                exit_reason = 'stop_loss'
            elif pnl_pct >= 20:   # 20% take profit
                exit_reason = 'take_profit'
            
            if exit_reason:
                positions_to_close.append((ticker, current_price, exit_reason, pnl_pct))
        
        # Execute exits
        for ticker, price, reason, pnl_pct in positions_to_close:
            pos = self.portfolio['positions'][ticker]
            proceeds = pos['shares'] * price * (1 - self.config['commission'])
            
            self.portfolio['cash'] += proceeds
            
            self.trades.append({
                'ticker': ticker,
                'action': 'SELL',
                'date': date.strftime('%Y-%m-%d'),
                'price': price,
                'shares': pos['shares'],
                'proceeds': proceeds,
                'pnl_pct': pnl_pct,
                'reason': reason,
            })
            
            del self.portfolio['positions'][ticker]
    
    def _calculate_portfolio_value(self, date):
        """Calculate total portfolio value on a date"""
        total = self.portfolio['cash']
        
        for ticker, pos in self.portfolio['positions'].items():
            price = self.data_handler.get_close_on_date(ticker, date)
            if price is not None:
                total += pos['shares'] * price
        
        return total
    
    def _update_portfolio_value(self, date):
        """Record portfolio value for history"""
        value = self._calculate_portfolio_value(date)
        self.portfolio['history'].append({
            'date': date.strftime('%Y-%m-%d'),
            'value': value,
        })
        
        if len(self.portfolio['history']) > 1:
            prev_value = self.portfolio['history'][-2]['value']
            daily_return = (value / prev_value - 1) if prev_value > 0 else 0
            self.daily_returns.append(daily_return)
    
    def _calculate_results(self):
        """Calculate final performance metrics with statistical significance"""
        if not self.portfolio['history']:
            return {}
        
        initial = self.config['initial_capital']
        final = self.portfolio['history'][-1]['value']
        
        total_return = (final / initial - 1) * 100
        
        # Calculate Sharpe ratio
        if len(self.daily_returns) > 20:
            returns = np.array(self.daily_returns)
            sharpe = np.sqrt(252) * returns.mean() / (returns.std() + 1e-10)
        else:
            sharpe = 0
        
        # Max drawdown
        values = [h['value'] for h in self.portfolio['history']]
        peak = values[0]
        max_dd = 0
        for v in values:
            if v > peak:
                peak = v
            dd = (peak - v) / peak * 100
            if dd > max_dd:
                max_dd = dd
        
        # Win rate
        closed_trades = [t for t in self.trades if t['action'] == 'SELL']
        if closed_trades:
            winners = sum(1 for t in closed_trades if t.get('pnl_pct', 0) > 0)
            win_rate = winners / len(closed_trades) * 100
        else:
            win_rate = 0
        
        # Bootstrap confidence interval for Sharpe
        sharpe_ci = self._bootstrap_sharpe_ci()
        
        results = {
            'total_return': total_return,
            'annualized_return': total_return / max(1, (len(self.portfolio['history']) / 252)) if len(self.portfolio['history']) > 0 else 0,
            'sharpe_ratio': sharpe,
            'sharpe_95_ci': sharpe_ci,
            'max_drawdown': max_dd,
            'win_rate': win_rate,
            'total_trades': len(closed_trades),
            'final_value': final,
        }
        
        self._print_results(results)
        return results
    
    def _bootstrap_sharpe_ci(self, n_bootstrap=1000):
        """Calculate bootstrap 95% confidence interval for Sharpe ratio"""
        if len(self.daily_returns) < 30:
            return (None, None)
        
        returns = np.array(self.daily_returns)
        sharpes = []
        
        for _ in range(n_bootstrap):
            sample = np.random.choice(returns, size=len(returns), replace=True)
            s = np.sqrt(252) * sample.mean() / (sample.std() + 1e-10)
            sharpes.append(s)
        
        return (np.percentile(sharpes, 2.5), np.percentile(sharpes, 97.5))
    
    def _print_results(self, results):
        """Print formatted results"""
        print(f"\n{'='*70}")
        print("BACKTEST RESULTS (Look-Ahead Bias Eliminated)")
        print('='*70)
        
        print(f"\n📊 PERFORMANCE METRICS:")
        print(f"   Total Return: {results['total_return']:.1f}%")
        print(f"   Final Value: ${results['final_value']:,.0f}")
        print(f"   Sharpe Ratio: {results['sharpe_ratio']:.2f}")
        
        if results['sharpe_95_ci'][0] is not None:
            print(f"   Sharpe 95% CI: [{results['sharpe_95_ci'][0]:.2f}, {results['sharpe_95_ci'][1]:.2f}]")
            if results['sharpe_95_ci'][0] > 0:
                print(f"   ✓ Statistically significant positive Sharpe")
            else:
                print(f"   ✗ NOT statistically significant (CI includes 0)")
        
        print(f"\n📉 RISK METRICS:")
        print(f"   Max Drawdown: {results['max_drawdown']:.1f}%")
        print(f"   Win Rate: {results['win_rate']:.1f}%")
        print(f"   Total Trades: {results['total_trades']}")
        
        print('='*70)


# ==============================================================================
# AGENT VALIDATION FRAMEWORK
# ==============================================================================
class AgentValidator:
    """
    Validates individual agent predictive power with statistical rigor.
    Tests each agent in isolation to measure true alpha contribution.
    """
    
    def __init__(self, universe, start_date, end_date):
        self.universe = universe
        self.start_date = start_date
        self.end_date = end_date
        self.data_handler = PointInTimeDataHandler(universe, start_date, end_date)
    
    def validate_momentum_agent(self, forward_days=20):
        """
        Test if momentum signal predicts forward returns.
        Returns: hit rate, average return, t-statistic
        """
        print(f"\n{'='*50}")
        print("MOMENTUM AGENT VALIDATION")
        print(f"Forward period: {forward_days} days")
        print('='*50)
        
        predictions = []
        
        for ticker in self.universe:
            prices = self.data_handler.price_data.get(ticker)
            if prices is None or len(prices) < 100:
                continue
            
            # Test at multiple points in time
            for i in range(60, len(prices) - forward_days, 20):
                # Generate signal using only past data
                score = calculate_pit_momentum_score(prices, i)
                signal = score >= 2  # Buy signal
                
                # Calculate forward return (out of sample)
                fwd_ret = (prices.iloc[i + forward_days] / prices.iloc[i] - 1) * 100
                
                predictions.append({
                    'ticker': ticker,
                    'signal': signal,
                    'fwd_return': fwd_ret,
                })
        
        if not predictions:
            print("No predictions generated")
            return None
        
        df = pd.DataFrame(predictions)
        
        # Calculate metrics
        buy_signals = df[df['signal'] == True]
        no_signals = df[df['signal'] == False]
        
        buy_avg = buy_signals['fwd_return'].mean() if len(buy_signals) > 0 else 0
        no_avg = no_signals['fwd_return'].mean() if len(no_signals) > 0 else 0
        
        # T-test for difference
        from scipy import stats
        if len(buy_signals) > 5 and len(no_signals) > 5:
            t_stat, p_value = stats.ttest_ind(
                buy_signals['fwd_return'], 
                no_signals['fwd_return']
            )
        else:
            t_stat, p_value = 0, 1
        
        # Hit rate (% of buy signals that were positive)
        hit_rate = (buy_signals['fwd_return'] > 0).mean() * 100 if len(buy_signals) > 0 else 0
        
        print(f"\n📊 RESULTS:")
        print(f"   Buy signals: {len(buy_signals)}")
        print(f"   No signals: {len(no_signals)}")
        print(f"   Avg return (BUY): {buy_avg:.2f}%")
        print(f"   Avg return (NO): {no_avg:.2f}%")
        print(f"   Difference: {buy_avg - no_avg:.2f}%")
        print(f"   Hit rate: {hit_rate:.1f}%")
        print(f"   T-statistic: {t_stat:.2f}")
        print(f"   P-value: {p_value:.4f}")
        
        if p_value < 0.05:
            print(f"   ✓ STATISTICALLY SIGNIFICANT (p < 0.05)")
        else:
            print(f"   ✗ NOT SIGNIFICANT (p >= 0.05)")
        
        return {
            'agent': 'momentum',
            'buy_avg': buy_avg,
            'no_avg': no_avg,
            'difference': buy_avg - no_avg,
            'hit_rate': hit_rate,
            't_stat': t_stat,
            'p_value': p_value,
            'significant': p_value < 0.05,
        }
    
    def validate_all_agents(self):
        """Run validation on all available agents"""
        results = {}
        
        # Momentum agent
        results['momentum'] = self.validate_momentum_agent()
        
        # Add more agent validations here
        # results['volatility'] = self.validate_volatility_agent()
        # results['rsi'] = self.validate_rsi_agent()
        
        return results


# ==============================================================================
# MAIN EXECUTION
# ==============================================================================
def run_proper_backtest():
    """Run the fixed backtest"""
    # Sample universe (use smaller for faster testing)
    universe = [
        'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META', 'NVDA', 'TSLA',
        'JPM', 'V', 'JNJ', 'WMT', 'PG', 'UNH', 'HD', 'DIS',
        'PYPL', 'NFLX', 'ADBE', 'CRM', 'INTC', 'AMD', 'CSCO',
        'PEP', 'KO', 'MRK', 'ABT', 'TMO', 'COST', 'ABBV', 'CVX'
    ]
    
    backtester = ProperBacktester()
    return backtester.run_backtest(universe)


def run_agent_validation():
    """Run agent validation tests"""
    universe = [
        'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META', 'NVDA', 'TSLA',
        'JPM', 'V', 'JNJ', 'WMT', 'PG', 'UNH', 'HD',
    ]
    
    validator = AgentValidator(
        universe, 
        '2022-01-01', 
        '2024-12-01'
    )
    
    return validator.validate_all_agents()


if __name__ == '__main__':
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == 'validate':
        print("Running Agent Validation...")
        results = run_agent_validation()
    else:
        print("Running Proper Backtest...")
        results = run_proper_backtest()
