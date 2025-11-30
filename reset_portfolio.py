
#!/usr/bin/env python3
"""
Reset FinRS portfolio to $1,000 starting capital
"""

import os
import json

def reset_portfolio():
    """Reset portfolio files to start fresh with auto-scaling"""
    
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
    print("💰 Base capital: $1,000.00")
    print("📊 Auto-scaling: $500 per stock signal")
    print("\n💡 How it works:")
    print("   • If workflow finds 3 stocks → Portfolio scales to $1,500")
    print("   • If workflow finds 5 stocks → Portfolio scales to $2,500")
    print("   • If workflow finds 10 stocks → Portfolio scales to $5,000")
    print("\nRun the FinRS Portfolio Manager to begin trading:")
    print("   python finrs_portfolio_manager.py")

if __name__ == "__main__":
    reset_portfolio()
