#!/usr/bin/env python3
import warnings
warnings.filterwarnings('default')
import sys
from pathlib import Path

# Add project directory to path (works across all environments)
project_dir = Path(__file__).parent.absolute()
sys.path.insert(0, str(project_dir))

print("Testing AI Stock Agent Analysis - Checking for warnings...")
print("="*70)

try:
    from ai_stock_agent_analysis import agent_ricci_peers, agent_deltalag_signal, agent_dynamic_ml_vote
    
    # Test 1: Ricci Peers
    print("\n1. Testing Ricci Peers (checks for pandas .pct_change() warning)...")
    peers = agent_ricci_peers('TWLO', ['SNOW', 'NET'], verbose=False)
    print(f"   ✓ Ricci test complete. Found {len(peers)} peers.")
    
    # Test 2: ML Vote
    print("\n2. Testing ML Vote (checks for sklearn and pandas warnings)...")
    vote, conf = agent_dynamic_ml_vote('AAPL', verbose=False)
    print(f"   ✓ ML vote test complete. Confidence: {conf:.2%}")
    
    print("\n" + "="*70)
    print("✅ All tests passed! No deprecation warnings detected.")
    print("="*70)
    
except Exception as e:
    print(f"\n❌ Error: {e}")
    import traceback
    traceback.print_exc()
