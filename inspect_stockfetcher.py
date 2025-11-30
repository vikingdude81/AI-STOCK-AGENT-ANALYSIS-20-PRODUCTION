
#!/usr/bin/env python3
"""
Inspect how LiveTradeBench's StockFetcher retrieves data
"""

import inspect
from live_trade_bench import StockFetcher

print("=" * 70)
print(">>> STOCKFETCHER DATA SOURCE INSPECTION <<<")
print("=" * 70)

# Create instance
fetcher = StockFetcher()

print("\n[1/4] StockFetcher Class Info:")
print(f"  • Module: {StockFetcher.__module__}")
print(f"  • Class: {StockFetcher.__name__}")

print("\n[2/4] Available Methods:")
for name, method in inspect.getmembers(fetcher, predicate=inspect.ismethod):
    if not name.startswith('_'):
        print(f"  • {name}()")
        # Get method signature
        try:
            sig = inspect.signature(method)
            print(f"    Signature: {sig}")
        except:
            pass

print("\n[3/4] Source Code (if available):")
try:
    source = inspect.getsource(StockFetcher)
    print(source[:1500])  # First 1500 chars
    if len(source) > 1500:
        print(f"\n... (truncated, total {len(source)} chars)")
except Exception as e:
    print(f"  ⚠️  Cannot retrieve source: {e}")

print("\n[4/4] Testing Data Fetch:")
try:
    # Try to fetch data for a test ticker
    test_ticker = 'AAPL'
    print(f"\n  Testing fetch for {test_ticker}...")
    
    # Check what methods are available
    if hasattr(fetcher, 'fetch'):
        result = fetcher.fetch([test_ticker])
        print(f"  ✅ fetch() returned: {type(result)}")
        if hasattr(result, 'keys'):
            print(f"     Keys: {list(result.keys())[:5]}")
        print(f"     Sample: {str(result)[:200]}")
    
    if hasattr(fetcher, 'get_stock_data'):
        result = fetcher.get_stock_data(test_ticker)
        print(f"  ✅ get_stock_data() returned: {type(result)}")
        print(f"     Sample: {str(result)[:200]}")
        
    if hasattr(fetcher, 'fetch_price_data'):
        result = fetcher.fetch_price_data([test_ticker])
        print(f"  ✅ fetch_price_data() returned: {type(result)}")
        print(f"     Sample: {str(result)[:200]}")
        
except Exception as e:
    print(f"  ❌ Test failed: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 70)
print(">>> INSPECTION COMPLETE <<<")
print("=" * 70)
