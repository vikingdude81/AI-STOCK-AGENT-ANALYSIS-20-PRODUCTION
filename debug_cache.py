#!/usr/bin/env python3
"""
Debug script to see what's in the DataCache after prefetch.
"""

import sys
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

project_dir = Path(__file__).parent.absolute()
sys.path.insert(0, str(project_dir))

from ai_stock_agent_analysis import DataCache

test_tickers = ['HIMS', 'AAPL', 'UBER']

print("\n" + "="*80)
print("DEBUG: DataCache Contents")
print("="*80)

cache = DataCache()
cache.prefetch(test_tickers, verbose=True)

print("\n" + "="*80)
print("Checking cached info for each stock:")
print("="*80)

for ticker in test_tickers:
    info = cache.get_info(ticker)
    print(f"\n{ticker}:")
    print(f"  Info dict size: {len(info)} keys")
    print(f"  Has 'freeCashflow'? {('freeCashflow' in info)}")
    print(f"  Has 'marketCap'? {('marketCap' in info)}")

    if 'freeCashflow' in info:
        print(f"  freeCashflow value: {info['freeCashflow']}")
    if 'marketCap' in info:
        print(f"  marketCap value: {info['marketCap']}")

    # Show first few keys
    print(f"  Sample keys: {list(info.keys())[:10]}")
