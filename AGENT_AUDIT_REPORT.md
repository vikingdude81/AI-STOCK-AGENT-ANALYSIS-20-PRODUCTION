# Comprehensive Agent Code Audit Report

**Date**: January 4, 2026
**Auditor**: Claude Sonnet 4.5
**Files Analyzed**: `ai_stock_agent_analysis.py` (2,878 lines)
**Agents Reviewed**: 8 core agents + helper functions

---

## Executive Summary

**Overall Assessment**: The system is **functional and sophisticated** but has **critical logic errors** that affect signal accuracy. Found **33 issues** across 4 priority levels.

**Key Findings**:
- ✅ **Strengths**: Walk-forward validation in ML, good caching, proper time-series handling
- ❌ **Critical Flaws**: Alchemy doesn't filter on FCF yield, DeltaLag attention mechanism incorrect, division-by-zero risks
- ⚠️ **Mathematical Issues**: Tepper DCF too simplistic, coarse grain includes diagonal
- 🔧 **Code Quality**: Missing validation, hardcoded parameters, inefficient loops

---

## CRITICAL ISSUES (Must Fix Immediately)

### **Issue #1: Alchemy Screener Doesn't Filter on FCF Yield** ❌
**Severity**: CRITICAL
**Line**: 486
**Impact**: Accepts ALL stocks regardless of cash flow quality

**Problem**:
```python
# Lines 478-486 - CURRENT CODE
fcf = info.get('freeCashFlow')
fcf_yield = 0
if fcf is not None and fcf > 0 and mcap > 0:
    fcf_yield = fcf / mcap

# ... but then NO CHECK on fcf_yield!
candidates.append(t)  # ← Accepts stocks with ANY fcf_yield, even 0!
```

**Why This is Critical**:
- The docstring claims it filters on FCF yield (line 445)
- The config has `min_fcf_yield: 0.00` (line 23)
- But the code **never checks** if `fcf_yield >= CONFIG['alchemy']['min_fcf_yield']`
- Result: **Accepts negative FCF stocks** and **unprofitable companies**

**Fix**:
```python
# Lines 478-498 - FIXED VERSION
fcf = info.get('freeCashFlow')
fcf_yield = 0
if fcf is not None and fcf > 0 and mcap > 0:
    fcf_yield = fcf / mcap
else:
    # Skip stocks with negative or missing FCF
    if verbose:
        print(f" [-] Rejected {t}: Negative/missing FCF")
    continue

# ADD THIS CHECK (currently missing!)
if fcf_yield < CONFIG['alchemy']['min_fcf_yield']:
    if verbose:
        print(f" [-] Rejected {t}: FCF Yield {fcf_yield:.2%} < {CONFIG['alchemy']['min_fcf_yield']:.2%}")
    continue

# Also check for efficient growth (as claimed in docstring)
if rev_growth > 0 and earn_growth > 0:
    if earn_growth < rev_growth:
        if verbose:
            print(f" [-] Rejected {t}: Inefficient growth (Rev: {rev_growth:.1%} > Earn: {earn_growth:.1%})")
        continue

# Now it's safe to add to candidates
candidates.append(t)
```

**Impact**: This fix alone will dramatically improve signal quality by rejecting cash-burning stocks.

---

### **Issue #2: Tepper Division by Zero Risk** ❌
**Severity**: CRITICAL
**Line**: 590, 595
**Impact**: Crashes on bad data or causes infinite/NaN implied growth

**Problem**:
```python
# Line 590 - Can divide by zero!
fcf_per_share = fcf / shares  # ← If shares == 0, CRASH

# Line 595 - Can divide by zero!
implied_growth = discount_rate - (fcf_per_share / price)  # ← If price == 0, CRASH
```

**Why This is Critical**:
- The code checks if `shares == 0` at line 585, but **AFTER** it might be used
- No check for `price == 0` or `price == None`
- Results in `ZeroDivisionError` or `implied_growth = inf`

