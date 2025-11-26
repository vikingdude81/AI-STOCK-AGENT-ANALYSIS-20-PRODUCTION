# AI Stock Agent Analysis System - Complete Documentation

## Overview
A production-ready 8-agent quantitative stock screening system that combines fundamental analysis, technical indicators, peer correlation analysis, machine learning, and multi-scale timing to identify investment opportunities in growth stocks.

## System Architecture

### Core Components
1. **Configuration System** (`CONFIG` dictionary)
   - Agent-specific threshold settings
   - Market regime parameters
   - Data retrieval settings
   - Fully customizable per agent

2. **8-Agent Pipeline**
   - Sequential screening with early exit on rejections
   - Each agent validates specific investment criteria
   - Detailed logging and rejection tracking
   - Final consensus scoring system

3. **Data Management**
   - YFinance API integration with proper parameters
   - Automatic data caching and error handling
   - Multi-asset data fetching with correlation analysis
   - Robust NaN handling with forward-fill

4. **Output System**
   - JSON serialization with timestamp
   - Detailed console reporting with insights
   - Buy signals, watchlist, and rejection tracking
   - Comprehensive statistics and reasoning

## Agent Details

### Agent 1: Alchemy Screen (Fundamental Filter)
**Purpose**: Initial fundamental screening based on 2025 academic research (Yartseva et al., arXiv:2511.05463)

**Key Metrics**:
- Market capitalization: $100M - $100B (allows mid-to-large growth stocks)
- Free cash flow yield: ≥0% (accepts unprofitable growth companies)
- Revenue growth: ≥0% (must show top-line expansion)
- Earnings growth: Monitored but not enforced for growth stocks

**Parameters**:
```python
'alchemy': {
    'min_market_cap': 100e6,
    'max_market_cap': 100e9,
    'min_fcf_yield': 0.00,
    'min_revenue_growth': 0.00
}
```

**Academic Foundation**: Based on coarse-grained correlation methodology that identifies stocks with hidden value through alternative fundamental metrics.

### Agent 2: Tepper Valuation (Reverse DCF)
**Purpose**: Reverse discounted cash flow analysis to assess market-implied growth expectations

**Status**: Optional for growth stocks (may lack positive FCF)

**Key Metrics**:
- Implied growth rate from current valuation
- Comparison against historical growth rates
- Risk-free rate: 4.0% (current environment)
- Equity risk premium: 8.0%

**Parameters**:
```python
'tepper': {
    'max_implied_growth': 0.30,
    'min_historical_growth': 0.10
}
```

**Note**: Warns when skipped rather than rejecting, acknowledging that high-growth stocks often sacrifice profitability for market share.

### Agent 3: Ricci Peers (Correlation Clustering)
**Purpose**: Identify peer groups through price correlation analysis over 60-day windows

**Key Metrics**:
- Pairwise correlation threshold: ≥0.60
- Cluster minimum size: 1 (allows standalone strong performers)
- Rolling 60-day price returns

**Parameters**:
```python
'ricci': {
    'correlation_threshold': 0.60,
    'min_cluster_size': 1,
    'lookback_days': 60
}
```

**Academic Foundation**: Based on lead-lag network effects in financial markets (Ricci 2024).

### Agent 4: DeltaLag (Lead-Lag Signals)
**Purpose**: Detect predictive relationships where peer stock movements forecast target stock behavior

**Key Metrics**:
- Random forest regression on lagged returns (1-3 day lags)
- Signal strength threshold: ≥0.5
- Feature importance analysis
- Volume change inclusion

**Parameters**:
```python
'deltalag': {
    'signal_threshold': 0.5,
    'max_lag': 3
}
```

**Note**: Returns 0.0 signal for isolated stocks, non-blocking.

### Agent 5: Magnet Confirmation (Network Risk)
**Purpose**: Critical risk management agent that validates sector-wide momentum

**Key Metrics**:
- Peer cluster 20-day average return
- Rejection threshold: < -1.5% cluster return
- Early warning system for sector weakness

**Parameters**:
```python
'magnet': {
    'cluster_return_threshold': -0.015
}
```

**Why It Matters**: Prevents buying stocks in declining sectors even if individual technical setup looks good. Responsible for most rejections (e.g., APPN rejected when peer DDOG declined -10.2%).

### Agent 6: MS-HGFN Timing (Multi-Scale Hierarchical)
**Purpose**: Multi-timeframe technical confirmation using 5-day, 20-day, and 60-day momentum

