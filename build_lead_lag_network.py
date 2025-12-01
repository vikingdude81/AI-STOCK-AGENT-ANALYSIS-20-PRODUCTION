
#!/usr/bin/env python3
"""
Enhanced Lead-Lag Network Builder

Combines:
1. Static lead-lag analysis (cross-correlation + Granger)
2. Time-varying lag detection (DeltaLag-enhanced)
3. Leader stability ranking

Run this periodically to update lead-lag relationships for the agent system.
"""

import numpy as np
import pandas as pd
import yfinance as yf
from scipy.stats import spearmanr
from datetime import datetime, timedelta
import os

# Import centralized tickers
from tickers import TICKERS

# Import DeltaLag enhanced module
from deltalag_enhanced import DeltaLagEnhanced


def build_static_lead_lag(tickers, lookback_days=120):
    """Build static lead-lag network using cross-correlation."""
    print("\n" + "="*70)
    print("📈 STATIC LEAD-LAG ANALYSIS")
    print("="*70)
    
    # Download price data
    end_date = datetime.now()
    start_date = end_date - timedelta(days=lookback_days + 30)
    
    print(f"\nDownloading {len(tickers)} stocks from {start_date.date()} to {end_date.date()}...")
    data = yf.download(tickers, start=start_date, end=end_date, progress=False, auto_adjust=True)
    
    if 'Close' not in data.columns:
        print("⚠️  No price data downloaded")
        return pd.DataFrame()
    
    prices = data['Close'].dropna(how='all', axis=1)
    returns = np.log(prices / prices.shift(1)).dropna()
    
    print(f"Processed {len(returns.columns)} stocks with {len(returns)} days of returns")
    
    # Compute lagged correlations
    MAX_LAG = 5
    CORR_THRESH = 0.15
    MIN_OBS = 30
    
    edges = []
    tickers_list = list(returns.columns)
    
    for i, src in enumerate(tickers_list):
        for j, dst in enumerate(tickers_list):
            if i == j:
                continue
            
            src_ret = returns[src].dropna().values
            dst_ret = returns[dst].dropna().values
            n = min(len(src_ret), len(dst_ret))
            
            if n < MIN_OBS:
                continue
            
            # Find best lag
            best_lag = 0
            best_corr = 0
            best_pval = 1.0
            
            for lag in range(1, MAX_LAG + 1):
                if n <= lag:
                    continue
                
                corr, pval = spearmanr(src_ret[:-lag], dst_ret[lag:])
                
                if not np.isnan(corr) and abs(corr) > abs(best_corr):
                    best_corr = corr
                    best_lag = lag
                    best_pval = pval
            
            if best_lag > 0 and abs(best_corr) >= CORR_THRESH and best_pval < 0.10:
                edges.append({
                    'source': src,
                    'target': dst,
                    'lag': best_lag,
                    'correlation': best_corr,
                    'p_value': best_pval
                })
    
    edges_df = pd.DataFrame(edges)
    
    if not edges_df.empty:
        edges_df = edges_df.sort_values('correlation', ascending=False, key=abs)
        print(f"\n✓ Found {len(edges_df)} significant lead-lag relationships")
        print(f"  Average lag: {edges_df['lag'].mean():.1f} days")
    else:
        print("\n⚠️  No significant relationships found")
    
    return edges_df


def compute_leader_influence(edges_df):
    """Compute influence scores for each stock."""
    if edges_df.empty:
        return pd.DataFrame()
    
    # Count outgoing edges and average correlation strength
    influence = edges_df.groupby('source').agg({
        'correlation': lambda x: (x.abs().sum(), x.abs().mean()),
        'target': 'count'
    }).reset_index()
    
    influence.columns = ['ticker', 'corr_data', 'edge_count']
    influence['total_correlation'] = influence['corr_data'].apply(lambda x: x[0])
    influence['avg_correlation'] = influence['corr_data'].apply(lambda x: x[1])
    influence.drop('corr_data', axis=1, inplace=True)
    
    # Normalize
    max_corr = influence['total_correlation'].max() or 1.0
    max_count = influence['edge_count'].max() or 1.0
    
    influence['influence_score'] = (
        0.6 * (influence['total_correlation'] / max_corr) +
        0.4 * (influence['edge_count'] / max_count)
    )
    
    return influence.sort_values('influence_score', ascending=False)


