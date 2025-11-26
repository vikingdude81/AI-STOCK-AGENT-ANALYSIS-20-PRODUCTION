#!/usr/bin/env python3
"""Test script to check if deprecation warnings are fixed"""

import warnings
warnings.filterwarnings('default')  # Show all warnings

from ai_stock_agent_analysis import *

# Test on a small universe
universe = ['TWLO', 'SNOW', 'NET']
print('Testing on:', universe)
print()

# Test Ricci peers
print('=== Testing Ricci Peers ===')
peers = agent_ricci_peers('TWLO', universe, verbose=True)
print('Peers:', peers)
print()

# Test DeltaLag
print('=== Testing DeltaLag ===')
if peers:
    signal, attn = agent_deltalag_signal('TWLO', peers, verbose=True)
    print(f'Signal: {signal}, Attention: {attn}')
else:
    print('No peers found, skipping')
print()

# Test ML Vote
print('=== Testing ML Vote ===')
vote, conf = agent_dynamic_ml_vote('TWLO', verbose=True)
print(f'Vote: {vote}, Confidence: {conf}')
print()

print('=== All Tests Complete ===')