**Key Metrics**:
- Short trend: 5-day return > 2%
- Mid trend: 20-day return > 5%
- Long trend: 60-day return > 10%
- Volume force: Current volume > 20-day average volume

**Parameters**:
```python
'mshgfn': {
    'short_lookback': 5,
    'mid_lookback': 20,
    'long_lookback': 60,
    'short_threshold': 0.02,
    'mid_threshold': 0.05,
    'long_threshold': 0.10,
    'volume_threshold': 1.0
}
```

**Scoring**: 
- Pass (BUY): All 3 trends positive + volume force
- Watchlist: Partial alignment (e.g., 2 of 3 trends)
- Reject: No meaningful trends

### Agent 7: FinRS Risk (Market Regime Detection)
**Purpose**: Macro environment assessment using SPY (S&P 500) and VIX positioning

**Key Metrics**:
- SPY vs 200-day SMA position
- VIX current level
- Allocation sizing: 1.0 (FULL), 0.5 (CAUTIOUS), 0.1 (MINIMAL)
- Market status: FULL, CAUTIOUS, MINIMAL

**Parameters**:
```python
'finrs': {
    'spy_sma_period': 200,
    'vix_low_threshold': 20,
    'vix_high_threshold': 30
}
```

**Risk Management**:
- SPY above SMA + VIX < 20: FULL allocation (bull market)
- SPY above SMA + VIX > 30: CAUTIOUS (volatility spike)
- SPY below SMA: MINIMAL (bear market defense)

### Agent 8: Dynamic ML Vote (Machine Learning Confidence)
**Purpose**: Final validation using RandomForest on 60-day price momentum patterns

**Key Metrics**:
- Confidence threshold: ≥50%
- Training on 60-day lagged returns (1-3 day lags + volume change)
- Binary classification: UP (>0%) vs DOWN (≤0%)

**Parameters**:
```python
'dynamic_ml': {
    'confidence_threshold': 0.50,
    'lookback_days': 60
}
```

**Feature Engineering**:
- Lag1: T-1 day return
- Lag2: T-2 day return  
- Lag3: T-3 day return
- Vol_Chg: Volume percent change

**Note**: High ML confidence (>65%) on watchlist stocks indicates strong potential if technical setup aligns later.

## Signal Classification

### BUY Signals
**Requirements**:
1. Pass all 8 agents (or 7 if Tepper skipped)
2. Technical score ≥ 2 (MS-HGFN alignment + ML confidence)
3. Positive market regime (FinRS approval)

**Example**: 
```
TWLO - Software Infrastructure
✅ All agents passed
✅ MS-HGFN: 3.1%/9.6%/19.4% (strong uptrend)
✅ ML Confidence: 57.3%
Technical Score: 2/3
Position Size: 1.0 (FULL)
```

### WATCHLIST Signals
**Types**:

1. **Strong Watch** (Technical Score = 1):
   - Passed fundamentals and risk checks
   - High ML confidence (≥50%) OR single trend alignment
   - Awaiting complete technical setup
   - **Action**: Monitor daily for MS-HGFN alignment

2. **Monitoring** (Technical Score = 0):
   - Passed fundamentals and Magnet confirmation
   - Weak technical signals currently
   - Long-term structural quality
   - **Action**: Weekly review for regime change

**High-Priority Watchlist Examples**:
- `SOFI`: ML 70% (highest), trends misaligned (+4.4%/-13.5%/+10.0%)
- `SNOW`: ML 75% (very high), awaiting technical confirmation
- `MSTR`: ML 65%, monitoring recovery from -47.6% decline

### REJECTED Signals
**Common Reasons**:

1. **Network Confirmation Failure** (Agent 5):
   - Cluster return < -1.5%
   - Example: "APPN rejected: Peer DDOG down -10.2%"

2. **Fundamental Filter** (Agent 1):
   - Market cap out of range
   - Negative revenue growth
   - Efficiency concerns (pre-configuration)

3. **Timing Issues** (Agent 6):
   - All trends negative
   - No volume confirmation

**Analysis Value**: Rejections with strong fundamentals but weak technicals → watchlist candidates for regime change.

## Usage Guide

### Basic Execution
```bash
# Default: Growth stocks
python ai_stock_agent_analysis.py

# Value stocks (stricter fundamentals)
python ai_stock_agent_analysis.py value

# Full market scan (NASDAQ-100)
python ai_stock_agent_analysis.py scan

# Custom ticker list
python ai_stock_agent_analysis.py --tickers AAPL MSFT GOOGL
```

