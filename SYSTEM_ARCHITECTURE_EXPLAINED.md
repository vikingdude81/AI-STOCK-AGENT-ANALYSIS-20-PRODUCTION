# AI Stock Agent Analysis - System Architecture Explained

**How Your Base System Works (Without Ollama)**

---

## 🎯 **IMPORTANT: Your System Works Independently**

**YES - Your system works completely separately from Ollama!**

The Guilford Lattice integration is **100% OPTIONAL**. Your existing pipeline runs independently and doesn't require Ollama at all. The integration simply adds an additional layer on top when you choose to use it.

---

## 📊 Base System Architecture (Without Ollama)

Your system is a **multi-agent quantitative analysis pipeline** that uses:
- ✅ **Pure Python logic** (no LLMs required)
- ✅ **Yahoo Finance API** (yfinance) for market data
- ✅ **Scikit-learn** for machine learning (Random Forest)
- ✅ **Pandas/NumPy** for numerical analysis
- ✅ **Mathematical algorithms** from academic papers

### How It Works

```
Step 1: Data Collection
    ↓
[Yahoo Finance API] → Downloads stock data for universe
    ↓
[DataCache] → Stores data to avoid redundant API calls
    ↓
Step 2: Agent Pipeline (Sequential Processing)
    ↓
[Agent 1: Alchemy Screener] → Filters by market cap & FCF yield
    ↓
[Agent 2: Tepper Valuation] → Calculates implied growth rate
    ↓
[Agent 3: Ricci Flow] → Builds correlation clusters
    ↓
[Agent 4: DeltaLag] → Analyzes lead-lag relationships
    ↓
[Agent 5: MaGNet] → Checks cluster momentum
    ↓
[Agent 6: MS-HGFN] → Multi-scale hypergraph fusion
    ↓
[Agent 7: Dynamic ML] → Random Forest prediction
    ↓
[Agent 8: Coarse Grain] → Sector-level analysis
    ↓
Step 3: Decision Engine (Pure Logic)
    ↓
[Score Calculation] → Count how many agents agree
    ↓
[Signal Generation] → BUY if score >= 2/3 agents
    ↓
Output: BUY/WATCHLIST signals
```

---

## 🤖 How Each Agent Works (No AI/LLMs)

### **Agent 1: Alchemy Screener**
**Paper**: Yartseva (2025)
**Logic**: Pure mathematical filtering

```python
# Pseudocode (simplified)
for stock in universe:
    market_cap = get_market_cap(stock)
    fcf_yield = free_cash_flow / market_cap

    if market_cap < $500B and fcf_yield > 0:
        PASS → Send to next agent
    else:
        REJECT
```

**What it does**: Filters out mega-cap stocks and those without positive free cash flow.

---

### **Agent 2: Tepper Valuation**
**Source**: David Tepper's methodology
**Logic**: Reverse DCF calculation

```python
# Pseudocode
price = current_stock_price
fcf_per_share = free_cash_flow / shares_outstanding
discount_rate = 10%  # Required return

# Calculate what growth rate is "priced in"
implied_growth = solve_for_g(price, fcf_per_share, discount_rate)

if implied_growth < 2%:  # Stock is cheap
    PASS → "Undervalued"
else:
    REJECT → "Overpriced"
```

**What it does**: Determines if the stock is trading cheaply relative to its cash flows.

---

### **Agent 3: Ricci Flow (Correlation Clustering)**
**Paper**: arXiv:2403.18999
**Logic**: Mathematical graph theory

```python
# Pseudocode
returns_matrix = calculate_returns(all_stocks, period="6mo")
correlation_matrix = compute_correlations(returns_matrix)

# Find stocks that move together
for target_stock in candidates:
    similar_stocks = find_top_k_correlated(target_stock, k=5)
    cluster = [target_stock] + similar_stocks

    return cluster  # Stocks that trade together
```

**What it does**: Groups stocks that move together (like SNOW, NET, DDOG all being SaaS).

---

### **Agent 4: DeltaLag (Lead-Lag Network)**
**Paper**: arXiv:2401.10168
**Logic**: Time series causality analysis

```python
# Pseudocode
for leader_stock in market_leaders:
    for lag in [1, 2, 3, 4, 5 days]:
        # Check if leader's move predicts target's move
        correlation = correlate(
            leader_returns[:-lag],
            target_returns[lag:]
        )

        if correlation > threshold:
            attention_score = calculate_attention(correlation, lag)

            if attention_score > 1.0:
                return "LEADER SHOWS BULLISH SIGNAL"
```

**What it does**: Checks if "leader" stocks (like AAPL, MSFT) moved up 1-5 days ago, predicting target stock will follow.

---

### **Agent 5: MaGNet (Cluster Momentum)**
**Paper**: arXiv:2406.06576
**Logic**: Graph neural network concept (implemented mathematically)

```python
# Pseudocode
cluster_return = mean([stock.return_5d for stock in cluster])

if cluster_return > +1%:
    return "BULLISH - Cluster momentum positive"
elif cluster_return < -1%:
    return "BEARISH - Cluster momentum negative"
else:
    return "NEUTRAL"
```

