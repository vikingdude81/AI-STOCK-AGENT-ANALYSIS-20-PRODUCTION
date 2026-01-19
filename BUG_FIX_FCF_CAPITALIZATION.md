# Critical Bug Fix: FCF Capitalization

**Date**: January 4, 2026
**Priority**: CRITICAL
**Status**: FIXED

---

## Bug Description

**Issue**: The Alchemy screening agent was always rejecting ALL stocks as having "missing FCF" even when FCF data was available.

**Root Cause**: Incorrect capitalization of the yfinance field name.

---

## Technical Details

### The Problem

The code was looking for `'freeCashFlow'` (capital 'F') but yfinance returns `'freeCashflow'` (lowercase 'f').

```python
# WRONG (capital F)
fcf = info.get('freeCashFlow')  # Always returns None!

# CORRECT (lowercase f)
fcf = info.get('freeCashflow')  # Returns actual FCF value
```

### Impact

This bug caused:
1. **100% false rejection rate** - All stocks were rejected as having no FCF
2. **Alchemy filter completely broken** - Never passed any candidates
3. **Pipeline couldn't generate any signals** - No stocks made it past screening

---

## Locations Fixed

Fixed in 5 locations in `ai_stock_agent_analysis.py`:

1. **Line 478** - Alchemy Screener
2. **Line 552** - Tepper Valuation
3. **Line 717** - Value Scoring function
4. **Line 2915** - Pipeline function
5. **Line 128** - FMP API fallback

---

## Before Fix

```
================================================================================
STEP 2: ALCHEMY SCREENING (Filter by FCF & Size)
================================================================================

--- AGENT 1: ALCHEMY SCREENING ---
 [i] Scanning 12 stocks...
 [-] Rejected HIMS: Negative or missing FCF (FCF: None)
 [-] Rejected CAVA: Negative or missing FCF (FCF: None)
 [-] Rejected NET: Negative or missing FCF (FCF: None)
 [-] Rejected DDOG: Negative or missing FCF (FCF: None)
 [i] Progress: 10/12 scanned...
 [-] Rejected UBER: Negative or missing FCF (FCF: None)
 [-] Rejected SNOW: Negative or missing FCF (FCF: None)
 [i] Alchemy Complete: 0/12 passed  ← NO STOCKS PASSED!
```

---

## After Fix

```
================================================================================
STEP 2: ALCHEMY SCREENING (Filter by FCF & Size)
================================================================================

--- AGENT 1: ALCHEMY SCREENING ---
 [i] Scanning 12 stocks...
 [+] Passed Alchemy: HIMS (FCF Yield: 2.6%, MCap: $7.6B)
 [-] Rejected CAVA: Negative or missing FCF (FCF: -15788500)  ← Correctly rejected (negative FCF)
 [+] Passed Alchemy: NET (FCF Yield: 0.5%, MCap: $68.7B)
 [+] Passed Alchemy: DDOG (FCF Yield: 1.8%, MCap: $46.9B)
 [i] Progress: 10/12 scanned...
 [+] Passed Alchemy: UBER (FCF Yield: 3.9%, MCap: $172.8B)
 [+] Passed Alchemy: SNOW (FCF Yield: 1.7%, MCap: $74.2B)
 [i] Alchemy Complete: 5/12 passed  ← FILTERING WORKS!
```

**Results**:
- HIMS: FCF Yield 2.57% ✓
- NET: FCF Yield 0.52% ✓
- DDOG: FCF Yield 1.79% ✓
- UBER: FCF Yield 3.93% ✓
- SNOW: FCF Yield 1.73% ✓

---

## Verification

We can verify the fix worked by checking actual FCF values from yfinance:

```python
import yfinance as yf

stock = yf.Ticker('HIMS')
info = stock.info

print('freeCashflow' in info)    # True
print('freeCashFlow' in info)    # False!

print(info['freeCashflow'])      # 195340624
print(info.get('freeCashFlow'))  # None (doesn't exist!)
```

**Confirmed**: yfinance uses lowercase 'f': `'freeCashflow'`

---

## Why This Bug Existed

Looking at the yfinance documentation and API:
- Older versions may have used `'freeCashFlow'` (capital F)
- Current version uses `'freeCashflow'` (lowercase f)
- No deprecation warning when the field name changed
- Code was never tested with real yfinance data

---

## Lessons Learned

1. **Always verify API field names** - Don't assume capitalization
2. **Test with real data** - Unit tests should use actual yfinance responses
3. **Log when fields are missing** - Would have caught this earlier
4. **Use constants for field names** - Reduces typo risk

---

## Additional Fix

Also fixed line 128 which was trying to calculate FCF from per-share values:

```python
# BEFORE (complicated and wrong)
'fcf': latest.get('freeCashFlowPerShare', 0) * latest.get('numberOfShares', 0),

# AFTER (simple and correct)
'fcf': latest.get('freeCashflow', 0),  # yfinance provides total FCF directly
```

**Note**: yfinance already provides total FCF - no need to calculate it.

---

## Testing

After fix, ran full pipeline test:

### Alchemy Results:
- **Total**: 12 stocks
- **Passed**: 5 stocks (41.7%)
- **Rejected by size**: 6 stocks (mega-caps > $500B)
- **Rejected by FCF**: 1 stock (CAVA with negative FCF)

### Mid-cap stocks that passed:
1. HIMS - $7.6B market cap, 2.57% FCF yield ✓
2. NET - $68.7B market cap, 0.52% FCF yield ✓
3. DDOG - $46.9B market cap, 1.79% FCF yield ✓
4. UBER - $172.8B market cap, 3.93% FCF yield ✓
5. SNOW - $74.2B market cap, 1.73% FCF yield ✓

### Large-caps filtered (correctly):
- AAPL - $4.0T (too large)
- MSFT - $3.5T (too large)
- GOOGL - $3.8T (too large)
- META - $1.6T (too large)
- NVDA - $4.6T (too large)
- TSLA - $1.5T (too large)

**Conclusion**: Filter is working correctly now!

---

## Fix #9 Added to List

This becomes **Fix #9** in addition to the original 8 fixes:

| Fix | Description | Status |
|-----|-------------|--------|
| Fix #1 | Alchemy FCF Filter | ✓ Complete |
| Fix #2 | Tepper Division Guards | ✓ Complete |
| Fix #3 | DeltaLag Look-Ahead Bias | ✓ Complete |
| Fix #4 | DeltaLag Attention Softmax | ✓ Complete |
| Fix #5 | Magnet Cluster Check | ✓ Complete |
| Fix #6 | ML Regularization | ✓ Complete |
| Fix #7 | ML Feature Usage | ✓ Complete |
| Fix #8 | P-Value Threshold | ✓ Complete |
| **Fix #9** | **FCF Field Capitalization** | **✓ Complete** |

---

## Recommendation

**Update Tests**: The test suite should be updated to verify FCF filtering actually works with real data, not just check for exceptions.

**Add to documentation**: This should be noted in the FIXES_IMPLEMENTED.md document.

---

**Last Updated**: January 4, 2026
**Severity**: CRITICAL
**Status**: FIXED ✓
