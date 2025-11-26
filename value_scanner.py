
#!/usr/bin/env python3
"""
Value Stock Scanner - Find stocks trading below intrinsic value
Uses Agent 2B: Value Score to identify deep value opportunities
"""

from ai_stock_agent_analysis import agent_value_score, get_custom_universe
import yfinance as yf
import json
from datetime import datetime

def scan_for_value(universe=None, min_score=40):
    """
    Scan stocks for value opportunities.
    
    Args:
        universe: List of tickers (default: value stock universe)
        min_score: Minimum value score (0-100)
    
    Returns:
        List of undervalued stocks with metrics
    """
    if universe is None:
        # Get value-oriented universe
        universe = get_custom_universe('value')
        # Add some growth stocks that might be beaten down
        universe += ['SNOW', 'PLTR', 'UPST', 'AFRM', 'SOFI', 'HOOD']
    
    print(f"\n{'='*70}")
    print("VALUE STOCK SCANNER - Finding Discounts to Intrinsic Value")
    print('='*70)
    print(f"Scanning {len(universe)} stocks...")
    print(f"Minimum Value Score: {min_score}/100\n")
    
    results = {
        'timestamp': datetime.now().isoformat(),
        'deep_value': [],      # Score >= 60
        'undervalued': [],     # Score 40-59
        'fair_value': [],      # Score 20-39
        'overvalued': [],      # Score < 20
    }
    
    for i, ticker in enumerate(universe, 1):
        try:
            print(f"[{i}/{len(universe)}] Analyzing {ticker}...", end=' ')
            
            value_score, metrics = agent_value_score(ticker, verbose=False)
            
            stock_data = {
                'ticker': ticker,
                'value_score': value_score,
                'metrics': metrics,
            }
            
            # Get basic info
            stock = yf.Ticker(ticker)
            info = stock.info
            stock_data['sector'] = info.get('sector', 'Unknown')
            stock_data['market_cap'] = info.get('marketCap', 0)
            
            # Categorize
            assessment = metrics.get('assessment', 'UNKNOWN')
            print(f"{value_score}/100 ({assessment})")
            
            if value_score >= 60:
                results['deep_value'].append(stock_data)
            elif value_score >= 40:
                results['undervalued'].append(stock_data)
            elif value_score >= 20:
                results['fair_value'].append(stock_data)
            else:
                results['overvalued'].append(stock_data)
                
        except Exception as e:
            print(f"Error: {e}")
            continue
    
    # Print summary
    print(f"\n{'='*70}")
    print("VALUE SCAN RESULTS")
    print('='*70)
    
    if results['deep_value']:
        print(f"\n💎 DEEP VALUE ({len(results['deep_value'])} stocks) - Score ≥60:")
        for s in sorted(results['deep_value'], key=lambda x: x['value_score'], reverse=True):
            print(f"\n   {s['ticker']} - {s['sector']} | ${s['market_cap']/1e9:.1f}B")
            print(f"   Value Score: {s['value_score']}/100")
            metrics = s['metrics']
            if 'pe_discount' in metrics:
                print(f"   • P/E Discount: {metrics['pe_discount']}")
            if 'pb_ratio' in metrics:
                print(f"   • P/B Ratio: {metrics['pb_ratio']}")
            if 'fcf_yield' in metrics:
                print(f"   • FCF Yield: {metrics['fcf_yield']}")
            if '52w_position' in metrics:
                print(f"   • 52-Week Position: {metrics['52w_position']}")
    
    if results['undervalued']:
        print(f"\n📊 UNDERVALUED ({len(results['undervalued'])} stocks) - Score 40-59:")
        for s in sorted(results['undervalued'], key=lambda x: x['value_score'], reverse=True)[:10]:
            print(f"   • {s['ticker']} ({s['value_score']}/100): {s['sector']}")
    
    print(f"\n✅ Fair Value: {len(results['fair_value'])} stocks")
    print(f"❌ Overvalued: {len(results['overvalued'])} stocks")
    
    # Save results
    filename = f"value_scan_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(filename, 'w') as f:
        json.dump(results, f, indent=2, default=str)
    
    print(f"\n[✓] Results saved to {filename}")
    print('='*70)
    
    return results


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        # Custom ticker list
        tickers = sys.argv[1:]
        scan_for_value(universe=tickers)
    else:
        # Default scan
        scan_for_value()