def main():
    """Run enhanced lead-lag network analysis."""
    print("\n" + "="*70)
    print("🚀 ENHANCED LEAD-LAG NETWORK BUILDER WITH DELTALAG")
    print("="*70)
    
    # Use centralized ticker list
    universe = TICKERS
    print(f"\nAnalyzing {len(universe)} stocks from centralized ticker list")
    
    # Create data directory
    os.makedirs('data', exist_ok=True)
    
    # Build static network
    edges = build_static_lead_lag(universe)
    
    if not edges.empty:
        # Save static edges
        edges.to_csv('data/lead_lag_edges.csv', index=False)
        print("\n✓ Saved: data/lead_lag_edges.csv")
        
        # Compute influence scores
        influence = compute_leader_influence(edges)
        influence.to_csv('data/influence_scores.csv', index=False)
        print("✓ Saved: data/influence_scores.csv")
        
        # Print top leaders
        print("\n" + "="*70)
        print("👑 TOP MARKET LEADERS (Static Analysis)")
        print("="*70)
        print(influence.head(10).to_string(index=False))
        
        # Print strongest relationships
        print("\n" + "="*70)
        print("🔗 STRONGEST LEAD-LAG RELATIONSHIPS (Static)")
        print("="*70)
        for i, row in edges.head(10).iterrows():
            print(f"{i+1:2d}. {row['source']:6s} → {row['target']:6s}  |  "
                  f"Lag: {int(row['lag'])}d  |  Corr: {row['correlation']:+.3f}")
    
    # Run DeltaLag-Enhanced Time-Varying Analysis
    print("\n" + "="*70)
    print("🔬 DELTALAG TIME-VARYING ANALYSIS")
    print("="*70)
    
    try:
        # Download data for DeltaLag
        end_date = datetime.now()
        start_date = end_date - timedelta(days=180)
        
        print(f"\nDownloading data for DeltaLag analysis...")
        data = yf.download(universe, start=start_date, end=end_date, progress=False, auto_adjust=True)
        
        if 'Close' in data.columns:
            prices = data['Close'].dropna(how='all', axis=1)
            returns = np.log(prices / prices.shift(1)).dropna()
            
            print(f"✓ Loaded {len(returns)} days of data for {len(returns.columns)} stocks")
            
            # Initialize DeltaLag analyzer
            analyzer = DeltaLagEnhanced(max_lag=5, window_size=60, step_size=20)
            
            # Build time-varying network
            time_varying_edges = analyzer.build_time_varying_network(returns)
            
            if not time_varying_edges.empty:
                time_varying_edges.to_csv('data/deltalag_time_varying_edges.csv', index=False)
                print("\n✓ Saved: data/deltalag_time_varying_edges.csv")
                
                # Rank leader stability
                stability = analyzer.rank_leader_stability(time_varying_edges)
                if not stability.empty:
                    stability.to_csv('data/deltalag_leader_stability.csv', index=False)
                    print("✓ Saved: data/deltalag_leader_stability.csv")
                    
                    print("\n" + "="*70)
                    print("📊 TOP STABLE LEADERS (DeltaLag Time-Varying)")
                    print("="*70)
                    print(stability.head(10).to_string(index=False))
                    
                    # Compare static vs dynamic leaders
                    if not influence.empty:
                        print("\n" + "="*70)
                        print("🔄 STATIC vs DYNAMIC LEADER COMPARISON")
                        print("="*70)
                        
                        static_leaders = set(influence.head(10)['ticker'].values)
                        dynamic_leaders = set(stability.head(10)['ticker'].values)
                        
                        common = static_leaders & dynamic_leaders
                        static_only = static_leaders - dynamic_leaders
                        dynamic_only = dynamic_leaders - static_leaders
                        
                        print(f"\n✓ Consistent Leaders (both methods): {', '.join(common)}")
                        print(f"📊 Static-only leaders: {', '.join(static_only)}")
                        print(f"🔬 Dynamic-only leaders: {', '.join(dynamic_only)}")
    
    except Exception as e:
        print(f"\n⚠️  DeltaLag analysis failed: {e}")
        print("   Static analysis results still available.")
    
    print("\n" + "="*70)
    print("✅ Analysis Complete!")
    print("="*70)


if __name__ == '__main__':
    main()
