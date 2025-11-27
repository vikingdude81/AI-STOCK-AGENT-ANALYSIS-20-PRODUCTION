
#!/usr/bin/env python3
"""
Stock Rotation Scanner - Cycle through different stock groups
Helps avoid rate limits by scanning smaller batches
"""

import os
import sys
from datetime import datetime
from ai_stock_agent_analysis import run_avengers_pipeline

def run_rotation_scan(group_index=None):
    """
    Run scan with specific rotation group
    
    Args:
        group_index: 0-4 for specific group, None for auto-increment
    """
    # Get current rotation index
    current_index = int(os.environ.get('STOCK_ROTATION_INDEX', '0'))
    
    if group_index is not None:
        # Use specified group
        os.environ['STOCK_ROTATION_INDEX'] = str(group_index)
        print(f"\n>>> Running scan with rotation group {group_index} <<<")
    else:
        # Auto-increment
        os.environ['STOCK_ROTATION_INDEX'] = str(current_index)
        print(f"\n>>> Running scan with rotation group {current_index} <<<")
        print(f">>> Next scan will use group {(current_index + 1) % 5} <<<")
    
    # Run the scan
    results = run_avengers_pipeline(source='growth', save_results=True, verbose=True)
    
    # Auto-increment for next run (saved to file for persistence)
    if group_index is None:
        next_index = (current_index + 1) % 5
        with open('.rotation_state', 'w') as f:
            f.write(str(next_index))
        print(f"\n [i] Rotation state saved: next scan will use group {next_index}")
    
    return results


def show_rotation_groups():
    """Display available rotation groups"""
    groups = {
        0: "High Priority Growth (PLTR, SOFI, HOOD, COIN, DKNG, etc.)",
        1: "User TradingView Watchlist (TSLA, NVDA, AMD, ASTS, OKLO, etc.)",
        2: "Consumer & Lifestyle (HIMS, CROX, ULTA, FIVE, ELF, etc.)",
        3: "Enterprise SaaS (CRM, NOW, VEEV, DOCU, TWLO, etc.)",
        4: "Mega Cap Movers (AAPL, MSFT, GOOGL, META, NVDA, etc.)",
    }
    
    print("\n" + "="*70)
    print("AVAILABLE ROTATION GROUPS")
    print("="*70)
    for idx, desc in groups.items():
        print(f"\nGroup {idx}: {desc}")
    print("\n" + "="*70)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == 'list':
            show_rotation_groups()
        elif command == 'auto':
            # Load saved rotation state
            try:
                with open('.rotation_state', 'r') as f:
                    saved_index = int(f.read().strip())
                os.environ['STOCK_ROTATION_INDEX'] = str(saved_index)
            except:
                pass
            run_rotation_scan()
        elif command.isdigit():
            # Scan specific group
            group = int(command)
            if 0 <= group <= 4:
                run_rotation_scan(group)
            else:
                print("Error: Group index must be 0-4")
                show_rotation_groups()
        else:
            print("Unknown command. Usage:")
            print("  python rotate_scan.py          # Auto-rotate (continues from last)")
            print("  python rotate_scan.py auto     # Auto-rotate (continues from last)")
            print("  python rotate_scan.py 0        # Scan group 0")
            print("  python rotate_scan.py list     # Show all groups")
    else:
        # Default: auto-rotate
        try:
            with open('.rotation_state', 'r') as f:
                saved_index = int(f.read().strip())
            os.environ['STOCK_ROTATION_INDEX'] = str(saved_index)
        except:
            pass
        run_rotation_scan()
