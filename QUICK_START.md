# Quick Start Guide

**Get up and running in 5 minutes**

---

## Run Tests (Verify Everything Works)

```bash
cd "C:\Users\akbon\OneDrive\Documents\GitHub\AI-STOCK-AGENT-ANALYSIS-20-PRODUCTION\AI-STOCK-AGENT-ANALYSIS-20-PRODUCTION"
python test_fixes.py
```

**Expected**: `6/6 tests passed (100%)`

---

## Run Basic Analysis (No Ollama)

```python
from ai_stock_agent_analysis import run_full_pipeline

# Analyze growth stocks
results = run_full_pipeline(universe='growth', verbose=True)

# Get BUY signals
for signal in results['buy_signals']:
    print(f"{signal['ticker']}: {signal['signal']}")
```

---

## Run Enhanced Analysis (With Ollama)

```python
from guilford_integration import StockAnalysisWithLattice

# Initialize
analyzer = StockAnalysisWithLattice(ollama_model="llama3.2")

# Analyze single stock
result = analyzer.analyze_stock("HIMS")
print(f"Signal: {result.signal}")
print(f"Bear Case: {result.bear_case}")
```

---

## Test Individual Agents

```python
from ai_stock_agent_analysis import (
    agent_alchemy_screen,
    agent_tepper_valuation,
    agent_ricci_peers,
    agent_deltalag,
    agent_magnet_confirmation,
    agent_mshgfn_timing,
    agent_dynamic_ml_vote,
    DataCache
)

# Setup
tickers = ['AAPL', 'MSFT', 'GOOGL']
cache = DataCache()
cache.prefetch(tickers, verbose=False)

# Test Alchemy Screener
candidates, data = agent_alchemy_screen(tickers, cache=cache, verbose=True)
print(f"Passed: {len(candidates)}/{len(tickers)}")

# Test Tepper Valuation
tepper_pass, growth = agent_tepper_valuation('AAPL', cache=cache, verbose=True)
print(f"Tepper: {tepper_pass}, Implied Growth: {growth:.2%}")

# Test Ricci Peers
peers = agent_ricci_peers('AAPL', tickers, cache=cache, verbose=True)
print(f"Peers: {peers}")

# Test DeltaLag
signal = agent_deltalag('AAPL', ['MSFT', 'GOOGL'], verbose=True)
print(f"DeltaLag Signal: {signal:.2f}")

# Test Magnet
magnet_pass, cluster_return = agent_magnet_confirmation(peers, verbose=True)
print(f"Magnet: {magnet_pass}, Return: {cluster_return:.2%}")

# Test MS-HGFN
timing_pass, aligned = agent_mshgfn_timing('AAPL', cache=cache, verbose=True)
print(f"MS-HGFN: {timing_pass}, Aligned: {aligned}/3")

# Test ML Vote
ml_pass, confidence, breakdown = agent_dynamic_ml_vote('AAPL', cache=cache, verbose=True)
print(f"ML: {ml_pass}, Confidence: {confidence:.1%}")
```

---

## Custom Stock Universe

```python
from ai_stock_agent_analysis import run_full_pipeline

# Define your own universe
custom_tickers = ['HIMS', 'CAVA', 'NET', 'DDOG', 'SNOW']

results = run_full_pipeline(
    universe='custom',
    custom_tickers=custom_tickers,
    verbose=True
)
```

---

## Check Configuration

```python
from ai_stock_agent_analysis import CONFIG

# View current settings
print("Alchemy Settings:")
print(f"  Max Market Cap: ${CONFIG['alchemy']['max_market_cap']/1e9:.0f}B")
print(f"  Min FCF Yield: {CONFIG['alchemy']['min_fcf_yield']:.1%}")

print("\nTepper Settings:")
print(f"  Discount Rate: {CONFIG['tepper']['discount_rate']:.1%}")
print(f"  Max Implied Growth: {CONFIG['tepper']['max_implied_growth']:.1%}")

print("\nML Settings:")
print(f"  Min Samples Leaf: {CONFIG['ml']['min_samples_leaf']}")
print(f"  Min Samples Split: {CONFIG['ml']['min_samples_split']}")
print(f"  Max Features: {CONFIG['ml']['max_features']}")
```

---

## Documentation Quick Links

| Document | Purpose |
|----------|---------|
| `PROJECT_STATUS.md` | Overall project status |
| `TESTING_COMPLETE.md` | Test results summary |
| `FIXES_IMPLEMENTED.md` | Detailed fix documentation |
| `AGENT_AUDIT_REPORT.md` | Comprehensive agent audit |
| `SYSTEM_ARCHITECTURE_EXPLAINED.md` | How system works |
| `QUICK_FIX_GUIDE.md` | Copy-paste fix instructions |
| `GUILFORD_INTEGRATION_GUIDE.md` | Ollama integration guide |

---

## Common Commands

### Run full analysis:
```bash
python ai_stock_agent_analysis.py
```

### Run tests:
```bash
python test_fixes.py
```

### Initialize Guilford memory:
```bash
cd guilford_lattice
python -m guilford_lattice.memory.init_db
```

### Check installed packages:
```bash
pip list | grep -E "(yfinance|pandas|numpy|scikit|chromadb|ollama)"
```

---

## Troubleshooting

### No candidates pass Alchemy:
- Use mid-cap stocks (market cap < $500B)
- Example: HIMS, CAVA, NET, DDOG

### Missing data errors:
- Normal - system handles gracefully
- Add FMP_API_KEY for better coverage

### Ollama not found:
- Base system works without Ollama!
- Only needed for enhanced analysis

---

## Next Steps

1. Run tests to verify: `python test_fixes.py`
2. Try with mid-cap stocks: `['HIMS', 'CAVA', 'NET', 'DDOG']`
3. Review signals and make decisions
4. Monitor performance over time

---

**Status**: System is production ready!

All 8 fixes implemented and tested ✓
