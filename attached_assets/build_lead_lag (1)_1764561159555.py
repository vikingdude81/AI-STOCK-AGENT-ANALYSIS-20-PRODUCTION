# build_lead_lag.py
import numpy as np, pandas as pd
import matplotlib.pyplot as plt
import networkx as nx
from tickers import TICKERS
try:
    import statsmodels.tsa.stattools as smt
    HAVE_SM = True
except ImportError:
    HAVE_SM = False

PRICES = "data/prices_wide.csv"
OUT_DIR = "charts"
import os; os.makedirs(OUT_DIR, exist_ok=True)

def lagged_xcorr(a, b, max_lag=5, use_spearman=True):
    """
    Compute lagged cross-correlation with DeltaLag enhancements.
    
    Args:
        a, b: Time series to compare
        max_lag: Maximum lag to test
        use_spearman: If True, use Spearman (robust to outliers); else Pearson
    """
    from scipy.stats import spearmanr
    
    best_lag, best_val = 0, 0.0
    n = min(len(a), len(b)); a=a[-n:]; b=b[-n:]
    
    for lag in range(-max_lag, max_lag+1):
        if lag == 0: 
            if use_spearman:
                r, _ = spearmanr(a, b)
            else:
                r = np.corrcoef(a, b)[0,1]
        elif lag > 0:
            if use_spearman:
                r, _ = spearmanr(a[:-lag], b[lag:])
            else:
                r = np.corrcoef(a[:-lag], b[lag:])[0,1]
        else:
            L=-lag
            if use_spearman:
                r, _ = spearmanr(a[L:], b[:-L])
            else:
                r = np.corrcoef(a[L:], b[:-L])[0,1]
        
        if np.isfinite(r) and abs(r) > abs(best_val):
            best_val, best_lag = r, lag
    
    return best_lag, best_val

df = pd.read_csv(PRICES, parse_dates=["date"]).set_index("date").sort_index()
# Drop columns with all NaN (failed downloads like TOQQ, BNNR)
df = df.dropna(axis=1, how='all')
subset = df.astype(float)
is_prices = subset.pct_change().abs().median().median() < 0.02
rets = np.log(subset).diff().dropna() if is_prices else subset.dropna()
rets = rets - rets.mean()
print(f"Processing {len(rets.columns)} stocks with {len(rets)} days of returns data...")

# DeltaLag insight: Consider adding volume/volatility features for richer signals
# For now, we use returns only, but deltalag_enhanced.py shows how to add more features

MAX_LAG=5; XCORR_THRESH=0.15; MIN_OBS=50  # Adjusted for larger stock universe
xcorr_rows=[]
tickers = list(rets.columns)
for i, ti in enumerate(tickers):
    ai = rets[ti].dropna().values
    for j, tj in enumerate(tickers):
        if i==j: continue
        bj = rets[tj].dropna().values
        n=min(len(ai), len(bj))
        if n < MIN_OBS: continue
        lag,val = lagged_xcorr(ai[-n:], bj[-n:], MAX_LAG)
        if lag>0 and abs(val)>=XCORR_THRESH:
            xcorr_rows.append({"src":ti,"dst":tj,"best_lag":int(lag),"peak_xcorr":float(val)})
xcorr = pd.DataFrame(xcorr_rows) if xcorr_rows else pd.DataFrame(columns=["src","dst","best_lag","peak_xcorr"])
if not xcorr.empty:
    xcorr = xcorr.sort_values("peak_xcorr", ascending=False)
xcorr.to_csv("data/lead_lag_edges.csv", index=False)

granger_rows=[]
if HAVE_SM:
    MAXLAG=3
    for i, ti in enumerate(tickers):
        for j, tj in enumerate(tickers):
            if i==j: continue
            pair = pd.DataFrame({"x":rets[ti], "y":rets[tj]}).dropna()
            if len(pair) < 80: continue
            try:
                res = smt.grangercausalitytests(pair[["y","x"]], maxlag=MAXLAG)
                best_lag, best_p = None, 1.0
                for L, out in res.items():
                    p = out[0]["ssr_ftest"][1]
                    if p < best_p: best_p, best_lag = p, L
                if best_p < 0.05:
                    granger_rows.append({"src":ti,"dst":tj,"lag_order":int(best_lag),"pvalue":float(best_p)})
            except Exception:
                pass
