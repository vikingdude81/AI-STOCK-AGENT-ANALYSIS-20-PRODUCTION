
#!/usr/bin/env python3
"""
FinRS Portfolio Visualizer
Generates visual charts for positions showing:
- Price history (last 2 weeks)
- Entry/exit levels (stop loss, profit target)
- Current price position
- Bar chart summary of portfolio
"""

import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import json
import os

try:
    import matplotlib
    matplotlib.use('Agg')  # Non-interactive backend for Replit
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False
    print("⚠️  matplotlib not installed. Run: pip install matplotlib")


class FinRSVisualizer:
    """Generate charts for portfolio positions"""
    
    def __init__(self, portfolio_file='finrs_portfolio.json', output_dir='portfolio_charts'):
        self.portfolio_file = portfolio_file
        self.output_dir = output_dir
        
        # Create output directory
        os.makedirs(output_dir, exist_ok=True)
        
        # Load portfolio
        with open(portfolio_file, 'r') as f:
            self.portfolio = json.load(f)
    
    def generate_position_chart(self, ticker, position):
        """Generate price chart with entry/exit levels for a single position"""
        if not MATPLOTLIB_AVAILABLE:
            return None
        
        try:
            # Get 2 weeks of price data
            stock = yf.Ticker(ticker)
            hist = stock.history(period='14d', interval='1h')
            
            if hist.empty:
                print(f"   ⚠️  No data for {ticker}")
                return None
            
            # Create figure
            fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8), 
                                           gridspec_kw={'height_ratios': [3, 1]})
            
            # Plot 1: Price chart with levels
            ax1.plot(hist.index, hist['Close'], linewidth=2, color='#2E86AB', label='Price')
            
            # Entry price
            entry_price = position['entry_price']
            ax1.axhline(y=entry_price, color='blue', linestyle='--', linewidth=2, 
                       label=f'Entry: ${entry_price:.2f}', alpha=0.7)
            
            # Stop loss
            stop_loss = position['stop_loss']
            ax1.axhline(y=stop_loss, color='red', linestyle='--', linewidth=2,
                       label=f'Stop Loss: ${stop_loss:.2f}', alpha=0.7)
            ax1.fill_between(hist.index, stop_loss, hist['Close'].min() * 0.95,
                           color='red', alpha=0.1)
            
            # Profit target
            profit_target = position['profit_target']
            ax1.axhline(y=profit_target, color='green', linestyle='--', linewidth=2,
                       label=f'Target: ${profit_target:.2f}', alpha=0.7)
            ax1.fill_between(hist.index, profit_target, hist['Close'].max() * 1.05,
                           color='green', alpha=0.1)
            
            # Current price marker
            current_price = hist['Close'].iloc[-1]
            ax1.scatter(hist.index[-1], current_price, s=200, color='orange', 
                       zorder=5, edgecolors='black', linewidth=2)
            
            # Calculate P&L
            pnl_pct = (current_price / entry_price - 1) * 100
            pnl_color = 'green' if pnl_pct > 0 else 'red'
            
            # Labels and formatting
            ax1.set_title(f'{ticker} - Position Analysis\n' + 
                         f'Current: ${current_price:.2f} ({pnl_pct:+.1f}%)',
                         fontsize=16, fontweight='bold', pad=20)
            ax1.set_ylabel('Price ($)', fontsize=12, fontweight='bold')
            ax1.legend(loc='upper left', fontsize=10, framealpha=0.9)
            ax1.grid(True, alpha=0.3, linestyle='--')
            ax1.xaxis.set_major_formatter(mdates.DateFormatter('%m/%d %H:%M'))
            plt.setp(ax1.xaxis.get_majorticklabels(), rotation=45)
            
            # Plot 2: Volume
            colors = ['green' if hist['Close'].iloc[i] >= hist['Open'].iloc[i] 
                     else 'red' for i in range(len(hist))]
            ax2.bar(hist.index, hist['Volume'], color=colors, alpha=0.6)
            ax2.set_ylabel('Volume', fontsize=10, fontweight='bold')
            ax2.set_xlabel('Time', fontsize=10, fontweight='bold')
            ax2.grid(True, alpha=0.3, linestyle='--')
            ax2.xaxis.set_major_formatter(mdates.DateFormatter('%m/%d'))
            plt.setp(ax2.xaxis.get_majorticklabels(), rotation=45)
            
            # Add position info text box
            shares = position['shares']
            position_value = shares * current_price
            cost_basis = shares * entry_price
            unrealized_pnl = position_value - cost_basis
            entry_date = datetime.fromisoformat(position['entry_date'])
            holding_days = (datetime.now() - entry_date).days
            
            info_text = (
                f"Shares: {shares:,}\n"
                f"Entry: ${entry_price:.2f}\n"
                f"Current: ${current_price:.2f}\n"
                f"Position Value: ${position_value:,.2f}\n"
                f"Unrealized P&L: ${unrealized_pnl:,.2f} ({pnl_pct:+.1f}%)\n"
                f"Holding: {holding_days} days\n"
                f"Stop: ${stop_loss:.2f} ({((current_price-stop_loss)/current_price*100):.1f}% away)\n"
                f"Target: ${profit_target:.2f} ({((profit_target-current_price)/current_price*100):.1f}% away)"
            )
            
            ax1.text(0.98, 0.02, info_text, transform=ax1.transAxes,
                    fontsize=9, verticalalignment='bottom', horizontalalignment='right',
                    bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))
            
            plt.tight_layout()
            
            # Save chart
            output_file = os.path.join(self.output_dir, f'{ticker}_position.png')
            plt.savefig(output_file, dpi=150, bbox_inches='tight')
            plt.close()
            
            return output_file
            
        except Exception as e:
            print(f"   ❌ Error generating chart for {ticker}: {e}")
            return None
    
    def generate_portfolio_summary_chart(self):
        """Generate bar chart summary of portfolio allocation"""
        if not MATPLOTLIB_AVAILABLE:
            return None
        
        try:
            positions = self.portfolio['positions']
            
            if not positions:
                print("   ℹ️  No positions to chart")
                return None
            
            # Get current prices and calculate values
            tickers = []
            values = []
            pnls = []
            colors = []
            
            for ticker, pos in positions.items():
                try:
                    stock = yf.Ticker(ticker)
                    hist = stock.history(period='1d')
                    if hist.empty:
                        continue
                    
                    current_price = hist['Close'].iloc[-1]
                    shares = pos['shares']
                    entry_price = pos['entry_price']
                    
                    position_value = shares * current_price
                    cost_basis = shares * entry_price
                    pnl = position_value - cost_basis
                    pnl_pct = (current_price / entry_price - 1) * 100
                    
                    tickers.append(ticker)
                    values.append(position_value)
                    pnls.append(pnl_pct)
                    colors.append('green' if pnl_pct > 0 else 'red')
                except:
                    continue
            
            if not tickers:
                return None
            
            # Create figure
            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
            
            # Chart 1: Position Values (Bar Chart)
            bars1 = ax1.bar(tickers, values, color=colors, alpha=0.7, edgecolor='black')
            ax1.set_title('Portfolio Allocation by Position Value', fontsize=14, fontweight='bold')
            ax1.set_ylabel('Position Value ($)', fontsize=12, fontweight='bold')
            ax1.set_xlabel('Ticker', fontsize=12, fontweight='bold')
            ax1.grid(True, alpha=0.3, linestyle='--', axis='y')
            
            # Add value labels on bars
            for i, (bar, val) in enumerate(zip(bars1, values)):
                height = bar.get_height()
                ax1.text(bar.get_x() + bar.get_width()/2., height,
                        f'${val:,.0f}', ha='center', va='bottom', fontsize=9)
            
            # Chart 2: P&L Percentages (Bar Chart)
            bars2 = ax2.bar(tickers, pnls, color=colors, alpha=0.7, edgecolor='black')
            ax2.axhline(y=0, color='black', linestyle='-', linewidth=1)
            ax2.set_title('Position Performance (P&L %)', fontsize=14, fontweight='bold')
            ax2.set_ylabel('P&L (%)', fontsize=12, fontweight='bold')
            ax2.set_xlabel('Ticker', fontsize=12, fontweight='bold')
            ax2.grid(True, alpha=0.3, linestyle='--', axis='y')
            
            # Add percentage labels on bars
            for i, (bar, pnl) in enumerate(zip(bars2, pnls)):
                height = bar.get_height()
                va = 'bottom' if height > 0 else 'top'
                ax2.text(bar.get_x() + bar.get_width()/2., height,
                        f'{pnl:+.1f}%', ha='center', va=va, fontsize=9)
            
            # Add portfolio summary text
            total_value = self.portfolio['total_value']
            cash = self.portfolio['cash']
            positions_value = sum(values)
            total_pnl = total_value - 100000  # Assuming initial capital
            
            # Try to get initial cash from manager, fallback to 1000
            try:
                from finrs_portfolio_manager import FinRSPortfolioManager
                manager = FinRSPortfolioManager(initial_cash=1000)
                initial_cash = manager.initial_cash
            except:
                initial_cash = 1000
            
            total_pnl = total_value - initial_cash
            pnl_pct = (total_pnl / initial_cash * 100) if initial_cash > 0 else 0
            
            summary_text = (
                f"Starting Capital: ${initial_cash:,.2f}\n"
                f"Portfolio Total: ${total_value:,.2f}\n"
                f"Positions: ${positions_value:,.2f} ({positions_value/total_value*100:.1f}%)\n"
                f"Cash: ${cash:,.2f} ({cash/total_value*100:.1f}%)\n"
                f"Total P&L: ${total_pnl:,.2f} ({pnl_pct:+.2f}%)"
            )
            
            fig.text(0.5, 0.02, summary_text, ha='center', fontsize=10,
                    bbox=dict(boxstyle='round', facecolor='lightblue', alpha=0.8))
            
            plt.tight_layout(rect=[0, 0.08, 1, 1])
            
            # Save chart
            output_file = os.path.join(self.output_dir, 'portfolio_summary.png')
            plt.savefig(output_file, dpi=150, bbox_inches='tight')
            plt.close()
            
            return output_file
            
        except Exception as e:
            print(f"   ❌ Error generating portfolio summary: {e}")
            return None
    
    def generate_all_charts(self):
        """Generate all visualization charts"""
        print(f"\n{'='*60}")
        print(">>> GENERATING PORTFOLIO VISUALIZATIONS <<<")
        print('='*60)
        
        if not MATPLOTLIB_AVAILABLE:
            print("\n❌ matplotlib not installed!")
            print("   Install with: pip install matplotlib")
            return
        
        positions = self.portfolio['positions']
        
        if not positions:
            print("\n📊 No positions to visualize")
            return
        
        print(f"\n📊 Generating charts for {len(positions)} position(s)...")
        
        # Generate individual position charts
        chart_files = []
        for ticker, position in positions.items():
            print(f"\n📈 Creating chart for {ticker}...")
            chart_file = self.generate_position_chart(ticker, position)
            if chart_file:
                chart_files.append(chart_file)
                print(f"   ✅ Saved: {chart_file}")
        
        # Generate portfolio summary
        print(f"\n📊 Creating portfolio summary chart...")
        summary_file = self.generate_portfolio_summary_chart()
        if summary_file:
            chart_files.append(summary_file)
            print(f"   ✅ Saved: {summary_file}")
        
        print(f"\n{'='*60}")
        print(f"✅ Generated {len(chart_files)} chart(s) in '{self.output_dir}/' directory")
        print('='*60)
        
        return chart_files


def main():
    """Main entry point"""
    visualizer = FinRSVisualizer()
    visualizer.generate_all_charts()


if __name__ == "__main__":
    main()
