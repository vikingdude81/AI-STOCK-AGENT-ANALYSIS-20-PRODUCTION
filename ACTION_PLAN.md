# Action Plan: Critical Agent Improvements

**Status**: Post-9-Fix Analysis
**Date**: January 4, 2026

---

## TL;DR

After fixing 9 bugs, I found **2 critical issues** that need immediate attention:

1. 🔴 **ML Agent is broken** (45% accuracy vs 51% base rate = worse than random)
2. 🔴 **DeltaLag missing core algorithm** (should use Granger causality, not just correlation)

Plus **6 high-priority improvements** that would significantly boost performance.

---

## Critical Issues (Fix Before Live Trading)

### 🔴 Issue #1: ML Agent Provides Negative Value

**Problem**:
- Validation accuracy: 45%
- Base rate (random): 51%
- **Model is WORSE than flipping a coin**

**Evidence**:
```
Validation Accuracy: 45.0% (base rate: 51.0%)
Skill Score: -0.06 (UNRELIABLE)
```

**Options**:

**Option A: Disable It (Quick Fix)**
```python
# In agent_dynamic_ml_vote, line ~1640
if breakdown['validation']['model_reliable'] == False:
    if verbose:
        print(" [!] Model unreliable - returning neutral vote")
    return False, 0.50, breakdown  # Neutral vote
```

**Option B: Fix It (Takes Time)**
- Add 12+ new features (market regime, relative strength, etc.)
- Increase training data to 252+ days
- Use ensemble methods
- **Estimated effort**: 4-8 hours

**Recommendation**: Do Option A now, Option B later

---

### 🔴 Issue #2: DeltaLag Missing Granger Causality

**Problem**:
- Paper (arXiv:2401.10168) uses **Granger causality** to test lead-lag
- We only use **correlation** (much weaker test)
- Missing the core innovation of the paper

**What's Granger Causality?**
- Tests if past values of X help predict Y (beyond Y's own past)
- Standard method in econometrics for causal relationships
- More rigorous than simple correlation

**Fix**:
```python
from statsmodels.tsa.stattools import grangercausalitytests

def find_lead_lag_with_granger(target, leaders, max_lag=5):
    """Use Granger causality instead of correlation"""

    for leader in leaders:
        # Test if leader Granger-causes target
        data = pd.DataFrame({
            'target': target_returns,
            'leader': leader_returns
        })

        results = grangercausalitytests(
            data[['target', 'leader']],
            maxlag=max_lag,
            verbose=False
        )

        # Find best lag
        for lag in range(1, max_lag + 1):
            pval = results[lag][0]['ssr_ftest'][1]
            if pval < 0.05:  # Significant causality
                # Calculate signal using this lag
                ...
```

**Estimated effort**: 2-3 hours

---

## High Priority Improvements

### ⚠️ #3: Increase FCF Yield Threshold

**Current**: Accepts any positive FCF (0.0% threshold)
**Problem**: NET passed with 0.52% FCF yield (nearly useless signal)
**Fix**: Increase to 2-3%

**One-line fix**:
```python
# Line 98 in config
'min_fcf_yield': 0.03,  # Change from 0.0 to 3%
```

**Impact**: Stronger quality filter

---

### ⚠️ #4: Dynamic Discount Rate in Tepper

**Current**: Fixed 10% discount rate
**Problem**: Interest rates change! Current risk-free ~4-5%, not 2-3%
**Fix**: Use dynamic rate

```python
def get_discount_rate(sector):
    risk_free = 0.045  # Current 10-year Treasury
    equity_premiums = {
        'Technology': 0.10,
        'Healthcare': 0.07,
        'Utilities': 0.04,
    }
    return risk_free + equity_premiums.get(sector, 0.08)
```

**Impact**: More accurate valuations

---

### ⚠️ #5: Weight Agents by Historical Accuracy

**Current**: All agents get equal vote (1 point each)
**Problem**: ML agent (45% accurate) counts same as Tepper (reliable)
**Fix**: Weight by past performance

```python
# Track historical accuracy
agent_weights = {
    'deltalag': 0.25,  # If historically 60% accurate
    'mshgfn': 0.20,    # If historically 55% accurate
    'ml': 0.10,        # If historically 45% accurate (low weight!)
}

weighted_score = sum(weight for agent, weight in agent_weights.items() if agent_passed)
```

**Impact**: Better signals, bad agents can't override good ones

---

### ⚠️ #6: Add P-Value Filter to Ricci Flow

**Current**: Accepts any correlation
**Problem**: Weak correlations (0.3-0.4) not statistically significant
**Fix**: Only accept p < 0.05

```python
from scipy.stats import pearsonr

for peer in potential_peers:
    corr, pval = pearsonr(target_returns, peer_returns)
    if pval < 0.05 and abs(corr) > 0.5:  # Significant & strong
        valid_peers.append(peer)
```

**Impact**: Higher quality peer groups

---

### ⚠️ #7: Weighted Cluster Returns in MaGNet

**Current**: Simple average of all peer returns
**Problem**: All peers weighted equally regardless of correlation
**Fix**: Weight by correlation strength

```python
# Weight by correlation to target
weights = [correlations[target][peer] for peer in cluster]
weighted_return = np.average(returns, weights=weights)
```

**Impact**: More accurate cluster momentum

---

### ⚠️ #8: Add statsmodels Dependency

**Needed for**: Granger causality test (Issue #2)

```bash
pip install statsmodels
```

---

## Recommended Implementation Order

### Phase 1: Quick Wins (30 minutes)
1. ✅ **Disable ML agent** until fixed (1 line of code)
2. ✅ **Increase FCF threshold** to 3% (1 line of code)
3. ✅ **Install statsmodels** for Granger tests (1 command)

### Phase 2: Medium Priority (2-4 hours)
4. **Implement Granger causality** in DeltaLag
5. **Dynamic discount rate** in Tepper
6. **P-value filter** in Ricci Flow

### Phase 3: Advanced (4-8 hours)
7. **Weighted agent voting** system
8. **Fix ML agent** with better features
9. **Weighted cluster returns** in MaGNet

---

## Testing After Fixes

After each phase, run:

```bash
# Verify no regressions
python test_fixes.py

# Test on real data
python test_pipeline_run.py
```

Expected improvements:
- **Phase 1**: Signal quality +10-15% (remove harmful ML)
- **Phase 2**: Signal quality +15-20% (better lead-lag detection)
- **Phase 3**: Signal quality +10-15% (better decision making)

**Total expected improvement: 35-50%**

---

## Can You Trade With Current System?

### ✅ **YES for Paper Trading**
- Disable ML agent first
- Use as one input among many
- Don't bet the farm

### ❌ **NO for Live Trading**
- ML agent actively harmful
- DeltaLag not implementing paper correctly
- Need to track agent accuracy first

### ⚠️ **MAYBE for Research**
- Good for backtesting
- Can identify promising candidates
- Manual review recommended

---

## Bottom Line

**Your system has good bones** but needs 2 critical fixes:

1. **Disable ML agent** (or fix it properly)
2. **Add Granger causality** to DeltaLag

After those fixes, the system will be much more reliable. The other improvements are worthwhile but not blockers.

**Total effort to get production-ready**: 4-6 hours

---

**Last Updated**: January 4, 2026
**Priority**: HIGH
**Status**: Awaiting decision on implementation