**What it does**: Checks if the whole peer group is moving up or down together.

---

### **Agent 6: MS-HGFN (Multi-Scale Hypergraph Fusion)**
**Paper**: arXiv:2412.00144
**Logic**: Multi-timeframe alignment

```python
# Pseudocode
periods = [5 days, 20 days, 60 days]
trends = []

for period in periods:
    sma = simple_moving_average(stock, period)

    if price > sma:
        trends.append(1)  # Bullish
    else:
        trends.append(-1)  # Bearish

aligned = count([t for t in trends if t == 1])

if aligned >= 2:  # At least 2/3 timeframes bullish
    return "PASS - Trends aligned"
```

**What it does**: Checks if the stock is above its moving averages on multiple timeframes.

---

### **Agent 7: Dynamic ML (Random Forest)**
**Logic**: Machine learning prediction

```python
# Pseudocode
features = [
    rsi_14,
    momentum_5d,
    volume_ratio,
    price_vs_sma_50,
    price_vs_sma_200,
    volatility_30d
]

# Train on historical data
model = RandomForestClassifier(n_estimators=30)
model.fit(historical_features, historical_returns)

# Predict
prediction = model.predict([current_features])
confidence = model.predict_proba([current_features])

if prediction == "UP" and confidence > 0.55:
    return "PASS - ML predicts upside"
```

**What it does**: Uses machine learning to predict if the stock will go up based on technical indicators.

---

### **Agent 8: Coarse Grain (Sector Analysis)**
**Paper**: arXiv:2511.05463
**Logic**: Sector-level momentum

```python
# Pseudocode
sector = get_sector(stock)  # e.g., "Technology"
sector_stocks = GICS_SECTORS[sector]

sector_return = mean([s.return_5d for s in sector_stocks])

if sector_return > 0:
    return "SECTOR BULLISH"
else:
    return "SECTOR BEARISH"
```

**What it does**: Checks if the entire sector is performing well.

---

## ⚙️ Decision Engine Logic (No AI)

```python
# This is the core decision logic - pure Python!

score = 0

# Count how many technical agents say "BUY"
if agent_deltalag == "BULLISH":
    score += 1

if agent_mshgfn == "PASS":
    score += 1

if agent_ml == "PASS":
    score += 1

# Generate signal based on consensus
if score >= 2:  # At least 2 out of 3 agents agree
    return "BUY"
else:
    return "WATCHLIST"  # Not enough confirmation
```

**Decision Rule**:
- ✅ **BUY** if at least **2 out of 3** technical agents agree
- ⏸️ **WATCHLIST** if only 1 or 0 agents agree

---

## 🔄 Running Without Ollama

Your system runs completely independently:

```python
# File: ai_stock_agent_analysis.py

# This is your ORIGINAL system - NO LLMs, NO Ollama needed!
from ai_stock_agent_analysis import run_full_pipeline

# Run the analysis
results = run_full_pipeline(
    universe='growth',
    verbose=True,
    save_results=True
)

# Get BUY signals
buy_signals = results['buy_signals']

# Each signal contains:
for signal in buy_signals:
    print(f"Ticker: {signal['ticker']}")
    print(f"Technical Score: {signal['technical_score']}/3")
    print(f"Sector: {signal['screening_data']['sector']}")
    print(f"Signal: {signal['signal']}")  # "BUY"
```

**Output Example**:
```
****** BUY SIGNAL GENERATED: HIMS ******
Size: 15.0% of Allocation
Rationale: Value + 2/3 Technical Agents Agree
************************************************************

Agents that agreed:
- DeltaLag: BULLISH (attention score: 1.35)
- MS-HGFN: PASS (2/3 timeframes aligned)
- Dynamic ML: PASS (confidence: 62%)
```

---

## 🆚 With vs Without Guilford Lattice

### **WITHOUT Guilford Lattice** (Original System)

```
Input: Stock ticker
    ↓
8 Agents run sequentially
    ↓
Decision Engine counts votes
    ↓
Output: BUY/WATCHLIST
```

**Pros**:
- ✅ Fast (5-10 seconds per stock)
- ✅ No external dependencies (just Python libraries)
- ✅ Deterministic (same input = same output)
- ✅ No internet required (once data is downloaded)

**Limitations**:
- ❌ No memory of past analyses
- ❌ No contrarian perspective (bear case)
- ❌ No natural language reasoning
- ❌ Can't detect contradictions between agents

---

### **WITH Guilford Lattice** (Optional Enhancement)

```
Input: Stock ticker
    ↓
Memory: Retrieve past analyses (ChromaDB)
    ↓
8 Agents run (same as before)
    ↓
Divergent Thinking: LLM generates bear case
    ↓
Synthesis: LLM combines all outputs
    ↓
Output: BUY/WATCHLIST + bear case + memory context
```

