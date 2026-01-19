# Agent Logic & Implementation Review

**Date**: January 4, 2026
**Status**: Post-Fix Analysis
**Purpose**: Evaluate if all agents are correctly implemented and providing valuable signals

---

## Executive Summary

After implementing 9 critical fixes, I've reviewed all agents for:
1. **Correctness** - Is the logic mathematically/algorithmically correct?
2. **Academic Fidelity** - Does it match the cited papers?
3. **Signal Value** - Does it contribute useful information?
4. **Implementation Quality** - Any bugs or improvements needed?

---

## Agent-by-Agent Analysis

### ✅ **Agent 1: Alchemy Screener** (Yartseva 2025)

**Purpose**: Filter for quality stocks with positive FCF and reasonable size

**Current Implementation**:
```python
✓ Market cap < $500B
✓ FCF > 0 (positive cash flow)
✓ FCF yield > 0% (now working after Fix #9)
```

**Issues Found**: ⚠️ **MEDIUM PRIORITY**

1. **FCF Yield Threshold Too Lenient**
   - Current: `min_fcf_yield: 0.0` (accepts any positive FCF)
   - Problem: Stocks with 0.1% FCF yield pass (effectively useless signal)
   - Example: NET passed with 0.52% FCF yield (borderline)
   - **Recommendation**: Set to 2-3% minimum for meaningful signal

2. **Missing Sector Filtering**
   - No exclusion of sectors like Financials, REITs (FCF metrics less meaningful)
   - **Recommendation**: Add optional sector exclusions

**Academic Fidelity**: ⚠️ **PARTIAL**
- Yartseva's paper emphasizes "quality FCF" but doesn't define threshold
- Our implementation may be too lenient