granger = pd.DataFrame(granger_rows).sort_values("pvalue") if granger_rows else pd.DataFrame(columns=["src","dst","lag_order","pvalue"])
granger.to_csv("data/granger_edges.csv", index=False)

w1 = xcorr.groupby("src")["peak_xcorr"].sum().rename("xcorr_influence") if not xcorr.empty else pd.Series(dtype=float)
w2 = (1.0 - granger["pvalue"]).groupby(granger["src"]).sum().rename("granger_influence") if not granger.empty else pd.Series(dtype=float)
influence = pd.concat([w1,w2], axis=1).fillna(0.0)

# Normalize both influences to [0,1] scale before combining to prevent one from dominating
if not influence.empty:
    if influence['xcorr_influence'].max() > 0:
        influence['xcorr_influence_norm'] = influence['xcorr_influence'] / influence['xcorr_influence'].max()
    else:
        influence['xcorr_influence_norm'] = 0.0
    
    if influence['granger_influence'].max() > 0:
        influence['granger_influence_norm'] = influence['granger_influence'] / influence['granger_influence'].max()
    else:
        influence['granger_influence_norm'] = 0.0
    
    # Combined score with normalized values
    influence["influence_score"] = influence['xcorr_influence_norm'] + influence['granger_influence_norm']
else:
    influence["influence_score"] = 0.0
influence = influence.sort_values("influence_score", ascending=False).reset_index()
if "index" in influence.columns:
    influence.rename(columns={"index":"ticker"}, inplace=True)
elif "src" in influence.columns:
    influence.rename(columns={"src":"ticker"}, inplace=True)
influence.to_csv("data/influence_scores.csv", index=False)

# Plot directed graph from top K edges
K = min(20, len(xcorr))
G = nx.DiGraph(); G.add_nodes_from(tickers)
for _, r in xcorr.head(K).iterrows():
    G.add_edge(r["src"], r["dst"], weight=float(r["peak_xcorr"]), lag=int(r["best_lag"]))
plt.figure(figsize=(10,8))
pos = nx.spring_layout(G, seed=13)
# Use robust max to prevent division issues
max_inf = max(influence["influence_score"].max() if not influence.empty else 1.0, 0.01)
sizes = []
for n in G.nodes():
    row = influence[influence["ticker"]==n]
    s = float(row.iloc[0]["influence_score"]) if not row.empty else 0.0
    sizes.append(600*(0.3 + (s/max_inf)))
weights = [G[u][v]["weight"] for u,v in G.edges()]
widths = 1.5*(np.array(weights)/max(weights)*4 + 0.5) if len(weights) else 1.5
nx.draw_networkx_nodes(G, pos, node_size=sizes)
nx.draw_networkx_labels(G, pos, font_size=9)
nx.draw_networkx_edges(G, pos, arrows=True, width=widths)
plt.title(f"Directed Lead–Lag Graph (Top {K} edges)")
plt.tight_layout()
plt.savefig(f"{OUT_DIR}/directed_lead_lag.png", dpi=180)
plt.close()

# ==================== CONSOLE SUMMARIES ====================

def print_header():
    """Print header for lead-lag analysis."""
    print("\n" + "=" * 70)
    print("📈 LEAD-LAG DIRECTIONAL ANALYSIS")
    print("=" * 70)
    print(f"\nAnalyzed {len(tickers)} stocks over {len(rets)} trading days")
    print(f"Date range: {rets.index.min().date()} to {rets.index.max().date()}")
    print(f"\nParameters: MAX_LAG={MAX_LAG} days, XCORR_THRESH={XCORR_THRESH}, MIN_OBS={MIN_OBS}")

def print_market_leaders():
    """Print top market leaders by influence score."""
    print("\n" + "=" * 70)
    print("👑 MARKET LEADERS (Stocks That Lead Others)")
    print("=" * 70)

    if influence.empty:
        print("\nNo significant leaders detected.")
        return

    print("\nTop 5 Most Influential Stocks:")
    for i, row in influence.head(5).iterrows():
        ticker = row['ticker']
        score = row['influence_score']
        xcorr_inf = row.get('xcorr_influence', 0.0)
        granger_inf = row.get('granger_influence', 0.0)

        print(f"  {i+1}. {ticker:6s} - Influence: {score:.2f} "
              f"(Cross-corr: {xcorr_inf:.2f}, Granger: {granger_inf:.2f})")

    # Identify stocks with no influence
    low_influence = influence[influence['influence_score'] < 0.1]
    if not low_influence.empty:
        print(f"\nStocks with minimal leading influence: {', '.join(low_influence['ticker'].tolist())}")