**Pros**:
- ✅ All original benefits
- ✅ Memory of past analyses
- ✅ Bear case generation
- ✅ Contradiction detection
- ✅ Natural language explanations

**Limitations**:
- ❌ Slower (15-30 seconds per stock due to LLM)
- ❌ Requires Ollama running
- ❌ Non-deterministic (LLM can vary)

---

## 🎚️ How to Use Each Mode

### Mode 1: Original System (No Ollama)

```python
# Just use your existing script!
from ai_stock_agent_analysis import run_full_pipeline

results = run_full_pipeline(universe='growth')
```

**Use this when**:
- You want fast analysis
- You don't have Ollama installed
- You trust the quantitative signals
- You're running on a resource-constrained system

---

### Mode 2: With Guilford Lattice (Ollama Required)

```python
from guilford_integration import StockAnalysisWithLattice

# Initialize with Ollama
analyzer = StockAnalysisWithLattice(ollama_model="llama3.2")

# Run enhanced analysis
result = analyzer.analyze_stock("HIMS")

# Access enhanced fields
print(result.signal)          # BUY (from original agents)
print(result.bear_case)       # LLM-generated contrarian view
print(result.memory_context)  # Past analyses of HIMS
```

**Use this when**:
- You want deeper insights
- You have Ollama installed and running
- You want to track outcomes and build memory
- You want natural language explanations

---

## 📝 Code Flow Example

### Original System (No Ollama)

```python
# File: ai_stock_agent_analysis.py (line 2200-2420)

def run_full_pipeline(universe='growth', verbose=True):
    # 1. Get stock list
    tickers = get_custom_universe(universe)  # ["HIMS", "CAVA", ...]

    # 2. Download data
    cache = DataCache()
    cache.prefetch(tickers)

    # 3. Screen for candidates
    candidates = agent_alchemy_screen(tickers, cache)

    # 4. For each candidate, run 8 agents
    for stock in candidates:
        # Agent 2: Valuation
        tepper_pass, implied_growth = agent_tepper_valuation(stock, cache)

        # Agent 3: Find peers
        peers = agent_ricci_peers(stock, tickers, cache)

        # Agent 4: Lead-lag
        lag_signal, attention = agent_deltalag(stock, market_leaders)

        # Agent 5: Cluster momentum
        magnet_pass = agent_magnet_confirmation(peers)

        # Agent 6: Multi-timeframe
        timing_pass, aligned = agent_mshgfn_timing(stock, cache)

        # Agent 7: ML prediction
        ml_pass, confidence = agent_dynamic_ml_vote(stock, cache)

        # Agent 8: Sector analysis
        sector_pass = agent_coarse_grain(stock, cache)

        # DECISION ENGINE (Pure logic - no AI)
        score = 0
        if lag_signal > 0: score += 1
        if timing_pass: score += 1
        if ml_pass: score += 1

        if score >= 2:  # 2/3 agents agree
            signal = "BUY"
        else:
            signal = "WATCHLIST"

    return results
```

**NO LLMs ANYWHERE** - Just Python, math, and scikit-learn!

---

## 🧮 Mathematical Foundation

Your agents are based on these academic papers:

1. **Alchemy Screener**: Yartseva (2025) - FCF yield methodology
2. **Tepper Valuation**: David Tepper's reverse DCF
3. **Ricci Flow**: arXiv:2403.18999 - Correlation clustering
4. **DeltaLag**: arXiv:2401.10168 - Lead-lag networks
5. **MaGNet**: arXiv:2406.06576 - Graph neural networks
6. **MS-HGFN**: arXiv:2412.00144 - Multi-scale hypergraphs
7. **Dynamic ML**: Scikit-learn Random Forest
8. **Coarse Grain**: arXiv:2511.05463 - Sector analysis

**All implemented in pure Python - no AI/LLMs required!**

---

## 🎯 Summary

### Your Original System (No Ollama Needed)

- ✅ **8 quantitative agents** using math & machine learning
- ✅ **Pure Python** - no LLMs, no external AI services
- ✅ **Fast** - processes stocks in 5-10 seconds each
- ✅ **Deterministic** - same input = same output
- ✅ **Production-ready** - used as-is for trading

### Guilford Lattice (Optional Add-on)

- ✅ **Wraps your existing system** - doesn't replace it
- ✅ **Adds LLM reasoning** - bear cases, memory, synthesis
- ✅ **100% optional** - your original system still works independently
- ✅ **Easy to toggle** - use `guilford_integration.py` when you want it

---

## 🔧 Quick Reference

**Run without Ollama** (original system):
```python
from ai_stock_agent_analysis import run_full_pipeline
results = run_full_pipeline(universe='growth')
```

**Run with Ollama** (enhanced system):
```python
from guilford_integration import StockAnalysisWithLattice
analyzer = StockAnalysisWithLattice(ollama_model="llama3.2")
result = analyzer.analyze_stock("HIMS")
```

**Both work!** Choose based on your needs.

---

**Last Updated**: January 4, 2026
**Version**: 1.0.0