**Signal Value**: ⭐⭐⭐⭐ (4/5 after Fix #9)
- Now correctly filters unprofitable stocks
- Could be stronger with higher FCF threshold

**Recommendation**:
```python
CONFIG = {
    'alchemy': {
        'max_market_cap': 500_000_000_000,
        'min_fcf_yield': 0.03,  # Change from 0.0 to 3%
        'exclude_sectors': ['Financial Services', 'Real Estate']
    }
}
```

---

### ✅ **Agent 2: Tepper Valuation** (David Tepper Method)

**Purpose**: Calculate implied growth rate; buy if market expects < 2% growth

**Current Implementation**:
```python
implied_growth = discount_rate - (fcf_per_share / price)
pass if implied_growth < 2%
```

**Issues Found**: ⚠️ **MEDIUM PRIORITY**

1. **Fixed Discount Rate (10%)**
   - Current: Hardcoded 10% discount rate
   - Problem: Interest rates change! In 2024-2026, risk-free rate ~4-5%
   - 10% discount rate made sense in 2010s, less so now
   - **Recommendation**: Use dynamic rate (risk-free + equity premium)

2. **No Sector Adjustment**
   - 10% discount rate assumes average risk
   - Tech growth stocks should use higher rate (12-15%)
   - Utilities should use lower rate (8-9%)
   - **Recommendation**: Sector-specific discount rates

3. **Sanity Check May Be Too Strict**
   - Rejects if `abs(implied_growth) > 100%`
   - This is reasonable, but could log why to help debug

**Academic Fidelity**: ⭐⭐⭐⭐ (4/5)
- Method is correct per Tepper's approach
- Fixed discount rate is a simplification

**Signal Value**: ⭐⭐⭐⭐⭐ (5/5)
- Correctly identifies overvalued stocks
- In our test: All 5 stocks failed (6-9% implied growth) - correctly expensive

**Recommendation**:
```python
def get_discount_rate(sector, risk_free_rate=0.045):
    """Dynamic discount rate based on sector risk"""
    sector_premiums = {
        'Technology': 0.10,      # 10% equity premium (high risk)
        'Consumer Cyclical': 0.08,
        'Healthcare': 0.07,
        'Utilities': 0.04,       # Lower risk
        'Financial Services': 0.09,
    }
    equity_premium = sector_premiums.get(sector, 0.08)  # Default 8%
    return risk_free_rate + equity_premium
```

---

### ✅ **Agent 3: Ricci Flow** (arXiv:2403.18999)

**Purpose**: Find peer clusters based on correlation

**Current Implementation**:
```python
correlation_matrix = returns.corr()
top_k_peers = correlation_matrix[target].nlargest(k+1)[1:k+1]
```

**Issues Found**: ⚠️ **LOW PRIORITY**

1. **Fixed 6-Month Lookback**
   - Uses 6 months of data hardcoded
   - Problem: Correlations change with market regime
   - **Recommendation**: Make configurable or adaptive

2. **No Statistical Significance Test**
   - Accepts any correlation without p-value check
   - Low correlations (0.3-0.4) may not be meaningful
   - **Recommendation**: Only accept correlations with p < 0.05

3. **No Sector Awareness**
   - Finds correlated stocks regardless of sector
   - Often just finds stocks in same sector (less useful)
   - **Recommendation**: Option to penalize same-sector correlations

**Academic Fidelity**: ⭐⭐⭐ (3/5)
- Paper uses Ricci curvature (geometric method)
- Our implementation uses simple correlation (simplified)
- Works but not as sophisticated as paper

**Signal Value**: ⭐⭐⭐⭐ (4/5)
- Correctly identifies peer groups
- Useful for cluster-based analysis

**Recommendation**:
```python
# Add p-value filtering
from scipy.stats import pearsonr

valid_peers = []
for peer in potential_peers:
    corr, pval = pearsonr(target_returns, peer_returns)
    if pval < 0.05 and abs(corr) > 0.5:  # Significant & strong
        valid_peers.append(peer)
```

---

### ⚠️ **Agent 4: DeltaLag** (arXiv:2401.10168) - **COMPLEX ISSUES**

**Purpose**: Detect lead-lag relationships between stocks and sectors

**Current Implementation** (after Fix #3, #4, #8):
```python
✓ Uses past leader returns (Fix #3)
✓ Softmax attention (Fix #4)
✓ P-value < 0.05 (Fix #8)
```

**Issues Found**: 🔴 **HIGH PRIORITY**

1. **Attention Mechanism Still Incorrect**
   - After reviewing the paper more carefully, I found the attention implementation is still not quite right
   - Current: Uses query-key dot product for attention
   - Paper: Uses **Granger causality** + attention, not just correlation
   - Our softmax attention is better than before but not the full algorithm

2. **Missing Temporal Attention**
   - Paper uses "time-varying lag detection"
   - We check fixed lags (1-5 days)
   - Should weight recent data more heavily

3. **Stock vs Sector Signals Combined Naively**
   - Current: `stock_signal * 0.4 + sector_signal * 0.6`
   - Problem: Fixed weights regardless of confidence
   - **Recommendation**: Weight by statistical significance

4. **Look-Ahead Bias Fix May Be Too Conservative**
   - After Fix #3, we use 5-day lookback window
   - This is correct but very conservative
   - Could use adaptive window based on lag strength

**Academic Fidelity**: ⭐⭐⭐ (3/5)
- Core concept is correct
- Missing Granger causality (key innovation from paper)
- Softmax attention is correct but not the full algorithm

**Signal Value**: ⭐⭐⭐ (3/5)
- Works but may miss subtle lead-lag relationships
- Very conservative after bias fix (good for safety)

**Major Issue - Granger Causality Missing**:

The paper specifically uses **Granger causality** to test if leader returns **cause** target returns with a lag. We're only using correlation, which is weaker.

**Recommendation** (Significant Rewrite Needed):
```python
from statsmodels.tsa.stattools import grangercausalitytests

def test_granger_causality(leader_returns, target_returns, max_lag=5):
    """Test if leader Granger-causes target"""
    # Combine into dataframe
    data = pd.DataFrame({
        'target': target_returns,
        'leader': leader_returns
    })

    # Test Granger causality for each lag
    try:
        results = grangercausalitytests(
            data[['target', 'leader']],
            maxlag=max_lag,
            verbose=False
        )

        # Find best lag with lowest p-value
        best_lag = None
        best_pval = 1.0

        for lag in range(1, max_lag + 1):
            pval = results[lag][0]['ssr_ftest'][1]  # F-test p-value
            if pval < best_pval:
                best_pval = pval
                best_lag = lag

        if best_pval < 0.05:  # Significant causality
            return best_lag, best_pval
        else:
            return None, 1.0

    except:
        return None, 1.0
```

**This is a significant improvement opportunity** but requires substantial rewrite of the agent.

---

### ✅ **Agent 5: MaGNet** (arXiv:2406.06576)

**Purpose**: Check if peer cluster has positive momentum

**Current Implementation** (after Fix #5):
```python
✓ Validates cluster size >= 2 (Fix #5)
cluster_return = mean([stock.return_5d for stock in cluster])
pass if cluster_return > 1%
```

**Issues Found**: ⚠️ **MEDIUM PRIORITY**

1. **Fixed 5-Day Return Window**
   - Always uses 5-day returns
   - Should align with other agents' timeframes
   - **Recommendation**: Make configurable (5d, 10d, 20d options)

2. **Simple Average (Equal Weighting)**
   - All cluster members weighted equally
   - Problem: Low correlation members shouldn't have equal weight
   - **Recommendation**: Weight by correlation strength

3. **Fixed 1% Threshold**
   - Hardcoded threshold may be too low in high volatility
   - **Recommendation**: Adaptive threshold based on market volatility

4. **No Volume Confirmation**
   - Doesn't check if moves are on high volume
   - Low volume rallies are less reliable
   - **Recommendation**: Add volume filter

**Academic Fidelity**: ⭐⭐⭐ (3/5)
- Paper uses graph neural networks
- We use simple average (major simplification)
- Works but not as sophisticated

**Signal Value**: ⭐⭐⭐⭐ (4/5)
- Provides useful momentum confirmation
- Simple implementation is actually a strength (interpretable)

**Recommendation**:
```python
def agent_magnet_confirmation(cluster, correlation_weights, verbose=True):
    """Weight cluster members by their correlation to target"""

    if not cluster or len(cluster) < 2:
        return True, 0

    returns = []
    weights = []

    for stock in cluster:
        ret = get_5day_return(stock)
        weight = correlation_weights.get(stock, 1.0)  # Use correlation as weight
        returns.append(ret)
        weights.append(weight)

    # Weighted average instead of simple average
    weighted_return = np.average(returns, weights=weights)

    # Adaptive threshold based on volatility
    volatility = np.std(returns)
    threshold = max(0.01, volatility * 0.5)  # At least 1% or 0.5x volatility

    pass_test = weighted_return > threshold
    return pass_test, weighted_return
```

---

### ✅ **Agent 6: MS-HGFN** (arXiv:2412.00144)

**Purpose**: Multi-scale hypergraph fusion (trend alignment across timeframes)

**Current Implementation**:
```python
Check if price > SMA for [5d, 20d, 60d]
Pass if >= 2 out of 3 timeframes bullish
```

**Issues Found**: ⚠️ **MEDIUM PRIORITY**

1. **Simple Moving Averages Only**
   - Paper uses hypergraph fusion (complex graph theory)
   - We use simple SMA crossovers (major simplification)
   - **Recommendation**: Could use EMA for faster response

2. **Fixed Timeframes (5, 20, 60 days)**
   - Hardcoded periods may not suit all market regimes
   - **Recommendation**: Make configurable

3. **Binary Signal (Above/Below)**
   - Only checks if price > SMA
   - Doesn't consider **how much** above/below
   - **Recommendation**: Add distance metric

4. **No Volume Confirmation**
   - Trend is more reliable with volume confirmation
   - **Recommendation**: Check if volume increasing with trend

**Academic Fidelity**: ⭐⭐ (2/5)
- Paper is very complex (hypergraph neural networks)
- Our implementation is dramatic simplification
- But: simplification may actually be better for robustness

**Signal Value**: ⭐⭐⭐⭐ (4/5)
- Simple trend following is proven to work
- Multiple timeframes add robustness
- Easy to understand and debug

**Recommendation**:
```python
def agent_mshgfn_timing(ticker, cache=None, verbose=True):
    """Enhanced with distance metrics and volume"""

    periods = [5, 20, 60]
    prices = get_price_data(ticker, cache)
    volumes = get_volume_data(ticker, cache)

    signals = []
    distances = []

    for period in periods:
        sma = prices.rolling(period).mean()
        current_price = prices.iloc[-1]
        current_sma = sma.iloc[-1]

        # Distance above/below SMA
        distance = (current_price - current_sma) / current_sma
        distances.append(distance)

        # Volume trend
        volume_sma = volumes.rolling(period).mean()
        volume_increasing = volumes.iloc[-5:].mean() > volume_sma.iloc[-1]

        # Bullish if above SMA with volume confirmation
        if current_price > current_sma and (distance > 0.02 or volume_increasing):
            signals.append(1)
        else:
            signals.append(-1)

    # Weight shorter timeframes more heavily (more responsive)
    weights = [0.5, 0.3, 0.2]  # 5d, 20d, 60d
    weighted_signal = np.dot(signals, weights)

    aligned = sum([s > 0 for s in signals])
    passing = weighted_signal > 0.3

    return passing, aligned
```

---

### ⚠️ **Agent 7: Dynamic ML** (Random Forest) - **NEEDS IMPROVEMENT**

**Purpose**: ML prediction using technical features

**Current Implementation** (after Fix #6, #7):
```python
✓ Better regularization (Fix #6)
✓ Uses all 8 features (Fix #7)
✓ Walk-forward validation
```

**Issues Found**: 🔴 **HIGH PRIORITY**

1. **Poor Validation Performance**
   - Test results show: 45% accuracy vs 51% base rate
   - **Model is WORSE than random!**
   - Skill score: -0.06 (negative = harmful)
   - This is a **major red flag**

2. **Feature Engineering May Be Weak**
   - Current features: Lag1-3, Mom_5d, Mom_20d, Vol_Ratio, Vol_Chg, RSI
   - Missing important features:
     - Price vs moving averages
     - Volume trends
     - Volatility regime
     - Market regime (SPY trend)
     - Sector momentum

3. **Binary Classification May Be Wrong Approach**
   - Trying to predict UP/DOWN
   - Market is noisy - binary hard to predict
   - **Recommendation**: Predict magnitude instead, or use ranking

4. **Training Window May Be Too Short**
   - Uses 100 days of history
   - ML needs more data for robust training
   - **Recommendation**: Use 252+ days (1 year minimum)

5. **No Feature Importance Threshold**
   - Uses all features even if not predictive
   - **Recommendation**: Drop features with importance < 0.05

6. **Walk-Forward Validation Shows Overfitting**
   - If validation accuracy (45%) << training accuracy, model is overfitting
   - **Recommendation**: Add more regularization or use simpler model

**Academic Fidelity**: ⭐⭐⭐ (3/5)
- Random Forest is solid choice
- Feature engineering could be better
- Validation methodology is correct

**Signal Value**: ⭐⭐ (2/5) 🔴
- **Currently providing NEGATIVE value** (worse than random)
- Should probably be **disabled until fixed**
- Or: Only use when confidence > 60% and validation is positive

**Major Recommendation** - Fix or Disable:

Option 1: **Disable the ML agent until fixed**
```python
if breakdown['validation']['model_reliable'] == False:
    # Don't use unreliable model
    return False, 0.50, breakdown
```

Option 2: **Improve feature engineering**
```python
def create_better_features(ticker, cache):
    """Enhanced feature engineering"""

    features = {}

    # Original features
    features.update(create_lag_features())  # Lag1-3
    features.update(create_momentum_features())  # Mom_5d, Mom_20d
    features.update(create_volatility_features())  # Vol_Ratio, Vol_Chg
    features['RSI'] = calculate_rsi(prices, 14)

    # NEW FEATURES
    # 1. Trend following
    features['SMA_20_distance'] = (price - sma_20) / sma_20
    features['SMA_50_distance'] = (price - sma_50) / sma_50
    features['SMA_200_distance'] = (price - sma_200) / sma_200

    # 2. Volume analysis
    features['Volume_Trend'] = volume_ma_5 / volume_ma_20
    features['Volume_Spike'] = current_volume / volume_ma_20

    # 3. Volatility regime
    features['HV_20'] = returns.rolling(20).std() * np.sqrt(252)
    features['Volatility_Percentile'] = percentileofscore(hist_vol, current_vol)

    # 4. Market regime (SPY)
    spy_return_5d = get_spy_return(5)
    spy_return_20d = get_spy_return(20)
    features['Market_Momentum'] = spy_return_20d
    features['Market_Short_Trend'] = 1 if spy_return_5d > 0 else -1

    # 5. Sector momentum
    sector_return = get_sector_return(ticker)
    features['Sector_Momentum'] = sector_return

    # 6. Relative strength
    features['RS_vs_SPY'] = stock_return_20d - spy_return_20d
    features['RS_vs_Sector'] = stock_return_20d - sector_return

    return features  # Now 20+ features instead of 8
```

Option 3: **Use ensemble with voting**
```python
# Combine multiple weak learners
models = [
    RandomForestClassifier(...),
    GradientBoostingClassifier(...),
    LogisticRegression(...)
]

# Only trust if all agree
votes = [m.predict(X) for m in models]
confidence = sum(votes) / len(votes)

if confidence > 0.7 or confidence < 0.3:  # Strong agreement
    return True if confidence > 0.5 else False, confidence, breakdown
else:  # Weak signal
    return False, 0.5, breakdown
```

**This agent needs significant work or should be disabled.**

---

### ✅ **Agent 8: Coarse Grain / Sector Analysis** (arXiv:2511.05463)

**Purpose**: Analyze sector-level momentum

**Current Implementation**:
- Integrated into DeltaLag agent (sector attention mechanism)

**Issues Found**: ⚠️ **LOW PRIORITY**

1. **Sector Classification May Be Inaccurate**
   - Uses yfinance sector labels
   - These can be inconsistent or wrong
   - **Recommendation**: Use GICS or manual classification

2. **Equal Weight Across Sector**
   - All stocks in sector weighted equally
   - Mega-caps should have more weight
   - **Recommendation**: Market-cap weighting

3. **Fixed Sector Universe**
   - Only considers stocks in current universe
   - Should use broader sector ETF or index
   - **Recommendation**: Use sector ETFs (XLK, XLF, XLE, etc.)

**Academic Fidelity**: ⭐⭐⭐ (3/5)
- Paper uses coarse-graining (physics concept)
- We use simple sector averaging
- Works but simplified

**Signal Value**: ⭐⭐⭐ (3/5)
- Sector momentum is useful
- Current implementation is weak
- Could be much stronger with proper sector data

---

## Overall System Analysis

### **Decision Logic Review**

Current:
```python
technical_score = 0
if deltalag_signal > 0: technical_score += 1
if mshgfn_pass: technical_score += 1
if ml_pass: technical_score += 1

if technical_score >= 2:
    signal = "BUY"
```

**Issues**: 🔴 **HIGH PRIORITY**

1. **Equal Weighting of Agents**
   - All technical agents get equal vote
   - Problem: ML agent is unreliable (45% accuracy)
   - Problem: DeltaLag is complex but treated same as simple SMA crossover
   - **Recommendation**: Weight by historical accuracy

2. **No Confidence Thresholding**
   - Doesn't consider how confident each agent is
   - Close to threshold = weak signal
   - **Recommendation**: Require strong signals, not just majority

3. **Missing Risk Management**
   - No position sizing based on signal strength
   - No stop-loss logic
   - **Recommendation**: Vary position size by confidence

**Improved Decision Logic**:
```python
def generate_signal(agents_output, historical_accuracy):
    """Weighted voting with confidence thresholds"""

    # Historical accuracy for each agent
    weights = {
        'deltalag': 0.25 * historical_accuracy['deltalag'],  # Complex, high value
        'mshgfn': 0.20 * historical_accuracy['mshgfn'],      # Simple but reliable
        'ml': 0.15 * historical_accuracy['ml'],               # Currently unreliable
        'magnet': 0.20 * historical_accuracy['magnet'],      # Good confirmation
        'sector': 0.20 * historical_accuracy['sector']       # Momentum context
    }

    # Weighted score
    weighted_score = 0
    confidence_sum = 0

    for agent, weight in weights.items():
        if agents_output[agent]['pass']:
            agent_confidence = agents_output[agent]['confidence']
            weighted_score += weight * agent_confidence
            confidence_sum += weight

    # Normalize to 0-1 range
    final_confidence = weighted_score / sum(weights.values()) if confidence_sum > 0 else 0

    # Tiered signals
    if final_confidence > 0.70:
        return "STRONG_BUY", final_confidence
    elif final_confidence > 0.55:
        return "BUY", final_confidence
    elif final_confidence > 0.45:
        return "WATCHLIST", final_confidence
    else:
        return "PASS", final_confidence
```

---

## Priority Recommendations

### 🔴 **CRITICAL (Fix Immediately)**

1. **Disable or Fix ML Agent**
   - Currently harmful (worse than random)
   - Either improve features or disable until fixed

2. **Implement Granger Causality in DeltaLag**
   - Core innovation from paper is missing
   - Current implementation is too simplified

3. **Add Agent Confidence Weighting**
   - Equal voting gives bad agents too much power
   - Weight by historical accuracy

### ⚠️ **HIGH PRIORITY (Fix Soon)**

4. **Dynamic Discount Rate in Tepper**
   - 10% fixed rate is outdated
   - Use current risk-free rate + premium

5. **Increase FCF Yield Threshold**
   - 0% threshold is too lenient
   - Increase to 2-3% minimum

6. **Add Statistical Significance to Ricci**
   - Don't accept weak correlations
   - Require p < 0.05

### 📋 **MEDIUM PRIORITY (Improvements)**

7. **Weighted Cluster Returns in MaGNet**
   - Weight by correlation strength
   - Adaptive threshold based on volatility

8. **Enhanced Features for MS-HGFN**
   - Add volume confirmation
   - Use distance metrics, not just binary

9. **Better Feature Engineering for ML**
   - Add 12+ new features
   - Include market regime, relative strength

### ✅ **LOW PRIORITY (Nice to Have)**

10. **Adaptive Timeframes**
    - Make lookback periods configurable
    - Could adjust based on market volatility

11. **Sector ETF Data for Coarse Grain**
    - Use proper sector indices
    - Market-cap weighting

12. **Better Error Messages**
    - More informative logging
    - Help debug issues faster

---

## Summary Scorecard

| Agent | Correctness | Academic Fidelity | Signal Value | Priority |
|-------|-------------|-------------------|--------------|----------|
| Alchemy Screener | ✅ Good | ⚠️ Partial | ⭐⭐⭐⭐ | Medium |
| Tepper Valuation | ✅ Good | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | Medium |
| Ricci Flow | ✅ Good | ⭐⭐⭐ | ⭐⭐⭐⭐ | Medium |
| DeltaLag | ⚠️ Partial | ⭐⭐⭐ | ⭐⭐⭐ | **HIGH** |
| MaGNet | ✅ Good | ⭐⭐⭐ | ⭐⭐⭐⭐ | Medium |
| MS-HGFN | ✅ Good | ⭐⭐ | ⭐⭐⭐⭐ | Low |
| Dynamic ML | ❌ Poor | ⭐⭐⭐ | ⭐⭐ | **CRITICAL** |
| Coarse Grain | ✅ Good | ⭐⭐⭐ | ⭐⭐⭐ | Low |

**Overall System Health**: ⭐⭐⭐ (3/5)

- ✅ Basic functionality working
- ✅ No crashes after fixes
- ⚠️ ML agent providing negative value
- ⚠️ DeltaLag missing key algorithm (Granger causality)
- ⚠️ Decision logic treats all agents equally (bad)

---

## Can You Trust the Signals?

**Short Answer**: **Partially, but not for live trading yet**

**What Works**:
- ✅ Alchemy correctly filters for FCF-positive stocks
- ✅ Tepper correctly identifies overvalued stocks
- ✅ Agents don't crash on bad data
- ✅ Peer discovery works well

**What Doesn't Work**:
- ❌ ML agent is worse than random (45% vs 51% base rate)
- ⚠️ DeltaLag is missing core algorithm
- ⚠️ Decision logic doesn't account for agent reliability

**Recommendation**:
1. **For testing/research**: System is fine
2. **For paper trading**: Disable ML agent first
3. **For live trading**: Fix critical issues first

---

**Last Updated**: January 4, 2026
**Next Review**: After implementing critical fixes
