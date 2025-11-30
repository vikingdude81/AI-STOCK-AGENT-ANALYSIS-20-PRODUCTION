
import yfinance as yf
import pandas as pd
import numpy as np
import json
from datetime import datetime, timedelta
import os
from pathlib import Path

# ==============================================================================
# FinRS Portfolio Manager - Risk-Sensitive Trading System
# Based on: Liu et al. (arXiv:2511.12599)
# 
# Features:
# 1. Portfolio Tracking (positions, P&L, trade history)
# 2. Risk-Sensitive Position Sizing (volatility, correlation, exposure)
# 3. Automated Exit Management (stops, targets, time-based)
# 4. Multi-Timescale Learning (daily/weekly/monthly rewards)
# ==============================================================================

class FinRSPortfolioManager:
    """
    Complete portfolio management system implementing FinRS methodology.
    Manages positions, sizing, exits, and performance tracking.
    """
    
    def __init__(self, initial_cash=1000, portfolio_file='finrs_portfolio.json',
                 trade_history_file='finrs_trade_history.json',
                 performance_file='finrs_performance.json',
                 cash_per_stock=250):
        """
        Initialize portfolio manager.
        
        Args:
            initial_cash: Starting capital (can be auto-scaled)
            portfolio_file: Path to save portfolio state
            trade_history_file: Path to save trade history
            performance_file: Path to save performance metrics
            cash_per_stock: Target cash allocation per stock found (default: $250)
        """
        self.initial_cash = initial_cash
        self.cash_per_stock = cash_per_stock
        self.portfolio_file = portfolio_file
        self.trade_history_file = trade_history_file
        self.performance_file = performance_file
        
        # Load or initialize portfolio state
        self.portfolio = self._load_portfolio()
        self.trade_history = self._load_trade_history()
        self.performance = self._load_performance()
        
        # Risk management parameters
        self.config = {
            'max_position_pct': 0.30,        # Max 30% per position (increased for concentrated portfolio)
            'max_total_exposure': 1.0,       # Max 100% deployed
            'volatility_target': 0.70,       # 70% annualized vol target (increased for high-vol growth stocks)
            'max_correlation': 0.7,          # Avoid highly correlated positions
            'trailing_stop_atr': 2.0,        # 2x ATR trailing stop
            'profit_target_pct': 0.20,       # 20% profit target
            'max_holding_days': 90,          # Max 90-day holding period
            'max_drawdown_position': 0.15,   # Exit if position down 15%
            'rebalance_threshold': 0.05,     # Rebalance if position drifts 5%
        }
    
    def _load_portfolio(self):
        """Load portfolio state from disk or create new"""
        if os.path.exists(self.portfolio_file):
            with open(self.portfolio_file, 'r') as f:
                return json.load(f)
        else:
            return {
                'cash': self.initial_cash,
                'positions': {},  # ticker: {shares, entry_price, entry_date, stop_loss, profit_target}
                'total_value': self.initial_cash,
                'last_updated': datetime.now().isoformat(),
            }
    
    def _load_trade_history(self):
        """Load trade history from disk or create new"""
        if os.path.exists(self.trade_history_file):
            with open(self.trade_history_file, 'r') as f:
                return json.load(f)
        else:
            return []
    
    def _load_performance(self):
        """Load performance metrics from disk or create new"""
        if os.path.exists(self.performance_file):
            with open(self.performance_file, 'r') as f:
                return json.load(f)
        else:
            return {
                'daily_returns': [],
                'weekly_returns': [],
                'monthly_returns': [],
                'sharpe_ratio': 0,
                'max_drawdown': 0,
                'win_rate': 0,
                'total_trades': 0,
            }
    
    def _save_state(self):
        """Save all state to disk"""
        with open(self.portfolio_file, 'w') as f:
            json.dump(self.portfolio, f, indent=2)
        
        with open(self.trade_history_file, 'w') as f:
            json.dump(self.trade_history, f, indent=2)
        
        with open(self.performance_file, 'w') as f:
            json.dump(self.performance, f, indent=2)
    
    def get_current_prices(self):
        """Get current prices for all positions"""
        if not self.portfolio['positions']:
            return {}
        
        tickers = list(self.portfolio['positions'].keys())
        prices = {}
        
        for ticker in tickers:
            try:
                stock = yf.Ticker(ticker)
                hist = stock.history(period='1d')
                if not hist.empty:
                    prices[ticker] = hist['Close'].iloc[-1]
            except:
                # Use entry price as fallback
                prices[ticker] = self.portfolio['positions'][ticker]['entry_price']
        
        return prices
    
    def update_portfolio_value(self):
        """Update total portfolio value"""
        current_prices = self.get_current_prices()
        
        # Calculate position values
        position_value = 0
        for ticker, position in self.portfolio['positions'].items():
            if ticker in current_prices:
                position_value += position['shares'] * current_prices[ticker]
        
        self.portfolio['total_value'] = self.portfolio['cash'] + position_value
        self.portfolio['last_updated'] = datetime.now().isoformat()
        
        return self.portfolio['total_value']
    
    def calculate_position_volatility(self, ticker, days=30):
        """Calculate annualized volatility for a stock"""
        try:
            stock = yf.Ticker(ticker)
            hist = stock.history(period=f'{days}d')
            
            if len(hist) < 10:
                return 0.30  # Default high volatility if insufficient data
            
            returns = hist['Close'].pct_change().dropna()
            volatility = returns.std() * np.sqrt(252)  # Annualized
            
            return volatility
        except:
            return 0.30
    
    def calculate_correlation(self, ticker1, ticker2, days=60):
        """Calculate correlation between two stocks"""
        try:
            data = yf.download([ticker1, ticker2], period=f'{days}d', progress=False)['Close']
            
            if data.empty or len(data) < 20:
                return 0
            
            returns = data.pct_change().dropna()
            corr = returns[ticker1].corr(returns[ticker2])
            
            return corr if not pd.isna(corr) else 0
        except:
            return 0
    
    def calculate_position_size(self, ticker, current_price, signal_strength=1.0):
        """
        Calculate risk-sensitive position size.
        
        Factors considered:
        - Account exposure (how much is already deployed)
        - Stock volatility (high vol = smaller size)
        - Correlation with existing positions
        - Signal strength from agents
        
        Returns: Number of shares to buy
        """
        print(f"\n{'─'*60}")
        print(f"📊 RISK-SENSITIVE POSITION SIZING ANALYSIS: {ticker}")
        print('─'*60)
        
        # 1. Calculate available capital
        total_value = self.update_portfolio_value()
        available_cash = self.portfolio['cash']
        
        # 2. Calculate current exposure
        position_value = total_value - available_cash
        current_exposure = position_value / total_value if total_value > 0 else 0
        
        print(f"\n💰 Portfolio State:")
        print(f"   Total Value: ${total_value:,.2f}")
        print(f"   Available Cash: ${available_cash:,.2f} ({available_cash/total_value:.1%})")
        print(f"   Current Exposure: ${position_value:,.2f} ({current_exposure:.1%})")
        print(f"   Max Allowed Exposure: {self.config['max_total_exposure']:.1%}")
        
        if current_exposure >= self.config['max_total_exposure']:
            print(f"\n❌ POSITION SIZING BLOCKED:")
            print(f"   Reason: Maximum portfolio exposure reached")
            print(f"   Current: {current_exposure:.1%} >= Max: {self.config['max_total_exposure']:.1%}")
            return 0
        
        # 3. Calculate base position size (% of portfolio)
        base_size_pct = self.config['max_position_pct']
        print(f"\n📐 Base Position Size: {base_size_pct:.1%} of portfolio")
        
        # 4. Adjust for volatility
        volatility = self.calculate_position_volatility(ticker)
        vol_adjustment = self.config['volatility_target'] / volatility if volatility > 0 else 1.0
        vol_adjustment = min(vol_adjustment, 2.0)  # Cap at 2x
        
        print(f"\n📉 Volatility Analysis:")
        print(f"   30-Day Annualized Vol: {volatility:.1%}")
        print(f"   Target Volatility: {self.config['volatility_target']:.1%}")
        
        if volatility > self.config['volatility_target'] * 1.5:
            print(f"   ⚠️  HIGH VOLATILITY - Reducing position size")
            print(f"   Volatility Adjustment: {vol_adjustment:.2f}x (size reduced)")
        elif volatility < self.config['volatility_target'] * 0.7:
            print(f"   ✅ LOW VOLATILITY - Increasing position size")
            print(f"   Volatility Adjustment: {vol_adjustment:.2f}x (size increased)")
        else:
            print(f"   ✓ Normal volatility range")
            print(f"   Volatility Adjustment: {vol_adjustment:.2f}x")
        
        # 5. Adjust for correlation with existing positions
        correlation_penalty = 1.0
        correlation_details = []
        
        print(f"\n🔗 Correlation Analysis:")
        if not self.portfolio['positions']:
            print(f"   No existing positions - no correlation penalty")
        else:
            for existing_ticker in self.portfolio['positions'].keys():
                corr = self.calculate_correlation(ticker, existing_ticker)
                correlation_details.append((existing_ticker, corr))
                
                if abs(corr) > self.config['max_correlation']:
                    print(f"   ⚠️  High correlation with {existing_ticker}: {corr:+.2f}")
                    print(f"      Applying 50% size reduction to avoid concentration")
                    correlation_penalty *= 0.5
                else:
                    print(f"   ✓ {existing_ticker}: {corr:+.2f} (acceptable)")
            
            if correlation_penalty < 1.0:
                print(f"   Total Correlation Penalty: {correlation_penalty:.2f}x")
            else:
                print(f"   ✅ No correlation penalty applied")
        
        # 6. Adjust for signal strength
        signal_adjustment = min(signal_strength, 1.5)  # Cap at 1.5x
        
        print(f"\n🎯 Signal Strength Analysis:")
        print(f"   Agent Signal Strength: {signal_strength:.2f}")
        
        if signal_strength >= 1.2:
            print(f"   ✅ STRONG SIGNAL - Increasing position size")
            print(f"   Signal Adjustment: {signal_adjustment:.2f}x")
        elif signal_strength >= 0.8:
            print(f"   ✓ Moderate signal strength")
            print(f"   Signal Adjustment: {signal_adjustment:.2f}x")
        else:
            print(f"   ⚠️  WEAK SIGNAL - Reducing position size")
            print(f"   Signal Adjustment: {signal_adjustment:.2f}x")
        
        # 7. Final position size
        final_size_pct = base_size_pct * vol_adjustment * correlation_penalty * signal_adjustment
        final_size_pct = min(final_size_pct, self.config['max_position_pct'])
        
        # 8. Calculate shares (fractional shares supported)
        position_value = total_value * final_size_pct
        shares = position_value / current_price
        total_cost = shares * current_price
        
        # Round to 4 decimal places for fractional shares
        shares = round(shares, 4)
        total_cost = round(total_cost, 2)
        
        print(f"\n💡 FINAL POSITION SIZING CALCULATION:")
        print(f"   Base Size:        {base_size_pct:.1%}")
        print(f"   × Vol Adj:        {vol_adjustment:.2f}x")
        print(f"   × Corr Penalty:   {correlation_penalty:.2f}x")
        print(f"   × Signal:         {signal_adjustment:.2f}x")
        print(f"   ─────────────────────────")
        print(f"   = Final Size:     {final_size_pct:.1%}")
        print(f"")
        print(f"   Position Value:   ${position_value:,.2f}")
        print(f"   Price per Share:  ${current_price:.2f}")
        print(f"   Shares to Buy:    {shares} (fractional)")
        print(f"   Total Cost:       ${total_cost:,.2f}")
        print(f"   Remaining Cash:   ${available_cash - total_cost:,.2f}")
        print('─'*60)
        
        return shares
    
    def calculate_stop_loss(self, ticker, entry_price):
        """Calculate trailing stop loss using ATR"""
        print(f"\n🛡️ STOP-LOSS CALCULATION:")
        
        try:
            stock = yf.Ticker(ticker)
            hist = stock.history(period='30d')
            
            if len(hist) < 14:
                # Fallback: 10% stop
                fallback_stop = entry_price * 0.90
                print(f"   ⚠️  Insufficient data (< 14 days)")
                print(f"   Using fallback: -10% stop at ${fallback_stop:.2f}")
                return fallback_stop
            
            # Calculate ATR (Average True Range)
            high = hist['High']
            low = hist['Low']
            close = hist['Close']
            
            tr1 = high - low
            tr2 = abs(high - close.shift())
            tr3 = abs(low - close.shift())
            
            tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
            atr = tr.rolling(14).mean().iloc[-1]
            
            print(f"   14-Day ATR: ${atr:.2f}")
            print(f"   ATR Multiplier: {self.config['trailing_stop_atr']}x")
            
            # Stop = Entry - (ATR * multiplier)
            atr_stop = entry_price - (atr * self.config['trailing_stop_atr'])
            print(f"   ATR-Based Stop: ${atr_stop:.2f} ({(atr_stop/entry_price - 1)*100:.1f}%)")
            
            # Ensure stop is not more than 15% below entry
            min_stop = entry_price * 0.85
            stop_loss = max(atr_stop, min_stop)
            
            if stop_loss != atr_stop:
                print(f"   ⚠️  ATR stop too wide, using -15% floor")
                print(f"   Final Stop: ${stop_loss:.2f} ({(stop_loss/entry_price - 1)*100:.1f}%)")
            else:
                print(f"   ✅ Final Stop: ${stop_loss:.2f} ({(stop_loss/entry_price - 1)*100:.1f}%)")
            
            return stop_loss
        except Exception as e:
            fallback_stop = entry_price * 0.90
            print(f"   ❌ Error calculating ATR: {e}")
            print(f"   Using fallback: -10% stop at ${fallback_stop:.2f}")
            return fallback_stop
    
    def execute_buy(self, ticker, signal_strength=1.0, reason="Agent Signal"):
        """
        Execute buy order with risk-sensitive sizing.
        
        Args:
            ticker: Stock ticker
            signal_strength: Strength of buy signal (0-1.5)
            reason: Reason for buying
        
        Returns: True if successful, False otherwise
        """
        print(f"\n{'='*60}")
        print(f">>> EXECUTING BUY: {ticker} <<<")
        print('='*60)
        
        # Get current price
        try:
            stock = yf.Ticker(ticker)
            hist = stock.history(period='1d')
            if hist.empty:
                print(f" [!] Could not fetch price for {ticker}")
                return False
            current_price = hist['Close'].iloc[-1]
        except Exception as e:
            print(f" [!] Error fetching price: {e}")
            return False
        
        # Check if already have position
        if ticker in self.portfolio['positions']:
            print(f" [!] Already have position in {ticker}")
            return False
        
        # Calculate position size
        shares = self.calculate_position_size(ticker, current_price, signal_strength)
        
        if shares < 0.0001:  # Minimum fractional share
            print(f" [!] Position size too small - skipping")
            return False
        
        # Calculate costs
        total_cost = shares * current_price
        
        if total_cost > self.portfolio['cash']:
            # Reduce shares to fit available cash
            shares = self.portfolio['cash'] / current_price
            shares = round(shares, 4)
            total_cost = shares * current_price
            print(f" [!] Insufficient cash - reducing to {shares} shares")
        
        if shares < 0.0001:
            print(f" [!] Insufficient cash for minimum fractional share")
            return False
        
        # Calculate stop loss and profit target
        stop_loss = self.calculate_stop_loss(ticker, current_price)
        profit_target = current_price * (1 + self.config['profit_target_pct'])
        
        # Execute trade
        self.portfolio['cash'] -= total_cost
        self.portfolio['positions'][ticker] = {
            'shares': shares,
            'entry_price': current_price,
            'entry_date': datetime.now().isoformat(),
            'stop_loss': stop_loss,
            'profit_target': profit_target,
            'entry_reason': reason,
        }
        
        # Record trade
        trade = {
            'ticker': ticker,
            'action': 'BUY',
            'shares': shares,
            'price': current_price,
            'total_cost': total_cost,
            'date': datetime.now().isoformat(),
            'reason': reason,
            'stop_loss': stop_loss,
            'profit_target': profit_target,
        }
        self.trade_history.append(trade)
        
        # Update portfolio value
        self.update_portfolio_value()
        
        # Save state
        self._save_state()
        
        print(f" [+] BUY EXECUTED:")
        print(f"     {shares} shares @ ${current_price:.2f} = ${total_cost:.2f}")
        print(f"     Stop Loss: ${stop_loss:.2f} ({(stop_loss/current_price - 1)*100:.1f}%)")
        print(f"     Profit Target: ${profit_target:.2f} (+{self.config['profit_target_pct']*100:.0f}%)")
        print(f"     Remaining Cash: ${self.portfolio['cash']:.2f}")
        print(f"     Portfolio Value: ${self.portfolio['total_value']:.2f}")
        
        return True
    
    def execute_sell(self, ticker, reason="Manual"):
        """
        Execute sell order for a position.
        
        Args:
            ticker: Stock ticker
            reason: Reason for selling
        
        Returns: True if successful, False otherwise
        """
        if ticker not in self.portfolio['positions']:
            print(f" [!] No position in {ticker}")
            return False
        
        position = self.portfolio['positions'][ticker]
        
        # Get current price
        try:
            stock = yf.Ticker(ticker)
            hist = stock.history(period='1d')
            if hist.empty:
                print(f" [!] Could not fetch price for {ticker}")
                return False
            current_price = hist['Close'].iloc[-1]
        except Exception as e:
            print(f" [!] Error fetching price: {e}")
            return False
        
        # Calculate P&L
        shares = position['shares']
        entry_price = position['entry_price']
        total_proceeds = shares * current_price
        total_cost = shares * entry_price
        pnl = total_proceeds - total_cost
        pnl_pct = (current_price / entry_price - 1) * 100
        
        # Execute trade
        self.portfolio['cash'] += total_proceeds
        del self.portfolio['positions'][ticker]
        
        # Record trade
        trade = {
            'ticker': ticker,
            'action': 'SELL',
            'shares': shares,
            'price': current_price,
            'total_proceeds': total_proceeds,
            'pnl': pnl,
            'pnl_pct': pnl_pct,
            'date': datetime.now().isoformat(),
            'reason': reason,
            'holding_period': (datetime.now() - datetime.fromisoformat(position['entry_date'])).days,
        }
        self.trade_history.append(trade)
        
        # Update performance metrics
        self.performance['total_trades'] += 1
        if pnl > 0:
            wins = sum(1 for t in self.trade_history if t.get('pnl', 0) > 0)
            self.performance['win_rate'] = wins / self.performance['total_trades']
        
        # Update portfolio value
        self.update_portfolio_value()
        
        # Save state
        self._save_state()
        
        print(f"\n [+] SELL EXECUTED: {ticker}")
        print(f"     {shares} shares @ ${current_price:.2f} = ${total_proceeds:.2f}")
        print(f"     Entry: ${entry_price:.2f} | Exit: ${current_price:.2f}")
        print(f"     P&L: ${pnl:.2f} ({pnl_pct:+.1f}%)")
        print(f"     Reason: {reason}")
        print(f"     New Cash: ${self.portfolio['cash']:.2f}")
        print(f"     Portfolio Value: ${self.portfolio['total_value']:.2f}")
        
        return True
    
    def check_exits(self):
        """
        Check all positions for exit conditions:
        1. Trailing stop hit
        2. Profit target hit
        3. Max holding period
        4. Max drawdown
        """
        print(f"\n{'='*60}")
        print(">>> RISK MANAGEMENT: EXIT CONDITION ANALYSIS <<<")
        print('='*60)
        
        if not self.portfolio['positions']:
            print("\n✅ No open positions to monitor")
            return
        
        current_prices = self.get_current_prices()
        exits = []
        
        for ticker, position in self.portfolio['positions'].items():
            if ticker not in current_prices:
                continue
            
            current_price = current_prices[ticker]
            entry_price = position['entry_price']
            stop_loss = position['stop_loss']
            profit_target = position['profit_target']
            entry_date = datetime.fromisoformat(position['entry_date'])
            holding_days = (datetime.now() - entry_date).days
            shares = position['shares']
            
            current_value = shares * current_price
            cost_basis = shares * entry_price
            unrealized_pnl = current_value - cost_basis
            current_return = (current_price / entry_price - 1) * 100
            
            # Calculate distances to exit levels
            stop_distance = (current_price - stop_loss) / current_price * 100
            target_distance = (profit_target - current_price) / current_price * 100
            days_remaining = self.config['max_holding_days'] - holding_days
            
            print(f"\n{'─'*60}")
            print(f"📊 POSITION ANALYSIS: {ticker}")
            print('─'*60)
            print(f"\n💼 Position Details:")
            print(f"   Entry Price:      ${entry_price:.2f}")
            print(f"   Current Price:    ${current_price:.2f}")
            print(f"   Shares:           {shares}")
            print(f"   Position Value:   ${current_value:,.2f}")
            print(f"   Unrealized P&L:   ${unrealized_pnl:,.2f} ({current_return:+.1f}%)")
            print(f"   Holding Period:   {holding_days} days")
            
            print(f"\n🎯 Exit Triggers:")
            
            # Check stop loss
            if current_price <= stop_loss:
                print(f"   ❌ STOP LOSS HIT!")
                print(f"      Current: ${current_price:.2f} <= Stop: ${stop_loss:.2f}")
                exit_reason = f"Stop Loss Hit (${current_price:.2f} <= ${stop_loss:.2f})"
            elif stop_distance < 5:
                print(f"   ⚠️  NEAR STOP: {stop_distance:.1f}% away (${stop_loss:.2f})")
            else:
                print(f"   ✅ Stop Loss:     ${stop_loss:.2f} ({stop_distance:.1f}% away)")
            
            # Check profit target
            if current_price >= profit_target:
                print(f"   ✅ PROFIT TARGET HIT!")
                print(f"      Current: ${current_price:.2f} >= Target: ${profit_target:.2f}")
                exit_reason = f"Profit Target Hit (${current_price:.2f} >= ${profit_target:.2f})"
            elif target_distance < 5:
                print(f"   🎯 NEAR TARGET: {target_distance:.1f}% away (${profit_target:.2f})")
            else:
                print(f"   ○  Profit Target: ${profit_target:.2f} ({target_distance:+.1f}% away)")
            
            # Check holding period
            if holding_days >= self.config['max_holding_days']:
                print(f"   ⏰ MAX HOLDING PERIOD REACHED!")
                print(f"      Held: {holding_days} days >= Max: {self.config['max_holding_days']} days")
                exit_reason = f"Max Holding Period ({holding_days} days)"
            elif days_remaining <= 7:
                print(f"   ⚠️  EXPIRING SOON: {days_remaining} days remaining")
            else:
                print(f"   ○  Time Remaining: {days_remaining} days")
            
            # Check max drawdown
            if current_return <= -self.config['max_drawdown_position'] * 100:
                print(f"   ❌ MAX DRAWDOWN TRIGGERED!")
                print(f"      Return: {current_return:.1f}% <= Max: {-self.config['max_drawdown_position']*100:.1f}%")
                exit_reason = f"Max Drawdown ({current_return:.1f}%)"
            elif current_return < -10:
                print(f"   ⚠️  SIGNIFICANT LOSS: {current_return:.1f}%")
            else:
                print(f"   ○  Drawdown Check: {current_return:+.1f}% (OK)")
            
            # Performance status
            print(f"\n📈 Performance Status:")
            if current_return > 10:
                print(f"   🚀 STRONG GAINS: {current_return:+.1f}%")
            elif current_return > 0:
                print(f"   ✅ PROFITABLE: {current_return:+.1f}%")
            elif current_return > -5:
                print(f"   ⚠️  SLIGHT LOSS: {current_return:.1f}%")
            else:
                print(f"   ❌ UNDERWATER: {current_return:.1f}%")
            
            if 'exit_reason' in locals() and exit_reason:
                print(f"\n🔔 EXIT DECISION: {exit_reason}")
                exits.append((ticker, exit_reason))
                del exit_reason
        
        # Execute exits
        if exits:
            print(f"\n{'='*60}")
            print(f"⚠️  EXECUTING {len(exits)} EXIT(S)")
            print('='*60)
            for ticker, reason in exits:
                self.execute_sell(ticker, reason=reason)
        else:
            print(f"\n{'='*60}")
            print("✅ ALL POSITIONS WITHIN RISK PARAMETERS")
            print('='*60)
    
    def auto_scale_portfolio(self, num_signals):
        """
        Automatically scale portfolio size based on number of buy signals.
        
        Args:
            num_signals: Number of buy signals detected
        
        Returns:
            Recommended portfolio size
        """
        if num_signals == 0:
            return self.initial_cash
        
        # Calculate recommended size: cash_per_stock * num_signals
        recommended_size = self.cash_per_stock * num_signals
        
        # Ensure minimum of initial_cash
        recommended_size = max(recommended_size, self.initial_cash)
        
        return recommended_size
    
    def process_buy_signals(self, signals_file='stock_analysis_*.json', auto_scale=True):
        """
        Process buy signals from agent pipeline.
        
        Args:
            signals_file: Glob pattern for signal files
            auto_scale: Automatically scale portfolio based on number of signals
        """
        from glob import glob
        
        print(f"\n{'='*60}")
        print(">>> PROCESSING BUY SIGNALS <<<")
        print('='*60)
        
        # Find latest signals file
        signal_files = sorted(glob(signals_file), reverse=True)
        
        if not signal_files:
            print(f" [!] No signal files found matching: {signals_file}")
            return
        
        latest_file = signal_files[0]
        print(f" [i] Reading signals from: {latest_file}")
        
        with open(latest_file, 'r') as f:
            signals = json.load(f)
        
        buy_signals = signals.get('buy_signals', [])
        
        if not buy_signals:
            print(" [i] No buy signals in latest analysis")
            return
        
        print(f" [i] Found {len(buy_signals)} buy signal(s)")
        
        # Auto-scale portfolio if enabled and this is a new portfolio
        if auto_scale and not self.portfolio['positions']:
            recommended_size = self.auto_scale_portfolio(len(buy_signals))
            
            if recommended_size > self.portfolio['cash']:
                print(f"\n💡 PORTFOLIO AUTO-SCALING:")
                print(f"   Current Size: ${self.portfolio['cash']:,.2f}")
                print(f"   Signals Found: {len(buy_signals)} stocks")
                print(f"   Recommended Size: ${recommended_size:,.2f} (${self.cash_per_stock}/stock)")
                print(f"   Scaling portfolio to: ${recommended_size:,.2f}")
                
                # Update cash and initial_cash
                self.portfolio['cash'] = recommended_size
                self.portfolio['total_value'] = recommended_size
                self.initial_cash = recommended_size
                self._save_state()
        
        for signal in buy_signals:
            ticker = signal['ticker']
            technical_score = signal.get('technical_score', 1.0)
            
            # Convert technical score to signal strength (0-1.5)
            signal_strength = min(technical_score / 3.0, 1.0)
            
            reason = f"Agent Score: {technical_score}/3"
            
            self.execute_buy(ticker, signal_strength=signal_strength, reason=reason)
    
    def update_performance_metrics(self):
        """Calculate and update performance metrics"""
        if not self.trade_history:
            return
        
        # Calculate returns
        daily_returns = []
        for trade in self.trade_history:
            if trade['action'] == 'SELL' and 'pnl_pct' in trade:
                daily_returns.append(trade['pnl_pct'] / 100)
        
        if daily_returns:
            # Sharpe Ratio (assuming risk-free rate = 0)
            returns_mean = np.mean(daily_returns)
            returns_std = np.std(daily_returns)
            sharpe = (returns_mean / returns_std) * np.sqrt(252) if returns_std > 0 else 0
            
            self.performance['sharpe_ratio'] = sharpe
            self.performance['daily_returns'] = daily_returns[-30:]  # Keep last 30
        
        # Max Drawdown
        equity_curve = [self.initial_cash]
        for trade in self.trade_history:
            if trade['action'] == 'SELL':
                equity_curve.append(equity_curve[-1] + trade.get('pnl', 0))
        
        if len(equity_curve) > 1:
            peak = equity_curve[0]
            max_dd = 0
            for value in equity_curve:
                if value > peak:
                    peak = value
                dd = (value - peak) / peak if peak > 0 else 0
                if dd < max_dd:
                    max_dd = dd
            
            self.performance['max_drawdown'] = abs(max_dd)
        
        self._save_state()
    
    def print_portfolio_status(self):
        """Print current portfolio status"""
        self.update_portfolio_value()
        
        print(f"\n{'='*60}")
        print(">>> FINRS PORTFOLIO STATUS <<<")
        print('='*60)
        
        total_pnl = self.portfolio['total_value'] - self.initial_cash
        total_pnl_pct = (self.portfolio['total_value']/self.initial_cash - 1)*100 if self.initial_cash > 0 else 0
        
        print(f"\n💰 ACCOUNT SUMMARY:")
        print(f"   Starting Capital: ${self.initial_cash:,.2f}")
        print(f"   Total Value: ${self.portfolio['total_value']:,.2f}")
        print(f"   Cash: ${self.portfolio['cash']:,.2f} ({self.portfolio['cash']/self.portfolio['total_value']*100:.1f}%)")
        print(f"   Positions Value: ${self.portfolio['total_value'] - self.portfolio['cash']:,.2f} ({(self.portfolio['total_value'] - self.portfolio['cash'])/self.portfolio['total_value']*100:.1f}%)")
        print(f"   Total P&L: ${total_pnl:,.2f} ({total_pnl_pct:+.1f}%)")
        
        if self.portfolio['positions']:
            print(f"\n📊 OPEN POSITIONS ({len(self.portfolio['positions'])}):")
            
            current_prices = self.get_current_prices()
            
            for ticker, pos in self.portfolio['positions'].items():
                current_price = current_prices.get(ticker, pos['entry_price'])
                entry_price = pos['entry_price']
                shares = pos['shares']
                
                position_value = shares * current_price
                cost_basis = shares * entry_price
                pnl = position_value - cost_basis
                pnl_pct = (current_price / entry_price - 1) * 100
                
                holding_days = (datetime.now() - datetime.fromisoformat(pos['entry_date'])).days
                
                print(f"\n   {ticker}: {shares:.4f} shares @ ${current_price:.2f}")
                print(f"   Entry: ${entry_price:.2f} | Current: ${current_price:.2f}")
                print(f"   Value: ${position_value:,.2f} | P&L: ${pnl:,.2f} ({pnl_pct:+.1f}%)")
                print(f"   Stop: ${pos['stop_loss']:.2f} | Target: ${pos['profit_target']:.2f}")
                print(f"   Held: {holding_days} days")
        else:
            print(f"\n📊 No open positions")
        
        if self.trade_history:
            print(f"\n📈 PERFORMANCE METRICS:")
            print(f"   Total Trades: {self.performance['total_trades']}")
            print(f"   Win Rate: {self.performance['win_rate']*100:.1f}%")
            print(f"   Sharpe Ratio: {self.performance['sharpe_ratio']:.2f}")
            print(f"   Max Drawdown: {self.performance['max_drawdown']*100:.1f}%")
        
        print('='*60)
    
    def run_daily_workflow(self):
        """
        Main daily workflow:
        1. Check exits on existing positions
        2. Process new buy signals
        3. Update performance metrics
        4. Print status
        5. Generate visualizations
        """
        print(f"\n{'#'*60}")
        print(f"### FinRS Portfolio Manager - Daily Workflow ###")
        print(f"### {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ###")
        print('#'*60)
        
        # Step 1: Check exits
        self.check_exits()
        
        # Step 2: Process buy signals
        self.process_buy_signals()
        
        # Step 3: Update metrics
        self.update_performance_metrics()
        
        # Step 4: Print status
        self.print_portfolio_status()
        
        # Step 5: Generate visualizations
        try:
            from finrs_visualizer import FinRSVisualizer
            visualizer = FinRSVisualizer(
                portfolio_file=self.portfolio_file,
                output_dir='portfolio_charts'
            )
            visualizer.generate_all_charts()
        except ImportError:
            print("\n⚠️  Visualizer not available - run standalone with: python finrs_visualizer.py")
        except Exception as e:
            print(f"\n⚠️  Visualization error: {e}")
        
        print(f"\n✅ Daily workflow complete!")


def main():
    """Main entry point for FinRS Portfolio Manager"""
    
    # Initialize manager with dynamic scaling
    # Base: $1000, but will scale at $500 per stock found
    manager = FinRSPortfolioManager(
        initial_cash=1000,      # Minimum starting capital
        cash_per_stock=500      # Target allocation per stock (increased for better sizing)
    )
    
    # Run daily workflow (auto-scaling enabled by default)
    manager.run_daily_workflow()


if __name__ == "__main__":
    main()