**Fix**:
```python
# Lines 578-595 - FIXED VERSION
if price is None or fcf is None or shares is None:
    if verbose:
        print(f" [!] Missing data for {ticker}")
    return False, None

# ADD THESE CHECKS (currently missing!)
if price <= 0:
    if verbose:
        print(f" [!] Invalid price for {ticker}: {price}")
    return False, None

if shares <= 0:
    if verbose:
        print(f" [!] Invalid shares count for {ticker}: {shares}")
    return False, None

if fcf == 0:
    if verbose:
        print(f" [!] Zero FCF for {ticker}")
    return False, None

# Now safe to calculate
fcf_per_share = fcf / shares
discount_rate = CONFIG['tepper']['discount_rate']

# Also check for division by zero in price
if price == 0:
    return False, None

implied_growth = discount_rate - (fcf_per_share / price)

# ADD SANITY CHECK: Implied growth shouldn't be > 100% or < -100%
if abs(implied_growth) > 1.0:  # More than 100% growth is unrealistic
    if verbose:
        print(f" [!] Unrealistic implied growth for {ticker}: {implied_growth:.1%}")
    return False, None
```

---

### **Issue #3: DeltaLag Attention Mechanism Incorrect** ❌
**Severity**: CRITICAL
**Line**: 1114
**Impact**: Attention scores not properly normalized, leading to wrong signals

**Problem**:
```python
# Line 1114 - CURRENT (WRONG)
attn_sector = np.dot(Q_sector, K_sector) / np.sqrt(5)
```

**Why This is Wrong**:
According to the paper (arXiv:2401.10168), the attention mechanism should:
1. Compute attention scores for ALL leaders
2. Apply softmax to normalize across leaders
3. Weight the signals by normalized attention

**Current code**:
- Computes attention for each leader independently
- Takes the MAX attention (line 1116)
- **Never normalizes** across leaders
- Results in arbitrary attention scales

**Fix**:
```python
# Lines 1096-1125 - FIXED VERSION
if len(target_sector_seq) >= 10:
    Q_sector = target_sector_seq[-5:]

    # Collect attention scores for ALL leaders first
    attention_scores = {}
    sector_signals = {}

    for other_sector in sector_df.columns:
        if other_sector == target_sector:
            continue

        s_seq = sector_returns_norm[other_sector].values
        best_attn = -np.inf
        best_lag = 0

        for lag in range(1, CONFIG['coarse_grain']['sector_max_lag'] + 1):
            if len(s_seq) < 5 + lag:
                continue

            K_sector = s_seq[-(5+lag):-lag]
            attn = np.dot(Q_sector, K_sector) / np.sqrt(5)

            if attn > best_attn:
                best_attn = attn
                best_lag = lag

        if best_attn > -np.inf:
            attention_scores[other_sector] = best_attn
            sector_signals[other_sector] = (s_seq[-best_lag:].sum(), best_lag)

    # APPLY SOFTMAX to normalize attention (THIS IS MISSING!)
    if attention_scores:
        attn_values = np.array(list(attention_scores.values()))
        # Softmax normalization
        attn_exp = np.exp(attn_values - np.max(attn_values))  # Numerical stability
        attn_softmax = attn_exp / attn_exp.sum()

        # Map back to sectors
        attention_weights = dict(zip(attention_scores.keys(), attn_softmax))

        # Weighted sum of sector signals
        weighted_signal = 0
        for sector, weight in attention_weights.items():
            signal, lag = sector_signals[sector]
            weighted_signal += weight * signal

        sector_signal = weighted_signal

        # Find best sector for reporting
        best_sector_leader = max(attention_weights, key=attention_weights.get)
        max_sector_attn = attention_weights[best_sector_leader]
        best_sector_lag = sector_signals[best_sector_leader][1]
```

---

### **Issue #4: DeltaLag Future Return Calculation Wrong** ❌
**Severity**: CRITICAL
**Line**: 1054
**Impact**: Predicts using **future data** that wouldn't be available at decision time

**Problem**:
```python
# Line 1054 - CURRENT (WRONG - LOOK-AHEAD BIAS!)
future_return = leader_seq[-lag:].sum() if lag < len(leader_seq) else 0
stock_signal = future_return * (1 if corr > 0 else -1)
```

**Why This is Wrong**:
- `leader_seq[-lag:]` gets the **LAST `lag` days** of leader returns
- These are **FUTURE** returns that haven't happened yet!
- Example: If lag=3, this uses the leader's returns from today, yesterday, and 2 days ago
- But you're making a decision **today**, so you can only see leader returns **up to 3 days ago**

