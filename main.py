#!/usr/bin/env python3
"""
AI Stock Agent Analysis - Main Entry Point
===========================================
8-Agent Quantitative Analysis Pipeline based on 2025 Academic Research
"""

import sys
from ai_stock_agent_analysis import run_avengers_pipeline, run_full_market_scan, quick_scan

def main():
    print("\n" + "="*70)
    print("   AI STOCK AGENT ANALYSIS - 8-Agent Quantitative Pipeline")
    print("   Based on 2025 Academic Research")
    print("="*70)
    
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == 'scan':
            print("\n>>> Running Full Market Scan <<<")
            run_full_market_scan()
        elif command == 'growth':
            print("\n>>> Scanning Growth Stocks <<<")
            run_avengers_pipeline(source='growth')
        elif command == 'value':
            print("\n>>> Scanning Value Stocks <<<")
            run_avengers_pipeline(source='value')
        elif command == 'tech':
            print("\n>>> Scanning Tech Sector <<<")
            run_avengers_pipeline(source='tech')
        elif command == 'track':
            print("\n>>> Signal Tracking Report <<<")
            from signal_tracker import SignalTracker
            tracker = SignalTracker()
            tracker.update_from_latest_scan()
            tracker.generate_report()
        elif command == 'quick':
            tickers = sys.argv[2:] if len(sys.argv) > 2 else ['AAPL', 'MSFT', 'NVDA']
            print(f"\n>>> Quick Scan: {tickers} <<<")
            quick_scan(tickers, verbose=True)
        else:
            tickers = sys.argv[1:]
            print(f"\n>>> Custom Analysis: {tickers} <<<")
            run_avengers_pipeline(universe=tickers)
    else:
        print("\nUsage:")
        print("  python main.py              # Default growth scan")
        print("  python main.py scan         # Full market scan")
        print("  python main.py growth       # Growth stocks")
        print("  python main.py value        # Value stocks")
        print("  python main.py tech         # Tech sector")
        print("  python main.py track        # Signal tracking report")
        print("  python main.py AAPL MSFT    # Custom tickers")
        print("  python main.py quick AAPL   # Quick scan")
        print()
        
        print("\n>>> Running default Growth Stock analysis... <<<\n")
        run_avengers_pipeline(source='growth')

if __name__ == "__main__":
    main()
