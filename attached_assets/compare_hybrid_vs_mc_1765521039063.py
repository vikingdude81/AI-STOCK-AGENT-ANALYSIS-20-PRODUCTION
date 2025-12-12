#!/usr/bin/env python3
"""
Compare Hybrid Predictor vs Pure Monte Carlo on current LEAP portfolio.
Shows where the hybrid system agrees/disagrees with Monte Carlo predictions.
"""

import pandas as pd
from hybrid_predictor import HybridPredictor

def main():
    # Current portfolio from leap_analysis_output.csv
    portfolio = [
        # (ticker, lower_strike, upper_strike)
        ('AAPL', 300, 320),
        ('MSFT', 500, 520),
        ('GOOGL', 330, 350),
        ('AMZN', 240, 260),
        ('NVDA', 190, 210),
        ('META', 660, 680),
        ('TSLA', 440, 460),
        ('IREN', 45, 55),
        ('CIFR', 20, 23),
        ('EOSE', 15, 18),
        ('CLSK', 16, 19),
        ('SKYT', 19, 22),
    ]
    
    # Reference MC probabilities from the CSV (lower strike, 1Y)
    mc_reference = {
        'AAPL': 63.12,
        'MSFT': 73.38,
        'GOOGL': 84.75,
        'AMZN': 77.43,
        'NVDA': 74.77,
        'META': 92.84,
        'TSLA': 98.11,
        'IREN': 94.32,
        'CIFR': 98.76,
        'EOSE': 98.35,
        'CLSK': 94.46,
        'SKYT': 98.11,
    }
    
    print("=" * 80)
    print("HYBRID vs MONTE CARLO COMPARISON - LEAP Portfolio")
    print("=" * 80)
    print()
    
    predictor = HybridPredictor()
    results = []
    
    for ticker, lower_strike, upper_strike in portfolio:
        print(f"\n{'─' * 60}")
        print(f"Analyzing {ticker} (Strike: ${lower_strike})")
        print("─" * 60)
        
        try:
            pred = predictor.analyze(ticker, strike=lower_strike, horizon_years=1.0)
            
            mc_ref = mc_reference.get(ticker, 0)
            mc_new = pred.monte_carlo_prob * 100
            hybrid = pred.hybrid_prob * 100
            fund = pred.fundamental_prob * 100
            tech = pred.technical_prob * 100
            
            # Calculate adjustment from pure MC
            adjustment = hybrid - mc_new
            
            results.append({
                'Ticker': ticker,
                'Strike': lower_strike,
                'MC_Ref': mc_ref,
                'MC_New': mc_new,
                'Fundamental': fund,
                'Technical': tech,
                'Hybrid': hybrid,
                'Adjustment': adjustment,
                'Regime': pred.regime,
                'Hurst': pred.hurst,
                'Tech_Signal': pred.technical_signal,
            })
            
        except Exception as e:
            print(f"  ❌ Error: {e}")
            results.append({
                'Ticker': ticker,
                'Strike': lower_strike,
                'MC_Ref': mc_reference.get(ticker, 0),
                'MC_New': 0,
                'Fundamental': 0,
                'Technical': 0,
                'Hybrid': 0,
                'Adjustment': 0,
                'Regime': 'Error',
                'Hurst': 0,
                'Tech_Signal': 'Error',
            })
    
    # Create summary DataFrame
    df = pd.DataFrame(results)
    
    print("\n")
    print("=" * 80)
    print("SUMMARY: HYBRID vs MONTE CARLO")
    print("=" * 80)
    print()
    
    # Summary table
    print(f"{'Ticker':<8} {'Strike':>7} {'MC':>7} {'Fund':>7} {'Tech':>7} {'Hybrid':>8} {'Δ':>7} {'Regime':<10} {'Signal'}")
    print("-" * 80)
    
    for _, row in df.iterrows():
        delta_str = f"{row['Adjustment']:+.1f}%"
        print(f"{row['Ticker']:<8} ${row['Strike']:>5} {row['MC_New']:>6.1f}% {row['Fundamental']:>6.1f}% "
              f"{row['Technical']:>6.1f}% {row['Hybrid']:>7.1f}% {delta_str:>7} {row['Regime']:<10} {row['Tech_Signal']}")
    
    print("-" * 80)
    
    # Insights
    print("\n📊 KEY INSIGHTS:")
    print()
    
    # Where hybrid increases confidence
    bullish_adj = df[df['Adjustment'] > 2]
    if len(bullish_adj) > 0:
        print("🟢 HYBRID MORE BULLISH than MC (fundamentals/technicals supportive):")
        for _, row in bullish_adj.iterrows():
            print(f"   {row['Ticker']}: {row['MC_New']:.1f}% → {row['Hybrid']:.1f}% (+{row['Adjustment']:.1f}%)")
    
    # Where hybrid decreases confidence
    bearish_adj = df[df['Adjustment'] < -2]
    if len(bearish_adj) > 0:
        print("\n🔴 HYBRID MORE BEARISH than MC (fundamentals/technicals cautionary):")
        for _, row in bearish_adj.iterrows():
            print(f"   {row['Ticker']}: {row['MC_New']:.1f}% → {row['Hybrid']:.1f}% ({row['Adjustment']:.1f}%)")
    
    # Where hybrid agrees
    neutral = df[(df['Adjustment'] >= -2) & (df['Adjustment'] <= 2)]
    if len(neutral) > 0:
        print("\n⚪ HYBRID AGREES with MC (minimal adjustment):")
        for _, row in neutral.iterrows():
            print(f"   {row['Ticker']}: {row['MC_New']:.1f}% → {row['Hybrid']:.1f}%")
    
    # Technical signals summary
    print("\n📈 TECHNICAL SIGNALS:")
    for signal in df['Tech_Signal'].unique():
        tickers = df[df['Tech_Signal'] == signal]['Ticker'].tolist()
        print(f"   {signal}: {', '.join(tickers)}")
    
    # Best opportunities (high hybrid + bullish adjustment)
    print("\n⭐ STRONGEST OPPORTUNITIES (Hybrid > 80% with positive adjustment):")
    strong = df[(df['Hybrid'] > 80) & (df['Adjustment'] > 0)].sort_values('Hybrid', ascending=False)
    if len(strong) > 0:
        for _, row in strong.head(5).iterrows():
            print(f"   {row['Ticker']}: Hybrid {row['Hybrid']:.1f}% (MC {row['MC_New']:.1f}%)")
    else:
        print("   None found - MC probabilities already at peak")
    
    # Caution list
    print("\n⚠️  CAUTION (Hybrid shows lower confidence than MC):")
    caution = df[df['Adjustment'] < -5].sort_values('Adjustment')
    if len(caution) > 0:
        for _, row in caution.iterrows():
            print(f"   {row['Ticker']}: Hybrid {row['Hybrid']:.1f}% vs MC {row['MC_New']:.1f}% ({row['Adjustment']:.1f}%)")
            print(f"      Reason: Fund={row['Fundamental']:.0f}% Tech={row['Technical']:.0f}% {row['Tech_Signal']}")
    else:
        print("   None - all stocks have supportive fundamentals/technicals")
    
    # Save results
    df.to_csv('hybrid_vs_mc_comparison.csv', index=False)
    print(f"\n💾 Results saved to hybrid_vs_mc_comparison.csv")
    
    return df

if __name__ == "__main__":
    main()