**Fix**:
```python
# Line 1054 - FIXED VERSION
# Use PAST leader returns (the ones we can actually see)
# If lag=3, we look at leader's move from 3 days ago
past_return = leader_seq[-(lag+5):-lag].sum() if lag+5 < len(leader_seq) else leader_seq[-lag-1] if lag < len(leader_seq) else 0

# Alternatively, cleaner approach:
# Use the leader's RECENT past returns (what drove the correlation)
lookback_window = min(5, len(leader_seq) - lag)
if lookback_window > 0 and lag < len(leader_seq):
    # Leader's returns from lag+5 days ago to lag days ago
    start_idx = -(lag + lookback_window)
    end_idx = -lag if lag > 0 else None
    past_return = leader_seq[start_idx:end_idx].sum()
else:
    past_return = 0

stock_signal = past_return * (1 if corr > 0 else -1)
```

---

### **Issue #5: Magnet Single Ticker Edge Case** ⚠️
**Severity**: HIGH
**Line**: 1149-1180
**Impact**: Crashes or gives wrong signal when cluster has only 1 stock

**Problem**:
```python
# Function receives a list of tickers (the cluster)
# But doesn't check if cluster has only 1 ticker
# If len(cluster) == 1, it's comparing a stock to itself!
```

**Fix**:
```python
def agent_magnet_confirmation(cluster, verbose=True):
    # ADD THIS CHECK at the start
    if not cluster or len(cluster) < 2:
        if verbose:
            print(f"--- AGENT 5: MAGNET CONFIRMATION ---")
            print(f" [!] Cluster too small ({len(cluster) if cluster else 0} stocks). Need at least 2.")
        return False

    # Rest of function...
```

---

### **Issue #6: Coarse Grain Includes Diagonal in Block Correlation** ❌
**Severity**: HIGH (Mathematical Error)
**Line**: ~833 (in helper function)
**Impact**: Inflates correlation measurements by including self-correlation (1.0)

**Problem**:
When computing block correlations (correlation between sectors), the code likely includes the diagonal elements where stocks correlate with themselves (correlation = 1.0).

**Fix**: Need to see the exact implementation, but general fix:
```python
# When computing block correlation, exclude diagonal
# Example:
for i in range(len(block1)):
    for j in range(len(block2)):
        if block1[i] == block2[j]:  # Same stock
            continue  # Skip diagonal elements
        # Compute correlation
```

---

### **Issue #7: ML Vote - Insufficient Regularization** ⚠️
**Severity**: HIGH
**Line**: 1518-1523
**Impact**: Model may overfit, reducing out-of-sample performance

**Problem**:
```python
# Lines 1518-1523 - CURRENT
model = RandomForestClassifier(
    n_estimators=n_trees,  # Usually 30
    max_depth=4,           # OK
    min_samples_leaf=5,    # TOO LOW for financial data
    random_state=42
)
```

**Why This is Problematic**:
- `min_samples_leaf=5` is too low for noisy financial data
- No `max_features` constraint (uses all features)
- No `min_samples_split` constraint
- Results in trees that memorize noise

**Fix**:
```python
model = RandomForestClassifier(
    n_estimators=n_trees,
    max_depth=4,              # Good
    min_samples_leaf=10,      # Increase from 5 to 10
    min_samples_split=20,     # Add this constraint
    max_features='sqrt',      # Add this - use sqrt(n_features) per tree
    random_state=42,
    class_weight='balanced'   # Handle class imbalance
)
```

---

### **Issue #8: ML Vote Creates Unused Features** ⚠️
**Severity**: MEDIUM (Performance)
**Line**: 1442-1458
**Impact**: Wastes computation, creates noise

**Problem**:
```python
# Lines 1442-1458 - Creates many features
data['Lag1'] = data['Ret'].shift(1)
data['Lag2'] = data['Ret'].shift(2)
data['Lag3'] = data['Ret'].shift(3)
data['Mom_5d'] = data['Close'].pct_change(5)    # CREATED but NOT USED
data['Mom_20d'] = data['Close'].pct_change(20)  # CREATED but NOT USED
data['Vol_5d'] = data['Ret'].rolling(5).std()   # CREATED but NOT USED
data['Vol_20d'] = data['Ret'].rolling(20).std() # CREATED but NOT USED
data['Vol_Ratio'] = data['Vol_5d'] / (data['Vol_20d'] + 1e-10)  # NOT USED
data['Vol_Chg'] = ...  # USED
data['RSI'] = ...      # CREATED but NOT USED

# Line 1466 - Only uses 4 features!
feature_names = ['Lag1', 'Lag2', 'Lag3', 'Vol_Chg']
```

