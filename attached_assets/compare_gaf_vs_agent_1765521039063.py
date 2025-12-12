"""
Compare 11-Channel GAF Model vs External AI Agent Predictions

Tests your enhanced GAF model (with GMA 6.47 Sharpe + Rubber-Band) against
another AI agent's predictions to see which performs better.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import torch
import json
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path
import yfinance as yf
from tqdm import tqdm
import matplotlib.pyplot as plt
import seaborn as sns

# Import GAF modules
from helios_cuda.multichannel_gaf_generator import MultiChannelGAFGenerator
from train_enhanced_model import build_model

DEVICE = torch.device('cuda' if torch.cuda.is_available() else 'cpu')


def load_gaf_model(model_path: str = 'helios_cuda/trained_models/best_model_11ch.pt'):
    """Load trained 11-channel GAF model"""
    print(f"📦 Loading 11-channel GAF model from {model_path}...")
    
    checkpoint = torch.load(model_path, map_location=DEVICE, weights_only=False)
    
    model = build_model(in_channels=11, num_classes=3, arch='resnet34')
    model.load_state_dict(checkpoint['model_state_dict'])
    model = model.to(DEVICE)
    model.eval()
    
    config = checkpoint.get('config', {})
    channel_names = checkpoint.get('channel_names', [])
    
    print(f"✅ Model loaded:")
    print(f"   Epoch: {checkpoint['epoch']}")
    print(f"   Val Acc: {checkpoint.get('val_acc', 0):.2f}%")
    print(f"   Channels: {len(channel_names)}")
    
    return model, config, channel_names


def predict_gaf(model, ticker: str, gaf_generator: MultiChannelGAFGenerator) -> dict:
    """
    Generate 11-channel GAF and predict with model
    
    Returns:
        dict: {
            'ticker': str,
            'prediction': int (0=Bearish, 1=Neutral, 2=Bullish),
            'confidence': float (0-1),
            'probabilities': list [bearish, neutral, bullish]
        }
    """
    try:
        # Generate 11-channel GAF (includes all indicators by default)
        gaf_tensor, metadata = gaf_generator.generate_multichannel_gaf(
            ticker=ticker,
            include_indicators=True
        )
        
        if gaf_tensor is None:
            return None
        
        gaf_tensor = gaf_tensor.unsqueeze(0).to(DEVICE)  # Add batch dim [1, 11, H, W]
        
        # Predict
        with torch.no_grad():
            outputs = model(gaf_tensor)
            probabilities = torch.softmax(outputs, dim=1)[0]
            prediction = torch.argmax(probabilities).item()
            confidence = probabilities[prediction].item()
        
        return {
            'ticker': ticker,
            'prediction': prediction,
            'prediction_label': ['Bearish', 'Neutral', 'Bullish'][prediction],
            'confidence': confidence,
            'probabilities': probabilities.cpu().numpy().tolist(),
            'price': metadata.get('price', 0)
        }
        
    except Exception as e:
        print(f"   ⚠️  {ticker}: {str(e)}")
        return None


def parse_agent_json(json_data: dict) -> pd.DataFrame:
    """Parse external agent JSON into DataFrame"""
    records = []
    
    for item in json_data.get('watchlist', []):
        ticker = item['ticker']
        agents = item['agents']
        
        # Get dynamic_ml prediction (their ML agent)
        dynamic_ml = agents.get('dynamic_ml', {})
        ml_pass = dynamic_ml.get('pass', False)
        ml_confidence = dynamic_ml.get('confidence', 0.5)
        
        # Get trend data
        mshgfn = agents.get('mshgfn', {})
        trend_data = mshgfn.get('trend_data', {})
        
        records.append({
            'ticker': ticker,
            'agent_pass': ml_pass,
            'agent_confidence': ml_confidence,
            'agent_signal': 'Bullish' if ml_pass else 'Bearish/Neutral',
            'short_trend': trend_data.get('short_trend', None),
            'mid_trend': trend_data.get('mid_trend', None),
            'long_trend': trend_data.get('long_trend', None),
            'short_return': trend_data.get('short_return', 0),
            'mid_return': trend_data.get('mid_return', 0),
            'long_return': trend_data.get('long_return', 0),
            'sector': item.get('sector', 'Unknown'),
            'market_cap': item['screening_data'].get('market_cap', 0),
            'revenue_growth': item['screening_data'].get('revenue_growth', 0)
        })
    
    return pd.DataFrame(records)


def compare_predictions(agent_df: pd.DataFrame, gaf_results: list) -> pd.DataFrame:
    """Compare agent vs GAF predictions"""
    
    # Convert GAF results to DataFrame
    gaf_df = pd.DataFrame([r for r in gaf_results if r is not None])
    
    # Merge
    comparison = agent_df.merge(
        gaf_df[['ticker', 'prediction_label', 'confidence', 'probabilities', 'price']],
        on='ticker',
        how='left',
        suffixes=('_agent', '_gaf')
    )
    
    comparison = comparison.rename(columns={
        'confidence': 'gaf_confidence',
        'prediction_label': 'gaf_signal'
    })
    
    # Agreement analysis
    comparison['signals_agree'] = (
        ((comparison['agent_pass'] == True) & (comparison['gaf_signal'] == 'Bullish')) |
        ((comparison['agent_pass'] == False) & (comparison['gaf_signal'].isin(['Bearish', 'Neutral'])))
    )
    
    # Confidence difference
    comparison['confidence_diff'] = comparison['gaf_confidence'] - comparison['agent_confidence']
    
    return comparison


def visualize_comparison(comparison_df: pd.DataFrame, save_dir: Path):
    """Create comparison visualizations"""
    
    fig, axes = plt.subplots(2, 2, figsize=(16, 12))
    
    # 1. Agreement distribution
    ax = axes[0, 0]
    agree_counts = comparison_df['signals_agree'].value_counts()
    colors = ['#2ecc71' if agree else '#e74c3c' for agree in agree_counts.index]
    ax.bar(['Agree', 'Disagree'], agree_counts.values, color=colors, alpha=0.7)
    ax.set_title('GAF vs Agent Agreement', fontsize=14, fontweight='bold')
    ax.set_ylabel('Count')
    agree_pct = agree_counts.get(True, 0) / len(comparison_df) * 100
    ax.text(0.5, 0.95, f'{agree_pct:.1f}% Agreement', 
            transform=ax.transAxes, ha='center', fontsize=12, fontweight='bold')
    
    # 2. Signal distribution
    ax = axes[0, 1]
    gaf_signals = comparison_df['gaf_signal'].value_counts()
    agent_signals = comparison_df['agent_signal'].value_counts()
    
    x = np.arange(len(gaf_signals))
    width = 0.35
    ax.bar(x - width/2, gaf_signals.values, width, label='GAF (11ch)', alpha=0.8, color='#3498db')
    ax.bar(x + width/2, [agent_signals.get('Bullish', 0), 
                          agent_signals.get('Bearish/Neutral', 0), 0], 
           width, label='Agent', alpha=0.8, color='#e67e22')
    ax.set_xticks(x)
    ax.set_xticklabels(gaf_signals.index)
    ax.set_title('Signal Distribution', fontsize=14, fontweight='bold')
    ax.set_ylabel('Count')
    ax.legend()
    
    # 3. Confidence comparison
    ax = axes[1, 0]
    valid_data = comparison_df.dropna(subset=['gaf_confidence', 'agent_confidence'])
    ax.scatter(valid_data['agent_confidence'], valid_data['gaf_confidence'], 
               alpha=0.6, s=100, c=valid_data['signals_agree'].map({True: '#2ecc71', False: '#e74c3c'}))
    ax.plot([0, 1], [0, 1], 'k--', alpha=0.3)
    ax.set_xlabel('Agent Confidence', fontsize=12)
    ax.set_ylabel('GAF Confidence', fontsize=12)
    ax.set_title('Confidence Comparison', fontsize=14, fontweight='bold')
    ax.grid(True, alpha=0.3)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    
    # 4. High confidence disagreements
    ax = axes[1, 1]
    disagreements = comparison_df[comparison_df['signals_agree'] == False].copy()
    disagreements = disagreements.dropna(subset=['gaf_confidence'])
    disagreements = disagreements.nlargest(10, 'gaf_confidence')
    
    if len(disagreements) > 0:
        y_pos = np.arange(len(disagreements))
        ax.barh(y_pos, disagreements['gaf_confidence'].values, alpha=0.7, color='#e74c3c')
        ax.set_yticks(y_pos)
        ax.set_yticklabels(disagreements['ticker'].values)
        ax.set_xlabel('GAF Confidence', fontsize=12)
        ax.set_title('Top 10 High-Confidence Disagreements', fontsize=14, fontweight='bold')
        ax.invert_yaxis()
    
    plt.tight_layout()
    plt.savefig(save_dir / 'gaf_vs_agent_comparison.png', dpi=150, bbox_inches='tight')
    print(f"   📊 Saved: {save_dir / 'gaf_vs_agent_comparison.png'}")
    plt.close()


def main():
    print("=" * 80)
    print("🔬 GAF MODEL vs AI AGENT COMPARISON")
    print("=" * 80)
    
    # Load agent JSON
    agent_json_path = Path('agent_predictions.json')
    if not agent_json_path.exists():
        print("\n❌ agent_predictions.json not found!")
        print("   Please save the JSON data to 'agent_predictions.json' first.")
        return
    
    with open(agent_json_path, 'r', encoding='utf-8-sig') as f:
        agent_data = json.load(f)
    
    agent_df = parse_agent_json(agent_data)
    print(f"\n📊 Agent Data:")
    print(f"   Total Tickers: {len(agent_df)}")
    print(f"   Bullish: {agent_df['agent_pass'].sum()}")
    print(f"   Bearish/Neutral: {(~agent_df['agent_pass']).sum()}")
    print(f"   Avg Confidence: {agent_df['agent_confidence'].mean():.3f}")
    
    # Load GAF model
    model, config, channel_names = load_gaf_model()
    
    # Initialize GAF generator
    print(f"\n🎨 Initializing 11-channel GAF generator...")
    gaf_generator = MultiChannelGAFGenerator(
        window_size=130,
        fred_api_key='5ab35d9e0524559d2cc93f10981417cd'
    )
    
    # Generate GAF predictions for all tickers
    print(f"\n🔮 Generating GAF predictions for {len(agent_df)} tickers...")
    gaf_results = []
    
    for ticker in tqdm(agent_df['ticker'].tolist(), desc='Processing'):
        result = predict_gaf(model, ticker, gaf_generator)
        if result:
            gaf_results.append(result)
    
    print(f"\n✅ GAF Predictions Complete:")
    print(f"   Successful: {len(gaf_results)}/{len(agent_df)}")
    
    # Compare predictions
    print(f"\n📊 Comparing predictions...")
    comparison_df = compare_predictions(agent_df, gaf_results)
    
    # Results summary
    print("\n" + "=" * 80)
    print("📈 COMPARISON RESULTS")
    print("=" * 80)
    
    # Agreement stats
    agree_count = comparison_df['signals_agree'].sum()
    total_count = len(comparison_df)
    agree_pct = agree_count / total_count * 100
    
    print(f"\n🎯 Agreement:")
    print(f"   {agree_count}/{total_count} signals agree ({agree_pct:.1f}%)")
    
    # GAF signal breakdown
    print(f"\n🔮 GAF Signals (11-channel):")
    gaf_signals = comparison_df['gaf_signal'].value_counts()
    for signal, count in gaf_signals.items():
        pct = count / len(comparison_df) * 100
        print(f"   {signal:10s}: {count:3d} ({pct:5.1f}%)")
    
    # Agent signal breakdown
    print(f"\n🤖 Agent Signals:")
    agent_bullish = agent_df['agent_pass'].sum()
    agent_bearish = len(agent_df) - agent_bullish
    print(f"   Bullish: {agent_bullish:3d} ({agent_bullish/len(agent_df)*100:5.1f}%)")
    print(f"   Bearish/Neutral: {agent_bearish:3d} ({agent_bearish/len(agent_df)*100:5.1f}%)")
    
    # Confidence comparison
    print(f"\n💪 Confidence Comparison:")
    valid_conf = comparison_df.dropna(subset=['gaf_confidence', 'agent_confidence'])
    print(f"   GAF Avg:   {valid_conf['gaf_confidence'].mean():.3f}")
    print(f"   Agent Avg: {valid_conf['agent_confidence'].mean():.3f}")
    print(f"   Difference: {valid_conf['confidence_diff'].mean():+.3f}")
    
    # High-confidence disagreements
    print(f"\n⚡ Top 10 High-Confidence Disagreements:")
    disagreements = comparison_df[comparison_df['signals_agree'] == False].copy()
    disagreements = disagreements.dropna(subset=['gaf_confidence'])
    disagreements = disagreements.nlargest(10, 'gaf_confidence')
    
    for _, row in disagreements.iterrows():
        gaf_probs = row['probabilities']
        print(f"   {row['ticker']:6s} | GAF: {row['gaf_signal']:10s} ({row['gaf_confidence']:.1%}) | "
              f"Agent: {row['agent_signal']:15s} ({row['agent_confidence']:.1%})")
        if gaf_probs:
            print(f"           GAF probs: B={gaf_probs[0]:.2%} N={gaf_probs[1]:.2%} Bu={gaf_probs[2]:.2%}")
    
    # High-confidence agreements
    print(f"\n✅ Top 10 High-Confidence Agreements:")
    agreements = comparison_df[comparison_df['signals_agree'] == True].copy()
    agreements = agreements.dropna(subset=['gaf_confidence'])
    agreements = agreements.nlargest(10, 'gaf_confidence')
    
    for _, row in agreements.iterrows():
        print(f"   {row['ticker']:6s} | Both: {row['gaf_signal']:10s} | "
              f"GAF: {row['gaf_confidence']:.1%} | Agent: {row['agent_confidence']:.1%}")
    
    # Save results
    save_dir = Path('helios_cuda/trained_models')
    save_dir.mkdir(parents=True, exist_ok=True)
    
    comparison_df.to_csv(save_dir / 'gaf_vs_agent_comparison.csv', index=False)
    print(f"\n💾 Saved: {save_dir / 'gaf_vs_agent_comparison.csv'}")
    
    # Visualizations
    print(f"\n📊 Generating visualizations...")
    visualize_comparison(comparison_df, save_dir)
    
    print("\n" + "=" * 80)
    print("✅ COMPARISON COMPLETE!")
    print("=" * 80)
    
    print(f"\n🎯 Key Takeaways:")
    if agree_pct > 70:
        print(f"   ✅ Models show STRONG agreement ({agree_pct:.1f}%)")
    elif agree_pct > 50:
        print(f"   ⚠️  Models show MODERATE agreement ({agree_pct:.1f}%)")
    else:
        print(f"   ⚠️  Models show LOW agreement ({agree_pct:.1f}%)")
    
    if valid_conf['gaf_confidence'].mean() > valid_conf['agent_confidence'].mean():
        print(f"   💪 GAF shows HIGHER average confidence")
    else:
        print(f"   💪 Agent shows HIGHER average confidence")
    
    print(f"\n📁 Files saved:")
    print(f"   - {save_dir / 'gaf_vs_agent_comparison.csv'}")
    print(f"   - {save_dir / 'gaf_vs_agent_comparison.png'}")


if __name__ == '__main__':
    main()