### Output Files
Generated JSON files include:
```
stock_analysis_YYYYMMDD_HHMMSS.json
```

**Structure**:
```json
{
  "timestamp": "ISO format",
  "buy_signals": [/* Array of buy candidates */],
  "watchlist": [/* Array of monitoring stocks */],
  "rejected": [/* Array with rejection reasons */],
  "market_conditions": {
    "position_size": 1.0,
    "status": "FULL"
  }
}
```

### Console Output Interpretation

**Header Statistics**:
```
📊 OVERALL STATISTICS:
   Stocks Scanned: 63
   Buy Signals: 1 (1.6%)      ← Selectivity indicator
   Watchlist: 45 (71.4%)       ← Pipeline efficiency
   Rejected: 17 (27.0%)        ← Quality control
```

**Buy Signal Details**:
```
1. TWLO - Technology | Software - Infrastructure
   Market Cap: $19.1B, Technical Score: 2/3
   ✅ MS-HGFN Timing: STRONG (3.1%/9.6%/19.4% all aligned)
   ✅ ML Confidence: 57.3%
   ✅ DeltaLag Signal: 0.00 (no peers)
   ⚠️  Tepper Valuation: Skipped (growth stock)
```

**Watchlist Tiers**:
```
🔸 STRONG WATCH (14 stocks):
   • SOFI: ML 70%, trends (+4.4%/-13.5%/+10.0%)
     → Monitor for mid-term reversal
   
   • SNOW: ML 75%, trends (-4.9%/-9.4%/+3.6%)
     → High conviction on recovery
```

**Rejection Analysis**:
```
❌ REJECTED STOCKS (17):
1. DDOG - Software Application | $55.6B
   Reason: Network weakness (Peer cluster -2.2%)
   Cluster: [APPN -10.2%]
   → Wait for sector stabilization
```

## Configuration Tuning

### For Aggressive Growth Hunting
```python
CONFIG = {
    'alchemy': {
        'max_market_cap': 200e9,  # Expand to mega-caps
        'min_fcf_yield': -0.10,   # Accept higher burn rates
    },
    'magnet': {
        'cluster_return_threshold': -0.05,  # More lenient sector check
    },
    'mshgfn': {
        'short_threshold': 0.00,  # Any positive momentum
        'mid_threshold': 0.00,
        'long_threshold': 0.00,
    },
}
```

### For Conservative Value
```python
CONFIG = {
    'alchemy': {
        'min_fcf_yield': 0.05,    # Require profitability
        'min_market_cap': 1e9,    # Mid-cap minimum
    },
    'tepper': {
        'max_implied_growth': 0.15,  # Reasonable expectations
    },
    'magnet': {
        'cluster_return_threshold': 0.00,  # Positive momentum only
    },
}
```

### For High-Volatility Markets
```python
CONFIG = {
    'finrs': {
        'vix_high_threshold': 25,  # Earlier caution
    },
    'mshgfn': {
        'volume_threshold': 1.5,   # Require strong volume
    },
    'dynamic_ml': {
        'confidence_threshold': 0.60,  # Higher conviction
    },
}
```

## Stock Universe Management

### Default Growth Universe (39 stocks)
Located in `get_growth_stocks()`:
```python
return [
    # High-growth retail/consumer
    'HIMS', 'CROX', 'ULTA', 'FIVE', 'ELF', 'CAVA', 'ONON', 'BIRD', 'BROS',
    
    # Digital platforms
    'DKNG', 'ROKU', 'TTD', 'SNAP', 'PINS',
    
    # Fintech
    'COIN', 'UPST', 'AFRM', 'HOOD', 'BILL',
    
    # Cloud/SaaS
    'MDB', 'ESTC', 'OKTA', 'VEEV', 'ZM', 'DOCU', 'PATH',
    'PAYC', 'DUOL', 'DASH', 'SOFI', 'DDOG', 'NET', 'ZS',
    'SNOW', 'TWLO', 'APPN', 'PLTR', 'CRWD'
]
```

### Adding Custom Watchlist
```python
def get_growth_stocks():
    base = [ /* existing stocks */ ]
    
    # Your custom additions
    user_watchlist = [
        'TSLA', 'UBER', 'NFLX',  # User picks from TradingView
        'NVDA', 'AMD', 'MSFT',   # Tech megacaps
        'MSTR', 'ASTS', 'OKLO',  # High-conviction speculative
    ]
    
    # Combine and deduplicate
    return list(set(base + user_watchlist))
```

