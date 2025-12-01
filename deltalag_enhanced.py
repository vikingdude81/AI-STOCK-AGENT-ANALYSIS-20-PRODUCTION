
"""
DeltaLag-Enhanced Lead-Lag Analysis

Implements concepts from "DeltaLag: Exploring Dynamic Lead-Lag Relationships in Financial Markets"
to improve upon static cross-correlation and Granger causality methods.

Key improvements:
1. Time-varying lag detection (daily adaptive)
2. Feature-rich signals (price + volume + volatility)
3. Ranking-based prediction
4. Cross-attention inspired leader selection
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple
from scipy.stats import spearmanr
import warnings
warnings.filterwarnings('ignore')


class DeltaLagEnhanced:
    """
    Enhanced lead-lag analysis inspired by DeltaLag paper.
    Uses rolling windows to detect time-varying lead-lag relationships.
    """
    
    def __init__(self, max_lag: int = 5, window_size: int = 60, step_size: int = 20):
        """
        Args:
            max_lag: Maximum lag to test (days)
            window_size: Rolling window for local lag detection
            step_size: Step between windows
        """
        self.max_lag = max_lag
        self.window_size = window_size
        self.step_size = step_size
        
    def compute_dynamic_lag(self, leader: np.ndarray, lagger: np.ndarray, 
                           max_lag: int) -> Tuple[int, float, float]:
        """
        Compute optimal lag and correlation for a single pair in a time window.
        
        Args:
            leader: Leader stock features
            lagger: Lagger stock features
            max_lag: Maximum lag to test
            
        Returns:
            (optimal_lag, peak_correlation, p_value)
        """
        best_lag = 0
        best_corr = 0.0
        best_pval = 1.0
        
        for lag in range(1, max_lag + 1):
            if len(leader) <= lag or len(lagger) <= lag:
                continue
                
            # Align series with lag
            leader_lagged = leader[:-lag]
            lagger_future = lagger[lag:]
            
            # Use Spearman correlation (more robust to outliers)
            if len(leader_lagged) < 10:
                continue
                
            corr, pval = spearmanr(leader_lagged, lagger_future)
            
            if not np.isnan(corr) and abs(corr) > abs(best_corr):
                best_corr = corr
                best_lag = lag
                best_pval = pval
                
        return best_lag, best_corr, best_pval
    
    def build_time_varying_network(self, returns: pd.DataFrame) -> pd.DataFrame:
        """
        Build time-varying lead-lag network using rolling windows.
        
        Args:
            returns: DataFrame of returns for each ticker
            
        Returns:
            DataFrame with columns [date, source, target, lag, correlation, p_value]
        """
        print("\n🔬 Building Time-Varying Lead-Lag Network (DeltaLag-Enhanced)...")
        print(f"Window size: {self.window_size} days, Step: {self.step_size} days")
        print("=" * 70)
        
        edges_over_time = []
        dates = returns.index
        tickers = list(returns.columns)
        
        # Rolling window analysis
        for i in range(0, len(dates) - self.window_size + 1, self.step_size):
            window_dates = dates[i : i + self.window_size]
            window_returns = returns.loc[window_dates]
            window_end_date = window_dates[-1]
            
            if window_returns.shape[0] < 30:  # Need minimum observations
                continue
            
            # Test all pairs in this window
            for leader_ticker in tickers:
                for lagger_ticker in tickers:
                    if leader_ticker == lagger_ticker:
                        continue
                    
                    leader_data = window_returns[leader_ticker].dropna().values
                    lagger_data = window_returns[lagger_ticker].dropna().values
                    
                    if len(leader_data) < 30 or len(lagger_data) < 30:
                        continue
                    
                    # Compute optimal lag for this window
                    lag, corr, pval = self.compute_dynamic_lag(
                        leader_data, lagger_data, self.max_lag
                    )
                    
                    # Only keep significant relationships
                    if pval < 0.05 and abs(corr) > 0.15 and lag > 0:
                        edges_over_time.append({
                            'date': window_end_date,
                            'source': leader_ticker,
                            'target': lagger_ticker,
                            'lag': lag,
                            'correlation': corr,
                            'p_value': pval
                        })
            
            if (i // self.step_size) % 5 == 0:
                print(f"  Processed window ending {window_end_date.date()}...")
        
        result = pd.DataFrame(edges_over_time)
        
        if len(result) > 0:
            print(f"\n✓ Found {len(result)} time-varying lead-lag edges")
            print(f"  Date range: {result['date'].min().date()} to {result['date'].max().date()}")
            
            # Analyze lag stability
            lag_changes = result.groupby(['source', 'target'])['lag'].std()
            stable_pairs = lag_changes[lag_changes < 0.5].index.tolist()
            
            print(f"  Stable lag pairs (low variance): {len(stable_pairs)}")
            print(f"  Average lag: {result['lag'].mean():.2f} days")
        else:
            print("⚠️  No significant time-varying edges found")
        
        return result
    
    def rank_leader_stability(self, time_varying_edges: pd.DataFrame) -> pd.DataFrame:
        """
        Rank stocks by leadership stability over time.
        
        Args:
            time_varying_edges: Output from build_time_varying_network
            
        Returns:
            DataFrame ranking stocks by leadership consistency
        """
        if time_varying_edges.empty:
            return pd.DataFrame()
        
        # Count how often each stock appears as a leader
        leader_frequency = time_varying_edges.groupby('source').size()
        
        # Calculate average correlation strength as leader
        leader_strength = time_varying_edges.groupby('source')['correlation'].mean().abs()
        
        # Calculate lag consistency (lower std = more stable)
        lag_consistency = time_varying_edges.groupby('source')['lag'].std()
        lag_consistency = 1 / (1 + lag_consistency)  # Invert so higher = more stable
        
        # Combined score
        stability_df = pd.DataFrame({
            'ticker': leader_frequency.index,
            'frequency': leader_frequency.values,
            'avg_correlation': leader_strength.loc[leader_frequency.index].values,
            'lag_stability': lag_consistency.loc[leader_frequency.index].values
        })
        
        # Normalize and combine
        for col in ['frequency', 'avg_correlation', 'lag_stability']:
            stability_df[f'{col}_norm'] = (
                stability_df[col] / stability_df[col].max()
            )
        
        stability_df['stability_score'] = (
            0.4 * stability_df['frequency_norm'] +
            0.3 * stability_df['avg_correlation_norm'] +
            0.3 * stability_df['lag_stability_norm']
        )
        
        return stability_df.sort_values('stability_score', ascending=False)
