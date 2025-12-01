#!/usr/bin/env python3
"""
Diversified Stock Scanner - Uses graph clustering to find best uncorrelated signals
Useful when scanning 100+ stocks to avoid sector concentration
"""

from ai_stock_agent_analysis import run_avengers_pipeline, get_growth_stocks, get_custom_universe
from finrs_portfolio_manager import FinRSPortfolioManager
import json
from datetime import datetime
import pandas as pd

def get_sp500_tickers():
    """Get tickers from centralized list."""
    from tickers import TICKERS
    return TICKERS

def run_diversified_scan(universe_size=100, max_picks=10):
    """
    Run analysis with graph clustering to maximize diversification.

    Args:
        universe_size: Number of stocks to scan
        max_picks: Maximum number of diversified picks to return
    """
    print(f"\n{'='*70}")
    print("DIVERSIFIED STOCK SCANNER - Graph Clustering Mode")
    print('='*70)
    print(f"Universe Size: {universe_size} stocks")
    print(f"Target Picks: {max_picks} diversified signals")
    print(f"Strategy: Best stock from each correlation cluster\n")

    # Get large universe
    universe = get_growth_stocks()[:universe_size]

    # Run full agent pipeline (without clustering)
    print("\n[1/2] Running 8-agent analysis on full universe...")
    results = run_avengers_pipeline(universe=universe, save_results=False, verbose=False)

    # Apply graph clustering to buy signals
    if results['buy_signals']:
        print(f"\n[2/2] Applying graph clustering to {len(results['buy_signals'])} signals...")

        manager = FinRSPortfolioManager()
        manager.config['use_graph_clustering'] = True

        # Pre-fetch correlation data
        candidates = [s['ticker'] for s in results['buy_signals']]
        manager.prefetch_market_data(candidates)

        # Cluster and select
        signals_dict = {s['ticker']: s for s in results['buy_signals']}
        diversified_picks = manager.cluster_candidates_by_correlation(candidates, signals_dict)

        # Limit to max picks
        diversified_picks = diversified_picks[:max_picks]

        # Create diversified results
        diversified_results = {
            'timestamp': datetime.now().isoformat(),
            'method': 'graph_clustering',
            'original_signals': len(results['buy_signals']),
            'diversified_picks': len(diversified_picks),
            'buy_signals': [s for s in results['buy_signals'] if s['ticker'] in diversified_picks],
        }

        # Print summary
        print(f"\n{'='*70}")
        print("DIVERSIFIED SCAN RESULTS")
        print('='*70)
        print(f"Original Signals: {len(results['buy_signals'])}")
        print(f"Diversified Picks: {len(diversified_picks)}")
        print(f"Reduction: {len(results['buy_signals']) - len(diversified_picks)} redundant positions eliminated\n")

        for i, ticker in enumerate(diversified_picks, 1):
            signal = signals_dict[ticker]
            print(f"{i}. {ticker} - {signal['screening_data'].get('sector', 'Unknown')}")
            print(f"   Score: {signal['technical_score']}/3")
            print(f"   → Selected as cluster representative\n")

        # Save results
        filename = f"diversified_scan_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(filename, 'w') as f:
            json.dump(diversified_results, f, indent=2, default=str)

        print(f"[✓] Results saved to {filename}")

        return diversified_results
    else:
        print("\n[!] No buy signals to cluster")
        return None


if __name__ == "__main__":
    import sys

    universe_size = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    max_picks = int(sys.argv[2]) if len(sys.argv) > 2 else 10

    run_diversified_scan(universe_size=universe_size, max_picks=max_picks)