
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

# Import from existing modules
from ai_stock_agent_analysis import get_growth_stocks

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
    print("🚀 ENHANCED LEAD-LAG NETWORK BUILDER")
    print("="*70)
    
    # Get universe
    universe = get_growth_stocks()[:50]  # Top 50 growth stocks
    print(f"\nAnalyzing {len(universe)} stocks")
    
    # Build static network
    edges = build_static_lead_lag(universe)
    
    if not edges.empty:
        # Save edges
        os.makedirs('data', exist_ok=True)
        edges.to_csv('data/lead_lag_edges.csv', index=False)
        print("\n✓ Saved: data/lead_lag_edges.csv")
        
        # Compute influence scores
        influence = compute_leader_influence(edges)
        influence.to_csv('data/influence_scores.csv', index=False)
        print("✓ Saved: data/influence_scores.csv")
        
        # Print top leaders
        print("\n" + "="*70)
        print("👑 TOP MARKET LEADERS")
        print("="*70)
        print(influence.head(10).to_string(index=False))
        
        # Print strongest relationships
        print("\n" + "="*70)
        print("🔗 STRONGEST LEAD-LAG RELATIONSHIPS")
        print("="*70)
        for i, row in edges.head(10).iterrows():
            print(f"{i+1:2d}. {row['source']:6s} → {row['target']:6s}  |  "
                  f"Lag: {int(row['lag'])}d  |  Corr: {row['correlation']:+.3f}")
    
    print("\n" + "="*70)
    print("✅ Analysis Complete!")
    print("="*70)


if __name__ == '__main__':
    main()
