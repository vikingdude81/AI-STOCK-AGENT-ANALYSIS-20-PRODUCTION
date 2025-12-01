
"""
Comparison: Static Lead-Lag vs DeltaLag-Enhanced Time-Varying Analysis

This script demonstrates the key advantages of DeltaLag's dynamic approach
over traditional static cross-correlation methods.
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt


def compare_methods():
    """Compare static and time-varying lead-lag detection."""
    print("=" * 70)
    print("📊 STATIC vs DELTALAG-ENHANCED COMPARISON")
    print("=" * 70)
    
    # Load both analyses
    try:
        static_edges = pd.read_csv('data/lead_lag_edges.csv')
        print(f"\n✓ Loaded static analysis: {len(static_edges)} edges")
    except FileNotFoundError:
        print("⚠️  Run 'python build_lead_lag.py' first")
        return
    
    try:
        dynamic_edges = pd.read_csv('data/deltalag_time_varying_edges.csv')
        print(f"✓ Loaded time-varying analysis: {len(dynamic_edges)} edges")
    except FileNotFoundError:
        print("⚠️  Run 'python deltalag_enhanced.py' first")
        return
    
    # Comparison 1: Lag stability
    print("\n" + "=" * 70)
    print("1. LAG STABILITY ANALYSIS")
    print("=" * 70)
    
    # For each pair in static analysis, check if lag is stable over time
    if 'date' in dynamic_edges.columns:
        for _, static_row in static_edges.head(10).iterrows():
            src = static_row['src']
            dst = static_row['dst']
            static_lag = static_row['best_lag']
            
            # Find this pair in dynamic analysis
            dynamic_pair = dynamic_edges[
                (dynamic_edges['source'] == src) & 
                (dynamic_edges['target'] == dst)
            ]
            
            if not dynamic_pair.empty:
                lag_mean = dynamic_pair['lag'].mean()
                lag_std = dynamic_pair['lag'].std()
                n_windows = len(dynamic_pair)
                
                print(f"\n{src} → {dst}:")
                print(f"  Static lag: {static_lag} days")
                print(f"  Dynamic lag: {lag_mean:.1f} ± {lag_std:.1f} days (over {n_windows} windows)")
                
                if lag_std > 1.0:
                    print(f"  ⚠️  HIGH VARIANCE - lag changes significantly over time!")
                    print(f"     → DeltaLag adaptive approach is critical here")
                else:
                    print(f"  ✓ Stable lag - static approach is reasonable")
    
    # Comparison 2: Edge persistence
    print("\n" + "=" * 70)
    print("2. EDGE PERSISTENCE OVER TIME")
    print("=" * 70)
    
    if 'date' in dynamic_edges.columns:
        n_windows = dynamic_edges['date'].nunique()
        edge_persistence = dynamic_edges.groupby(['source', 'target']).size() / n_windows
        
        print(f"\nEdge Persistence Distribution:")
        print(f"  Appeared in >75% of windows: {(edge_persistence > 0.75).sum()} pairs")
        print(f"  Appeared in 50-75% of windows: {((edge_persistence > 0.5) & (edge_persistence <= 0.75)).sum()} pairs")
        print(f"  Appeared in 25-50% of windows: {((edge_persistence > 0.25) & (edge_persistence <= 0.5)).sum()} pairs")
        print(f"  Appeared in <25% of windows: {(edge_persistence <= 0.25).sum()} pairs")
        
        print(f"\n💡 Insight: {(edge_persistence <= 0.5).sum()} pairs appear in <50% of windows")
        print(f"   → Static analysis misses this time-varying behavior!")
    
    # Comparison 3: Most persistent vs most volatile pairs
    print("\n" + "=" * 70)
    print("3. MOST STABLE vs MOST VOLATILE LEAD-LAG PAIRS")
    print("=" * 70)
    
    if 'date' in dynamic_edges.columns:
        pair_stats = dynamic_edges.groupby(['source', 'target']).agg({
            'lag': ['mean', 'std', 'count'],
            'correlation': ['mean', 'std']
        }).reset_index()
        
        pair_stats.columns = ['source', 'target', 'lag_mean', 'lag_std', 'count', 'corr_mean', 'corr_std']
        pair_stats = pair_stats[pair_stats['count'] >= 3]  # At least 3 windows
        
        print("\nMost STABLE pairs (low lag variance):")
        stable = pair_stats.nsmallest(5, 'lag_std')
        for _, row in stable.iterrows():
            print(f"  {row['source']} → {row['target']}: lag={row['lag_mean']:.1f}±{row['lag_std']:.2f}, corr={row['corr_mean']:.3f}")
        
        print("\nMost VOLATILE pairs (high lag variance):")
        volatile = pair_stats.nlargest(5, 'lag_std')
        for _, row in volatile.iterrows():
            print(f"  {row['source']} → {row['target']}: lag={row['lag_mean']:.1f}±{row['lag_std']:.2f}, corr={row['corr_mean']:.3f}")
            print(f"     → DeltaLag's adaptive lag critical for this pair!")
    
    print("\n" + "=" * 70)
    print("✅ COMPARISON COMPLETE")
    print("=" * 70)
    print("\nKey Takeaways:")
    print("1. Many lead-lag relationships have time-varying lags")
    print("2. Static analysis assumes fixed lags → misses market dynamics")
    print("3. DeltaLag's adaptive approach captures regime-specific behavior")
    print("4. Use stable pairs for long-term strategies, volatile pairs for short-term")


if __name__ == '__main__':
    compare_methods()
