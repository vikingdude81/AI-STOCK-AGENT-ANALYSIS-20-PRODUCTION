
#!/usr/bin/env python3
"""
Signal Tracker - Maintains history of buy signals and their outcomes
Bridges the gap between analysis and portfolio execution
"""

import json
import os
from datetime import datetime, timedelta
from glob import glob
from collections import defaultdict
import pandas as pd


class SignalTracker:
    """
    Tracks buy signals across multiple scans to:
    1. Remember what stocks had buy signals (even if they disappear)
    2. Monitor if we acted on them
    3. Track signal persistence (how long signals last)
    4. Analyze why signals disappeared
    """
    
    def __init__(self, signals_dir='.', portfolio_file='finrs_portfolio.json', 
                 tracker_file='signal_tracker.json', lookback_days=30):
        self.signals_dir = signals_dir
        self.portfolio_file = portfolio_file
        self.tracker_file = tracker_file
        self.lookback_days = lookback_days
        
        # Load or initialize tracker state
        self.tracker_state = self._load_tracker()
        
    def _load_tracker(self):
        """Load historical signal tracking data"""
        if os.path.exists(self.tracker_file):
            with open(self.tracker_file, 'r') as f:
                return json.load(f)
        return {
            'signals_history': [],  # All buy signals ever seen
            'signal_chains': {},    # Track signal persistence
            'execution_log': [],    # What we actually bought
            'missed_signals': [],   # Signals that disappeared before we bought
        }
    
    def _save_tracker(self):
        """Save tracker state"""
        with open(self.tracker_file, 'w') as f:
            json.dump(self.tracker_state, f, indent=2)
    
    def update_from_latest_scan(self):
        """Process the latest analysis file and update tracking"""
        # Find latest analysis file
        analysis_files = sorted(glob('stock_analysis_*.json'), reverse=True)
        if not analysis_files:
            print("No analysis files found")
            return
        
        latest_file = analysis_files[0]
        print(f"\n📊 Processing: {latest_file}")
        
        with open(latest_file, 'r') as f:
            data = json.load(f)
        
        timestamp = data['timestamp']
        buy_signals = data.get('buy_signals', [])
        
        # Get current portfolio positions
        current_positions = self._get_current_positions()
        
        # Process each buy signal
        for signal in buy_signals:
            ticker = signal['ticker']
            
            # Record this signal
            signal_record = {
                'ticker': ticker,
                'timestamp': timestamp,
                'technical_score': signal.get('technical_score', 0),
                'position_size': signal.get('position_size', 1.0),
                'file': latest_file,
                'executed': ticker in current_positions,
            }
            
            self.tracker_state['signals_history'].append(signal_record)
            
            # Track signal chains (persistence)
            if ticker not in self.tracker_state['signal_chains']:
                self.tracker_state['signal_chains'][ticker] = []
            
            self.tracker_state['signal_chains'][ticker].append({
                'timestamp': timestamp,
                'score': signal.get('technical_score', 0),
                'executed': ticker in current_positions,
            })
        
        # Check for disappeared signals (signals we had before but not now)
        self._check_disappeared_signals(buy_signals, timestamp)
        
        # Save updated state
        self._save_tracker()
        
        return {
            'new_signals': len(buy_signals),
            'total_tracked': len(self.tracker_state['signal_chains']),
            'executed': sum(1 for s in buy_signals if s['ticker'] in current_positions),
        }
    
    def _get_current_positions(self):
        """Get list of current portfolio positions"""
        if not os.path.exists(self.portfolio_file):
            return []
        
        with open(self.portfolio_file, 'r') as f:
            portfolio = json.load(f)
        
        return list(portfolio.get('positions', {}).keys())
    
    def _check_disappeared_signals(self, current_buy_signals, timestamp):
        """Identify signals that disappeared since last scan"""
        current_tickers = {s['ticker'] for s in current_buy_signals}
        current_positions = set(self._get_current_positions())
        
        # Look at recent signals (last 7 days)
        cutoff = datetime.fromisoformat(timestamp) - timedelta(days=7)
        
        recent_signals = defaultdict(list)
        for record in self.tracker_state['signals_history']:
            record_time = datetime.fromisoformat(record['timestamp'])
            if record_time >= cutoff:
                recent_signals[record['ticker']].append(record)
        
        # Find tickers that had signals recently but not now
        for ticker, history in recent_signals.items():
            if ticker not in current_tickers:
                # Signal disappeared
                if ticker not in current_positions:
                    # We didn't act on it - it's a missed signal
                    self.tracker_state['missed_signals'].append({
                        'ticker': ticker,
                        'first_seen': history[0]['timestamp'],
                        'last_seen': history[-1]['timestamp'],
                        'disappeared': timestamp,
                        'max_score': max(h['technical_score'] for h in history),
                        'signal_count': len(history),
                        'reason': 'signal_degraded',
                    })
                else:
                    # We bought it - good!
                    pass
    
    def generate_report(self):
        """Generate comprehensive signal tracking report"""
        print("\n" + "="*70)
        print("📈 SIGNAL TRACKING REPORT")
        print("="*70)
        
        # Current positions vs signals
        current_positions = self._get_current_positions()
        active_chains = {k: v for k, v in self.tracker_state['signal_chains'].items() 
                        if len(v) > 0}
        
        print(f"\n💼 Portfolio Status:")
        print(f"   Current Positions: {len(current_positions)}")
        print(f"   Tracked Signals: {len(active_chains)}")
        print(f"   Total Signal History: {len(self.tracker_state['signals_history'])} events")
        
        # Signal persistence analysis
        print(f"\n⏱️  Signal Persistence:")
        persistent_signals = {k: v for k, v in active_chains.items() if len(v) >= 3}
        if persistent_signals:
            print(f"   Strong Signals (3+ scans): {len(persistent_signals)}")
            for ticker, chain in sorted(persistent_signals.items(), 
                                       key=lambda x: len(x[1]), reverse=True)[:5]:
                print(f"      • {ticker}: {len(chain)} consecutive signals")
        
        # Missed opportunities
        recent_missed = [m for m in self.tracker_state['missed_signals'][-10:]]
        if recent_missed:
            print(f"\n⚠️  Recently Disappeared Signals:")
            for missed in recent_missed:
                print(f"   • {missed['ticker']}: Had {missed['signal_count']} signal(s), "
                      f"max score {missed['max_score']:.1f}/3")
                print(f"     First: {missed['first_seen'][:10]} → "
                      f"Disappeared: {missed['disappeared'][:10]}")
        
        # Execution analysis
        executed_signals = [s for s in self.tracker_state['signals_history'] if s['executed']]
        if executed_signals:
            execution_rate = len(set(s['ticker'] for s in executed_signals)) / len(active_chains) * 100
            print(f"\n✅ Execution Analysis:")
            print(f"   Signals Executed: {len(set(s['ticker'] for s in executed_signals))} "
                  f"({execution_rate:.1f}%)")
        
        # Signal quality (for persistent signals)
        print(f"\n🎯 Current Signal Quality:")
        for ticker in current_positions:
            if ticker in active_chains:
                chain = active_chains[ticker]
                print(f"   • {ticker}: Held position, signal strength over time:")
                recent = chain[-5:]  # Last 5 observations
                scores = [c['score'] for c in recent]
                print(f"     Scores: {' → '.join(f'{s:.1f}' for s in scores)}")
        
        print("="*70)
    
    def get_actionable_insights(self):
        """Generate actionable insights from tracking data"""
        insights = {
            'persistent_new_signals': [],
            'degrading_positions': [],
            'missed_opportunities': [],
        }
        
        current_positions = set(self._get_current_positions())
        
        # Find new signals appearing multiple times (high confidence)
        for ticker, chain in self.tracker_state['signal_chains'].items():
            if ticker not in current_positions and len(chain) >= 2:
                recent = chain[-3:]
                avg_score = sum(c['score'] for c in recent) / len(recent)
                if avg_score >= 2.0:  # Strong technical agreement
                    insights['persistent_new_signals'].append({
                        'ticker': ticker,
                        'appearances': len(chain),
                        'avg_score': avg_score,
                        'recommendation': 'CONSIDER_BUY'
                    })
        
        # Find held positions with degrading signals
        for ticker in current_positions:
            if ticker in self.tracker_state['signal_chains']:
                chain = self.tracker_state['signal_chains'][ticker][-5:]
                if len(chain) >= 2:
                    scores = [c['score'] for c in chain]
                    if scores[-1] < scores[0] - 0.5:  # Degrading
                        insights['degrading_positions'].append({
                            'ticker': ticker,
                            'score_change': scores[-1] - scores[0],
                            'current_score': scores[-1],
                            'recommendation': 'REVIEW_POSITION'
                        })
        
        return insights


def main():
    """Run signal tracker update and generate report"""
    tracker = SignalTracker()
    
    # Update from latest scan
    stats = tracker.update_from_latest_scan()
    
    print(f"\n✅ Tracker Updated:")
    print(f"   New signals: {stats['new_signals']}")
    print(f"   Total tracked: {stats['total_tracked']}")
    print(f"   Executed: {stats['executed']}")
    
    # Generate report
    tracker.generate_report()
    
    # Get actionable insights
    insights = tracker.get_actionable_insights()
    
    if insights['persistent_new_signals']:
        print(f"\n🔥 PERSISTENT NEW SIGNALS (Consider buying):")
        for signal in insights['persistent_new_signals']:
            print(f"   • {signal['ticker']}: {signal['appearances']} signals, "
                  f"avg score {signal['avg_score']:.1f}/3")
    
    if insights['degrading_positions']:
        print(f"\n⚠️  DEGRADING POSITIONS (Review holdings):")
        for pos in insights['degrading_positions']:
            print(f"   • {pos['ticker']}: Score dropped to {pos['current_score']:.1f}/3")


if __name__ == "__main__":
    main()
