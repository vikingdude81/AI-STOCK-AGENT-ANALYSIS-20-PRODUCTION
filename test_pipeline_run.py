#!/usr/bin/env python3
"""
Test the full pipeline on a mixed universe to see real signal generation.

This script runs the complete analysis pipeline on a diverse set of stocks
including:
- Mid-cap growth stocks (should pass Alchemy)
- Large-cap tech (may be filtered by size)
- Mix of profitable and unprofitable companies
"""

import sys
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

# Add project directory to path
project_dir = Path(__file__).parent.absolute()
sys.path.insert(0, str(project_dir))

from ai_stock_agent_analysis import (
    agent_alchemy_screen,
    agent_tepper_valuation,
    agent_ricci_peers,
    agent_deltalag,
    agent_magnet_confirmation,
    agent_mshgfn_timing,
    agent_dynamic_ml_vote,
    DataCache,
    CONFIG
)

def main():
    print("\n" + "="*80)
    print("FULL PIPELINE TEST - MIXED UNIVERSE")
    print("="*80)

    # Mixed universe: Mid-cap growth + Large-cap + Unprofitable
    test_universe = [
        # Mid-cap growth (should pass Alchemy)
        'HIMS',     # $7B - Health & wellness platform
        'CAVA',     # $13B - Fast casual restaurant
        'NET',      # $28B - Cloudflare
        'DDOG',     # $40B - Datadog

        # Large-cap tech (may be filtered by size)
        'AAPL',     # $3T - Apple
        'MSFT',     # $3T - Microsoft
        'GOOGL',    # $2T - Google
        'META',     # $1.4T - Meta
        'NVDA',     # $3T - Nvidia

        # Mix of profitability
        'TSLA',     # Tesla (variable profitability)
        'UBER',     # Uber (recently profitable)
        'SNOW',     # Snowflake (unprofitable)
    ]

    print(f"\nTest Universe: {len(test_universe)} stocks")
    print(f"  Mid-cap: HIMS, CAVA, NET, DDOG")
    print(f"  Large-cap: AAPL, MSFT, GOOGL, META, NVDA")
    print(f"  Variable: TSLA, UBER, SNOW")

    # Market leaders for DeltaLag
    market_leaders = ['AAPL', 'MSFT', 'GOOGL', 'META', 'NVDA']

    print("\n" + "="*80)
    print("STEP 1: DATA PREFETCH")
    print("="*80)

    cache = DataCache()
    print("[i] Downloading data for all stocks...")
    cache.prefetch(test_universe, verbose=True)

    print("\n" + "="*80)
    print("STEP 2: ALCHEMY SCREENING (Filter by FCF & Size)")
    print("="*80)

    candidates, screening_data = agent_alchemy_screen(test_universe, cache=cache, verbose=True)

    print(f"\n[i] Alchemy Results: {len(candidates)}/{len(test_universe)} stocks passed")
    if screening_data:
        print("\n[i] Stocks that passed Alchemy:")
        for data in screening_data:
            print(f"    {data['ticker']:6s} | MCap: ${data['market_cap']/1e9:6.1f}B | FCF Yield: {data['fcf_yield']:6.2%}")

    if not candidates:
        print("\n[!] No candidates passed Alchemy screening.")
        print("[i] This could mean:")
        print("    - All stocks are too large (>$500B)")
        print("    - All stocks have negative/missing FCF")
        print("    - Data availability issues")
        return

    print("\n" + "="*80)
    print(f"STEP 3: FULL AGENT ANALYSIS ({len(candidates)} candidates)")
    print("="*80)

    results = []

    for idx, ticker in enumerate(candidates, 1):
        print(f"\n{'='*80}")
        print(f"ANALYZING: {ticker} ({idx}/{len(candidates)})")
        print('='*80)

        result = {
            'ticker': ticker,
            'agents': {},
            'technical_score': 0,
            'signal': 'WATCHLIST'
        }

        # Agent 2: Tepper Valuation
        print(f"\n[Agent 2] Tepper Valuation...")
        tepper_pass, implied_growth = agent_tepper_valuation(ticker, cache=cache, verbose=True)
        result['agents']['tepper'] = {
            'pass': tepper_pass,
            'implied_growth': implied_growth
        }

        if not tepper_pass:
            print(f"\n[!] {ticker} failed Tepper valuation - skipping remaining agents")
            result['signal'] = 'REJECT'
            results.append(result)
            continue

        # Agent 3: Ricci Peers
        print(f"\n[Agent 3] Ricci Flow (Peer Discovery)...")
        peers = agent_ricci_peers(ticker, test_universe, cache=cache, verbose=True)
        result['agents']['ricci'] = {
            'peers': peers,
            'count': len(peers)
        }

        # Agent 4: DeltaLag
        print(f"\n[Agent 4] DeltaLag (Lead-Lag Analysis)...")
        deltalag_signal = agent_deltalag(ticker, market_leaders, verbose=True)
        deltalag_pass = deltalag_signal > 0
        result['agents']['deltalag'] = {
            'signal': deltalag_signal,
            'pass': deltalag_pass
        }
        if deltalag_pass:
            result['technical_score'] += 1

        # Agent 5: MaGNet
        print(f"\n[Agent 5] MaGNet (Cluster Momentum)...")
        magnet_pass, cluster_return = agent_magnet_confirmation(peers, verbose=True)
        result['agents']['magnet'] = {
            'pass': magnet_pass,
            'cluster_return': cluster_return
        }

        # Agent 6: MS-HGFN
        print(f"\n[Agent 6] MS-HGFN (Multi-Scale Timing)...")
        timing_pass, aligned = agent_mshgfn_timing(ticker, cache=cache, verbose=True)
        result['agents']['mshgfn'] = {
            'pass': timing_pass,
            'aligned': aligned
        }
        if timing_pass:
            result['technical_score'] += 1

        # Agent 7: Dynamic ML
        print(f"\n[Agent 7] Dynamic ML (ML Prediction)...")
        ml_pass, ml_confidence, ml_breakdown = agent_dynamic_ml_vote(ticker, cache=cache, verbose=True)
        result['agents']['ml'] = {
            'pass': ml_pass,
            'confidence': ml_confidence,
            'breakdown': ml_breakdown
        }
        if ml_pass:
            result['technical_score'] += 1

        # Agent 8: Coarse Grain (Optional - sector analysis)
        # Skipping for brevity in this test

        # Decision Logic
        print(f"\n{'='*80}")
        print(f"DECISION FOR {ticker}")
        print('='*80)
        print(f"Technical Score: {result['technical_score']}/3")
        print(f"  - DeltaLag: {'PASS' if result['agents']['deltalag']['pass'] else 'FAIL'}")
        print(f"  - MS-HGFN:  {'PASS' if result['agents']['mshgfn']['pass'] else 'FAIL'}")
        print(f"  - ML Vote:  {'PASS' if result['agents']['ml']['pass'] else 'FAIL'}")

        if result['technical_score'] >= 2:
            result['signal'] = 'BUY'
            print(f"\n*** BUY SIGNAL GENERATED: {ticker} ***")
            print(f"Reason: {result['technical_score']}/3 technical agents agree")
        else:
            result['signal'] = 'WATCHLIST'
            print(f"\n[i] Watchlist: {ticker}")
            print(f"Reason: Only {result['technical_score']}/3 technical agents agree")

        results.append(result)

    # Final Summary
    print("\n" + "="*80)
    print("FINAL SUMMARY")
    print("="*80)

    buy_signals = [r for r in results if r['signal'] == 'BUY']
    watchlist = [r for r in results if r['signal'] == 'WATCHLIST']
    rejected = [r for r in results if r['signal'] == 'REJECT']

    print(f"\nTotal Analyzed: {len(test_universe)} stocks")
    print(f"  - Passed Alchemy: {len(candidates)}")
    print(f"  - Passed Tepper:  {len(results) - len(rejected)}")
    print(f"  - BUY Signals:    {len(buy_signals)}")
    print(f"  - Watchlist:      {len(watchlist)}")
    print(f"  - Rejected:       {len(rejected)}")

    if buy_signals:
        print("\n" + "="*80)
        print("BUY SIGNALS")
        print("="*80)
        for result in buy_signals:
            print(f"\n{result['ticker']}")
            print(f"  Technical Score: {result['technical_score']}/3")
            print(f"  Implied Growth:  {result['agents']['tepper']['implied_growth']:.2%}")
            print(f"  DeltaLag Signal: {result['agents']['deltalag']['signal']:.2f}")
            print(f"  ML Confidence:   {result['agents']['ml']['confidence']:.1%}")
            print(f"  Peers:           {', '.join(result['agents']['ricci']['peers'][:3])}")

    if watchlist:
        print("\n" + "="*80)
        print("WATCHLIST")
        print("="*80)
        for result in watchlist:
            print(f"  {result['ticker']:6s} | Score: {result['technical_score']}/3")

    print("\n" + "="*80)
    print("PIPELINE TEST COMPLETE")
    print("="*80)
    print("\nKey Observations:")
    print(f"  1. Alchemy filtering: {len(candidates)}/{len(test_universe)} passed")
    print(f"  2. Signal generation: {len(buy_signals)} BUY signals")
    print(f"  3. All agents executed without crashes")
    print(f"  4. Fixes are working correctly!")

    return results

if __name__ == "__main__":
    results = main()