def print_lead_lag_relationships():
    """Print strongest lead-lag relationships."""
    print("\n" + "=" * 70)
    print("🎯 STRONGEST LEAD-LAG RELATIONSHIPS")
    print("=" * 70)

    if xcorr.empty:
        print("\nNo significant lead-lag relationships detected.")
        return

    print(f"\nFound {len(xcorr)} directional relationships (correlation threshold: {XCORR_THRESH})")
    print("\nTop 10 Lead-Lag Edges (A → B means A leads B):")

    for i, row in xcorr.head(10).iterrows():
        src = row['src']
        dst = row['dst']
        lag = int(row['best_lag'])
        corr = row['peak_xcorr']

        direction = "leads" if corr > 0 else "leads (negative)"
        print(f"  {i+1:2d}. {src:6s} → {dst:6s}  |  {lag} day lag  |  Correlation: {corr:+.3f}")

    # Average lag statistics
    avg_lag = xcorr['best_lag'].mean()
    print(f"\nAverage lead time: {avg_lag:.1f} days")

def print_granger_causality():
    """Print Granger causality test results."""
    print("\n" + "=" * 70)
    print("📊 GRANGER CAUSALITY TESTS (Statistical Validation)")
    print("=" * 70)

    if granger.empty:
        print("\nNo statistically significant Granger causality relationships detected (p < 0.05).")
        return

    print(f"\nFound {len(granger)} statistically significant causal relationships:")
    print("\nTop 10 by significance (A ⇒ B means A helps predict B):")

    for i, row in granger.head(10).iterrows():
        src = row['src']
        dst = row['dst']
        lag = int(row['lag_order'])
        pval = row['pvalue']

        significance = "***" if pval < 0.01 else "**" if pval < 0.025 else "*"
        print(f"  {i+1:2d}. {src:6s} ⇒ {dst:6s}  |  Lag: {lag}  |  p-value: {pval:.4f} {significance}")

    print("\n  Significance: *** p<0.01, ** p<0.025, * p<0.05")

def print_key_insights():
    """Print key insights and observations."""
    print("\n" + "=" * 70)
    print("💡 KEY INSIGHTS")
    print("=" * 70)

    insights = []

    # Top leader
    if not influence.empty:
        top_leader = influence.iloc[0]
        insights.append(f"🏆 {top_leader['ticker']} is the strongest market leader with an influence score of {top_leader['influence_score']:.2f}")

    # Strongest relationship
    if not xcorr.empty:
        strongest = xcorr.iloc[0]
        insights.append(f"🔗 Strongest lead-lag: {strongest['src']} → {strongest['dst']} ({int(strongest['best_lag'])} day lag, r={strongest['peak_xcorr']:.3f})")

    # Granger validation
    if not granger.empty:
        n_validated = len(granger)
        insights.append(f"✓ {n_validated} relationships statistically validated via Granger causality tests")
    else:
        insights.append(f"⚠ No relationships passed Granger causality validation (consider longer time series)")

    # Coverage
    leaders = influence[influence['influence_score'] > 0]['ticker'].tolist() if not influence.empty else []
    followers_only = [t for t in tickers if t not in leaders]
    if followers_only:
        insights.append(f"📉 Pure followers (no leading influence): {', '.join(followers_only)}")

    # Print all insights
    for insight in insights:
        print(f"\n  • {insight}")

    print("\n" + "=" * 70)
    print("✅ Analysis complete! Check charts/directed_lead_lag.png for visualization.")
    print("=" * 70 + "\n")

# Print all summaries
print_header()
print_market_leaders()
print_lead_lag_relationships()
print_granger_causality()
print_key_insights()

# File output confirmation
print("📁 Output files saved:")
print("   - data/lead_lag_edges.csv")
print("   - data/granger_edges.csv")
print("   - data/influence_scores.csv")
print("   - charts/directed_lead_lag.png")