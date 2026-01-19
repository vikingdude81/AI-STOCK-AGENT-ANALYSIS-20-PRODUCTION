# OpenBB Quick Start

**Phase 1 & 2 Complete!** ✅

---

## 🚀 Quick Test

```bash
python test_openbb_integration.py
```

Expected: 4/4 tests pass

---

## 💻 Basic Usage

```python
from ai_stock_agent_analysis import DataCache, agent_openbb_fundamental_analyst

# Create cache with OpenBB
cache = DataCache(use_openbb=True)

# Run fundamental analysis
passed, score, details = agent_openbb_fundamental_analyst('AAPL', cache, verbose=True)

print(f"Quality Score: {score:.1%}")
print(f"Passed: {passed}")
```

---

## 🔑 Get API Key (Recommended)

1. Visit: https://site.financialmodelingprep.com/
2. Sign up (free)
3. Get API key
4. Add to environment:

```bash
export FMP_API_KEY="your_key_here"
```

Or in Python:
```python
import os
os.environ['FMP_API_KEY'] = 'your_key_here'
```

---

## 📊 What Agent 10 Analyzes

1. **Revenue Growth** - CAGR + consistency
2. **Margin Trends** - Expanding/stable/declining
3. **Balance Sheet** - Debt levels
4. **Cash Flow** - FCF growth
5. **Returns** - ROIC/ROE

**Score**: 0-100% (pass = 60%+)

---

## ✅ System Status

- OpenBB SDK: ✅ Installed
- DataCache: ✅ Enhanced
- Agent 10: ✅ Ready
- Tests: ✅ 4/4 passing

**Note**: Agent 10 returns 0% without FMP API key (but doesn't break anything)

---

## 📚 Full Docs

- Integration plan: `OPENBB_INTEGRATION_PLAN.md`
- Complete summary: `OPENBB_PHASE_1_2_COMPLETE.md`

---

**Status**: Production ready (get API key for full power!)
