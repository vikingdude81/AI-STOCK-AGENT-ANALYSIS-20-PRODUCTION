#!/usr/bin/env python3
"""
Check FCF data availability for test stocks.
"""

import sys
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

project_dir = Path(__file__).parent.absolute()
sys.path.insert(0, str(project_dir))

import yfinance as yf

test_stocks = {
    'Mid-cap': ['HIMS', 'CAVA', 'NET', 'DDOG'],
    'Large-cap': ['AAPL', 'MSFT', 'GOOGL', 'META', 'NVDA'],
    'Variable': ['TSLA', 'UBER', 'SNOW']
}

print("\n" + "="*80)
print("FCF DATA AVAILABILITY CHECK")
print("="*80)

for category, tickers in test_stocks.items():
    print(f"\n{category}:")
    for ticker in tickers:
        try:
            stock = yf.Ticker(ticker)
            info = stock.info

            # Try different FCF fields
            fcf = info.get('freeCashflow')
            mcap = info.get('marketCap')
            price = info.get('currentPrice') or info.get('regularMarketPrice')
            shares = info.get('sharesOutstanding')

            print(f"\n  {ticker}:")
            print(f"    Market Cap: ${mcap/1e9:.1f}B" if mcap else "    Market Cap: N/A")
            print(f"    Price: ${price:.2f}" if price else "    Price: N/A")
            print(f"    Shares: {shares/1e9:.2f}B" if shares else "    Shares: N/A")
            print(f"    FCF: ${fcf/1e9:.2f}B" if fcf else "    FCF: None/Missing")

            if fcf and mcap:
                fcf_yield = fcf / mcap
                print(f"    FCF Yield: {fcf_yield:.2%}")

            # Check alternative data sources
            if not fcf:
                # Try cash flow statement
                try:
                    cf = stock.cashflow
                    if not cf.empty and 'Free Cash Flow' in cf.index:
                        fcf_alt = cf.loc['Free Cash Flow'].iloc[0]
                        print(f"    FCF (from cashflow): ${fcf_alt/1e9:.2f}B")
                except:
                    pass

        except Exception as e:
            print(f"\n  {ticker}: ERROR - {e}")

print("\n" + "="*80)
print("ANALYSIS")
print("="*80)
print("\nObservations:")
print("1. If FCF shows as 'None/Missing', yfinance doesn't have the data")
print("2. This is common for newer/smaller companies")
print("3. Large-cap stocks usually have better data coverage")
print("4. Solution: Use FMP API (financialmodelingprep.com) for better coverage")
print("\nRecommendation:")
print("- For testing: Use stocks known to have FCF data (e.g., AAPL, MSFT)")
print("- For production: Add FMP_API_KEY to your environment")