### Value Stock Universe
Located in `get_value_stocks()`:
- Financial institutions (JPM, BAC, GS)
- Energy (XOM, CVX)
- Industrials (CAT, BA)
- Healthcare (JNJ, PFE)

### Full Market Scan
Uses `get_nasdaq100_tickers()` for broad coverage.

## Troubleshooting

### Common Warnings (Fixed)

1. **YFinance FutureWarning**: ✅ Fixed with `auto_adjust=True`
2. **Pandas DeprecationWarning**: ✅ Fixed with `.ffill()` before `.pct_change()`
3. **Sklearn UserWarning**: ✅ Fixed with explicit feature names
4. **JSON TypeError**: ✅ Fixed with numpy bool conversion

### Data Issues

**Ticker Download Failures**:
```python
# Automatic handling in code
if df is None or df.empty:
    print(f"⚠️ Failed to download data for {ticker}")
    continue
```

**Solution**: Remove delisted tickers (e.g., 'SQ' was removed from universe).

**NaN Values**:
```python
# Forward-fill before percent change calculations
df['Close'].ffill().pct_change()
```

### Performance Optimization

**For Large Universes**:
```python
# Add to CONFIG
'data': {
    'max_workers': 10,  # Parallel downloads
    'cache_days': 1,    # Reduce API calls
}
```

**Memory Management**:
```python
# Process in batches
batch_size = 20
for i in range(0, len(universe), batch_size):
    batch = universe[i:i+batch_size]
    results.extend(process_batch(batch))
```

## Academic References

1. **Alchemy Methodology**
   - Yartseva et al. (2025)
   - arXiv:2511.05463
   - "Coarse-grained correlation approach to stock screening"

2. **Network Effects**
   - Ricci (2024)
   - "Lead-lag relationships in equity markets"

3. **Multi-Scale Analysis**
   - MS-HGFN framework
   - Hierarchical time series decomposition

4. **Machine Learning in Finance**
   - Random Forest for price prediction
   - Feature engineering best practices

## System Evolution

### Version History

**v1.0 (Initial)**:
- 8-agent pipeline established
- Basic console output
- Value stock focus

**v2.0 (Growth Optimized)**:
- Relaxed Alchemy parameters for growth stocks
- Made Tepper optional
- Added user watchlist support

**v3.0 (Production Ready)**:
- Fixed all deprecation warnings
- Enhanced summary with detailed insights
- Comprehensive rejection analysis
- Added peer network details
- JSON serialization fixes

### Future Enhancements

**Planned Features**:
1. Automated scheduling (cron jobs)
2. Email/SMS alerts for buy signals
3. Historical backtesting module
4. Portfolio optimization integration
5. Real-time price monitoring
6. Interactive dashboard (Streamlit)

**Research Integration**:
1. Sentiment analysis from news/social media
2. Options flow analysis
3. Institutional ownership tracking
4. Short interest monitoring

## Support & Maintenance

### Regular Updates Required

**Weekly**:
- Review market regime (FinRS status)
- Check watchlist for technical setups

**Monthly**:
- Update stock universe (new IPOs, delistings)
- Review rejection reasons for threshold tuning

**Quarterly**:
- Backtest parameter performance
- Academic research integration
- Code optimization

### Contact & Contribution

**Issues**: Document unexpected behavior with:
- Full error message
- Configuration used
- Stock universe
- Market date/time

**Feature Requests**: Describe:
- Use case
- Expected behavior
- Priority level

## Legal & Disclaimer

**NOT FINANCIAL ADVICE**: This system is for educational and research purposes only. All investment decisions carry risk. Past performance does not guarantee future results.

**Data Sources**: Yahoo Finance data subject to their terms of service.

**Academic Use**: Cite relevant papers when using methodologies in research.

**License**: MIT (or specify your license)

---

## Quick Start Checklist

- [ ] Install dependencies: `pip install yfinance pandas numpy scikit-learn`
- [ ] Run default scan: `python ai_stock_agent_analysis.py`
- [ ] Review console output for buy signals
- [ ] Check JSON file for detailed data
- [ ] Add your watchlist tickers to `get_growth_stocks()`
- [ ] Configure thresholds in `CONFIG` for your strategy
- [ ] Set up automated scheduling (optional)
- [ ] Monitor watchlist for technical setups

**System Status**: ✅ Production Ready
**Last Updated**: November 24, 2025
**Total Stocks Analyzed**: 63 (39 base + 24 user)
**Active Buy Signals**: 1 (TWLO)
**Watchlist**: 45 stocks
**Pipeline Selectivity**: 1.6% buy rate (institutional-grade quality control)
