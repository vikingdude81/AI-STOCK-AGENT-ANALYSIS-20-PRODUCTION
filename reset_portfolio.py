
#!/usr/bin/env python3
"""
Reset FinRS portfolio to $1,000 starting capital
"""

import os
import json

def reset_portfolio():
    """Reset portfolio files to start fresh with $1,000"""
    
    # Remove existing portfolio files
    files_to_remove = [
        'finrs_portfolio.json',
        'finrs_trade_history.json',
        'finrs_performance.json'
    ]
    
    for file in files_to_remove:
        if os.path.exists(file):
            os.remove(file)
            print(f"✅ Removed: {file}")
    
    print("\n✅ Portfolio reset complete!")
    print("💰 Starting capital: $1,000.00")
    print("\nRun the FinRS Portfolio Manager to begin trading:")
    print("   python finrs_portfolio_manager.py")

if __name__ == "__main__":
    reset_portfolio()
