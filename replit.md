# AI Stock Agent Analysis

## Overview
8-Agent Quantitative Stock Analysis Pipeline based on 2025 Academic Research. This system uses multiple AI "agents" to screen, analyze, and generate trading signals for stocks.

## Project Structure
```
.
├── main.py                          # Main entry point for CLI
├── ai_stock_agent_analysis.py       # Core 8-agent analysis pipeline
├── server/
│   └── api.py                       # Flask API backend (port 8000)
├── client/                          # React dashboard frontend
│   ├── src/
│   │   ├── App.jsx                  # Main dashboard component
│   │   └── index.css                # Tailwind CSS styles
│   ├── vite.config.js               # Vite configuration (port 5000)
│   └── package.json                 # Node dependencies
├── replit_runner.py                 # Scheduled runner with alerts
├── scheduler.py                     # Alternative scheduler
├── backtest_stock_agents.py         # Backtesting functionality
├── finrs_portfolio_manager.py       # Portfolio management
├── signal_tracker.py                # Signal tracking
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

## Web Dashboard

### Running the Dashboard
The dashboard runs on two workflows:
- **Dashboard**: React frontend on port 5000 (exposed to internet)
- **API Server**: Flask backend on port 8000 (internal)

### Dashboard Features
- **Overview Tab**: Market scan controls, summary metrics, sector distribution, value assessment charts
- **Signals Tab**: List of current buy signals with detailed analysis
- **Watchlist Tab**: Stocks being monitored, searchable by ticker/sector
- **Portfolio Tab**: Track portfolio value, positions, and signal history

### Running Scans from Dashboard
Click any scan button (Growth, Value, Tech, Consumer, Healthcare) to run a market scan. Results update automatically.

## CLI Usage (Console Output)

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
- **Consumer**: Consumer sector stocks
- **Healthcare**: Healthcare sector stocks
- **SP500**: Full S&P 500 universe
- **NASDAQ100**: NASDAQ-100 stocks

## Output Files
- `stock_analysis_YYYYMMDD_HHMMSS.json` - Individual scan results
- `full_market_scan_YYYYMMDD_HHMMSS.json` - Combined market scan results
- `finrs_portfolio.json` - Portfolio state
- `signal_tracker.json` - Historical signal tracking

## API Endpoints
- `GET /api/health` - Health check
- `GET /api/latest` - Latest scan results
- `GET /api/scans` - List all scans
- `GET /api/scan/<filename>` - Get specific scan
- `GET /api/full-market-scan` - Full market scan data
- `GET /api/portfolio` - Portfolio data with positions, P&L, trade history, and performance
- `GET /api/signal-history` - Signal tracking history with signal chains and missed signals
- `GET /api/trade-history` - Complete trade history
- `GET /api/performance` - Performance metrics (Sharpe, drawdown, win rate, equity curve)
- `POST /api/run-scan` - Run a new scan (body: `{"type": "growth"}`)
- `POST /api/apply-signals` - Manually apply signals to portfolio
- `GET /api/workflow-status/<id>` - Check workflow status

## Integration Flow
1. **Scan Execution**: Dashboard triggers scan via `/api/run-scan`
2. **Signal Generation**: main.py runs 8-agent pipeline, outputs `stock_analysis_*.json`
3. **Signal Tracking**: SignalTracker automatically updates from latest scan
4. **Portfolio Management**: FinRSPortfolioManager processes buy signals, executes trades
5. **Dashboard Update**: Frontend fetches updated portfolio, signals, and performance data

## Recent Changes
- 2025-12-29: Statistical Validity Improvements
  - Dynamic ML agent now uses walk-forward cross-validation (5 folds)
  - Targets are forward returns (next-day) to prevent look-ahead bias
  - Skill score shows whether model beats random baseline
  - Calibrated confidence based on out-of-sample validation
  - Dashboard shows validation metrics (accuracy, skill score, reliability)
  - Backtest rewritten with point-in-time data handling
  - Open prices used for realistic trade execution
  - Bootstrap confidence intervals for Sharpe ratio
  - Agent validation framework with statistical significance testing
- 2025-12-10: Full Signal + Portfolio Integration
  - Scans now automatically update signal tracker and portfolio manager
  - Portfolio tab shows real positions with P&L, entry/exit prices, stop losses
  - Signal tracking displays execution status, missed signals
  - Trade history and performance metrics (Sharpe ratio, drawdown, win rate)
  - Equity curve visualization
- 2025-12-07: Added Web Dashboard
  - React frontend with Recharts visualizations
  - Flask API backend for serving data and running scans
  - Tabs for Overview, Signals, Watchlist, Portfolio
  - Run scans directly from the dashboard
- 2025-11-27: Major efficiency improvements
  - Added DataCache class to eliminate 80%+ redundant API calls
  - Pre-fetches all stock info and price data in one batch call
  - Pre-computes correlation matrix for Ricci agent
- 2025-11-26: Initial project setup on Replit

## Architecture Notes
- Frontend: React + Vite + Tailwind CSS + Recharts
- Backend: Flask + Flask-CORS
- Vite proxies `/api` requests to Flask backend on port 8000
- DataCache class centralizes all stock data fetching at pipeline start
- Agents receive cache via optional parameter, falling back to direct API calls if unavailable