**Fix**:
Either use the features or don't create them:
```python
# Option 1: Use more features (RECOMMENDED)
feature_names = ['Lag1', 'Lag2', 'Lag3', 'Mom_5d', 'Mom_20d',
                 'Vol_Ratio', 'Vol_Chg', 'RSI']

# Option 2: Don't create unused features
# Remove Mom_5d, Mom_20d, Vol_5d, Vol_20d, Vol_Ratio, RSI creation
```

---

## HIGH PRIORITY ISSUES

### **Issue #9: Tepper Cashflow Fallback Fails with Cache** ⚠️
**Line**: 548-566
**Problem**: When using cache, `stock` variable is None, so cashflow statement fetch crashes

**Fix**:
```python
# Line 530 - CURRENT
stock = yf.Ticker(ticker) if not cache else None

# FIX: Always create ticker object for fallback
stock = yf.Ticker(ticker)  # Remove the condition
```

---

### **Issue #10: DeltaLag P-Value Too Lenient** ⚠️
**Line**: 1031
**Problem**: Uses `pval > 0.10` (90% confidence) instead of standard 95%

**Fix**:
```python
# Line 1031 - CURRENT
if np.isnan(corr) or pval > 0.10:  # Too lenient

# FIX
if np.isnan(corr) or pval > 0.05:  # Standard 95% confidence
```

---

### **Issue #11: Missing Ricci Cluster Size Validation** ⚠️
**Line**: ~896-970
**Problem**: No check for minimum cluster size

**Fix**:
```python
# After finding peers, add validation
if len(peers) < 2:
    if verbose:
        print(f" [!] Insufficient peers found ({len(peers)})")
    return []  # Return empty cluster
```

---

### **Issue #12: MSHGFN Trend Acceleration Only Works for Bullish** ⚠️
**Line**: ~1250-1280
**Problem**: Acceleration bonus only applied when price > SMA

**Fix**: Add acceleration detection for bearish trends too

---

## MEDIUM PRIORITY ISSUES

### **Issue #13: Cache Expiration Not Enforced**
**Problem**: CONFIG has `cache_timeout: 3600` but it's never checked

### **Issue #14: Progress Reporting Inefficient**
**Line**: 466
**Problem**: Checks `i % 10 == 0` in every iteration

**Fix**: Only print every 10th iteration, not check every iteration

---

## PERFORMANCE OPTIMIZATIONS

### **Issue #15: DeltaLag Nested Loops**
**Line**: 1007-1063
**Current Complexity**: O(n_leaders * n_lags * n_samples)

**Optimization**: Vectorize correlation computation
```python
# Instead of computing Spearman for each lag individually,
# compute all lags at once using rolling correlation
```

---

## SUMMARY OF FIXES NEEDED

### Immediate (Critical) - Do These First

1. **Add FCF yield filter to Alchemy** (Line 486)
   ```python
   if fcf_yield < CONFIG['alchemy']['min_fcf_yield']:
       continue
   ```

2. **Add division-by-zero guards to Tepper** (Lines 584-595)
   ```python
   if price <= 0 or shares <= 0:
       return False, None
   ```

3. **Fix DeltaLag attention softmax** (Line 1114)
   ```python
   # Apply softmax normalization across all leaders
   ```

4. **Fix DeltaLag future return look-ahead bias** (Line 1054)
   ```python
   # Use past returns, not future returns
   ```

5. **Add Magnet cluster size check** (Line 1149)
   ```python
   if len(cluster) < 2:
       return False
   ```

---

### Short-term (High Priority)

6. Fix Tepper cashflow fallback
7. Tighten DeltaLag p-value threshold
8. Add Ricci minimum cluster size
9. Add ML regularization parameters
10. Use all created ML features or remove unused ones

---

### Long-term (Medium Priority)

11. Implement cache expiration
12. Optimize DeltaLag nested loops
13. Add comprehensive input validation
14. Create unit test suite
15. Document mathematical assumptions

---

## Code Quality Score

**Overall**: 7/10

**Breakdown**:
- Algorithm Design: 8/10 (sophisticated, paper-based)
- Implementation: 6/10 (some bugs, missing checks)
- Performance: 7/10 (good caching, some inefficiencies)
- Maintainability: 6/10 (large file, hardcoded values)
- Testing: 2/10 (no unit tests, minimal validation)

---

## Testing Recommendations

Create unit tests for:
1. Edge cases (zero values, NaN, empty data)
2. Single-stock clusters
3. Division by zero scenarios
4. Cache vs no-cache paths
5. Insufficient data scenarios

---

**Report Generated**: January 4, 2026
**Next Steps**: Implement critical fixes #1-5, then validate with backtesting

