# AI Stock Agent Analysis

## Overview
8-Agent Quantitative Stock Analysis Pipeline based on 2025 Academic Research. This system uses multiple AI "agents" to screen, analyze, and generate trading signals for stocks.

## Project Structure
```
.
├── main.py                          # Main entry point
├── ai_stock_agent_analysis.py       # Core 8-agent analysis pipeline
├── replit_runner.py                 # Scheduled runner with alerts
├── scheduler.py                     # Alternative scheduler
├── backtest_stock_agents.py         # Backtesting functionality
├── quick_test.py                    # Quick test script
└── AI_STOCK_AGENT_SYSTEM_DOCUMENTATION.md  # Full system docs
```

## The 8 Agents
1. **Alchemy Screener** - Filters for small/mid cap, high FCF yield, efficient growth
2. **Tepper Valuation** - Reverse DCF to find implied growth rate
3. **Coarse Grain** - Sector-level correlation analysis (arXiv:2511.05463)
4. **Ricci Flow** - Peer group detection using geometric curvature
5. **MaGNet Confirmation** - Network effect validation
6. **DeltaLag Signal** - Lead-lag relationship detection
7. **MS-HGFN Timing** - Multi-scale trend alignment
8. **Dynamic ML Vote** - Machine learning confirmation

## Usage (Console Output)

```bash
# Default growth stocks analysis
python main.py

# Specific scans
python main.py growth    # Growth stocks
python main.py value     # Value stocks
python main.py tech      # Tech sector
python main.py scan      # Full market scan

# Custom tickers
python main.py AAPL MSFT NVDA

# Quick scan
python main.py quick AAPL TSLA
```

## Stock Universes
- **Growth**: High-growth small/mid cap stocks (HIMS, CAVA, DDOG, etc.)
- **Value**: Value-oriented stocks (VZ, T, WBA, etc.)
- **Tech**: Technology sector stocks
- **SP500**: Full S&P 500 universe
- **NASDAQ100**: NASDAQ-100 stocks

## Output
The system generates:
- Console output with detailed analysis
- JSON files with results (timestamped)
- Buy signals, watchlist, and rejected stocks

## Recent Changes
- 2025-11-27: Major efficiency improvements
  - Added DataCache class to eliminate 80%+ redundant API calls
  - Pre-fetches all stock info and price data in one batch call
  - Pre-computes correlation matrix for Ricci agent (O(N) vs O(N²) API calls)
  - Added TICKER_TO_SECTOR reverse lookup (O(1) vs O(N) per lookup)
  - Added EXCLUDED_TICKERS set to filter delisted stocks (ETAL, TCBP, BIRD)
  - Fixed all pct_change() deprecation warnings with fill_method=None
  - Updated all 8 agent functions to accept optional cache parameter
- 2025-11-26: Initial project setup on Replit
- Configured console workflow for stock analysis
- Installed all required dependencies (yfinance, scikit-learn, pandas, etc.)

## Architecture Notes
- DataCache class centralizes all stock data fetching at pipeline start
- Agents receive cache via optional parameter, falling back to direct API calls if unavailable
- Correlation matrix computed once and shared across Ricci peer detection for all stocks
