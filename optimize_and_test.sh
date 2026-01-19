
#!/bin/bash

echo "========================================================================"
echo "AI STOCK AGENT ANALYSIS - OPTIMIZATION & TESTING SUITE"
echo "========================================================================"
echo ""

# Step 1: Run comprehensive tests
echo "Step 1/4: Running comprehensive test suite..."
python test_suite.py

# Check if tests passed
if [ $? -ne 0 ]; then
    echo ""
    echo "⚠️  Tests failed! Review errors before proceeding."
    exit 1
fi

echo ""
echo "========================================================================"
echo "Step 2/4: Running optimized mini-scan (5 stocks)..."
echo "========================================================================"
python -c '
from ai_stock_agent_analysis import run_avengers_pipeline
results = run_avengers_pipeline(
    universe=["AAPL", "MSFT", "NVDA", "GOOGL", "META"],
    save_results=True,
    verbose=True
)
print(f"\n✅ Mini-scan complete: {len(results[\"buy_signals\"])} buy signals")
'

echo ""
echo "========================================================================"
echo "Step 3/4: Testing FinRS Portfolio Manager integration..."
echo "========================================================================"
python -c '
from finrs_portfolio_manager import FinRSPortfolioManager

# Initialize manager
manager = FinRSPortfolioManager(initial_cash=100000)

# Print status
manager.print_portfolio_status()

# Process latest signals
manager.process_buy_signals()

print("\n✅ FinRS integration test complete")
'

echo ""
echo "========================================================================"
echo "Step 4/4: Performance benchmark..."
echo "========================================================================"
python -c '
import time
from ai_stock_agent_analysis import run_avengers_pipeline, DataCache

test_universe = ["AAPL", "MSFT", "NVDA", "GOOGL", "META", "TSLA", "AMZN", "NFLX", "AMD", "INTC"]

print(f"Benchmarking {len(test_universe)} stocks...")
start = time.time()

results = run_avengers_pipeline(
    universe=test_universe,
    save_results=False,
    verbose=False
)

duration = time.time() - start

print(f"\n📊 BENCHMARK RESULTS:")
print(f"   Total Time: {duration:.2f}s")
print(f"   Per Stock: {duration/len(test_universe):.2f}s")
print(f"   Buy Signals: {len(results[\"buy_signals\"])}")
print(f"   Watchlist: {len(results[\"watchlist\"])}")
print(f"   Efficiency: {\"✅ GOOD\" if duration < 60 else \"⚠️  SLOW\"}")
'

echo ""
echo "========================================================================"
echo "✅ OPTIMIZATION & TESTING COMPLETE"
echo "========================================================================"
echo ""
echo "Next steps:"
echo "  1. Review test results above"
echo "  2. Check generated stock_analysis_*.json files"
echo "  3. Run scheduler.py testnow to test email alerts"
echo "  4. Start automated scanning with: python scheduler.py"
echo ""
