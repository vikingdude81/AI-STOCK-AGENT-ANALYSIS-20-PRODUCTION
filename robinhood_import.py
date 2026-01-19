#!/usr/bin/env python3
"""
Robinhood Position Import (Read-Only)
======================================

Imports positions from Robinhood for use with the Two-Brain System.
This is ADVISOR MODE - read-only, no order execution.

Methods:
1. CSV Export Import (Manual but reliable)
2. robin_stocks API (Requires authentication)
"""

import json
import csv
import os
from datetime import datetime
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, asdict
from pathlib import Path


@dataclass
class RobinhoodPosition:
    """Position data from Robinhood"""
    ticker: str
    shares: float
    avg_cost: float
    current_price: float
    market_value: float
    total_return: float
    total_return_pct: float
    equity_pct: float  # Percentage of portfolio

    # Options specific
    is_option: bool = False
    option_type: str = ""  # "call" or "put"
    strike: float = 0.0
    expiration: str = ""
    contracts: int = 0


class RobinhoodImporter:
    """
    Import Robinhood positions for Two-Brain System.

    Supports:
    - CSV export from Robinhood (download from app/web)
    - Manual position entry
    - robin_stocks API (optional, requires pip install robin_stocks)
    """

    def __init__(self, cache_file: str = "robinhood_positions.json"):
        self.cache_file = cache_file
        self.positions: List[RobinhoodPosition] = []
        self.last_updated: Optional[str] = None
        self._load_cache()

    def _load_cache(self):
        """Load cached positions"""
        if os.path.exists(self.cache_file):
            try:
                with open(self.cache_file, 'r') as f:
                    data = json.load(f)
                    self.positions = [RobinhoodPosition(**p) for p in data.get('positions', [])]
                    self.last_updated = data.get('last_updated')
            except:
                pass

    def _save_cache(self):
        """Save positions to cache"""
        with open(self.cache_file, 'w') as f:
            json.dump({
                'positions': [asdict(p) for p in self.positions],
                'last_updated': datetime.now().isoformat()
            }, f, indent=2)

    # =========================================================================
    # METHOD 1: CSV Import (Recommended - No Auth Required)
    # =========================================================================

    def import_from_csv(self, csv_path: str) -> Tuple[bool, str]:
        """
        Import positions from Robinhood CSV export.

        To get CSV:
        1. Go to Robinhood Web -> Account -> Statements & History
        2. Download Portfolio CSV
        3. Pass file path to this function

        Expected columns:
        - Symbol, Shares, Average Cost, Current Price, Total Return, Equity
        """
        if not os.path.exists(csv_path):
            return False, f"File not found: {csv_path}"

        try:
            positions = []
            total_value = 0

            with open(csv_path, 'r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)

                for row in reader:
                    # Handle various CSV formats from Robinhood
                    ticker = row.get('Symbol', row.get('Instrument', '')).strip().upper()
                    if not ticker or ticker in ['CASH', 'TOTAL']:
                        continue

                    try:
                        shares = float(row.get('Shares', row.get('Quantity', 0)) or 0)
                        avg_cost = float(row.get('Average Cost', row.get('Avg Cost', 0)) or 0)
                        current = float(row.get('Current Price', row.get('Last Price', 0)) or 0)
                        market_value = float(row.get('Market Value', row.get('Equity', shares * current)) or 0)

                        # Calculate returns if not provided
                        cost_basis = shares * avg_cost
                        total_return = market_value - cost_basis
                        return_pct = (total_return / cost_basis * 100) if cost_basis > 0 else 0

                        total_value += market_value

                        positions.append(RobinhoodPosition(
                            ticker=ticker,
                            shares=shares,
                            avg_cost=avg_cost,
                            current_price=current,
                            market_value=market_value,
                            total_return=total_return,
                            total_return_pct=return_pct,
                            equity_pct=0  # Calculate after total
                        ))
                    except ValueError:
                        continue

            # Calculate equity percentages
            for pos in positions:
                pos.equity_pct = (pos.market_value / total_value * 100) if total_value > 0 else 0

            self.positions = positions
            self._save_cache()

            return True, f"Imported {len(positions)} positions (${total_value:,.2f} total)"

        except Exception as e:
            return False, f"Error reading CSV: {e}"

    # =========================================================================
    # METHOD 2: Manual Entry
    # =========================================================================

    def add_position_manual(self, ticker: str, shares: float, avg_cost: float,
                           current_price: Optional[float] = None) -> Tuple[bool, str]:
        """
        Manually add a position.
        If current_price not provided, will use avg_cost as placeholder.
        """
        if current_price is None:
            current_price = avg_cost

        market_value = shares * current_price
        cost_basis = shares * avg_cost
        total_return = market_value - cost_basis
        return_pct = (total_return / cost_basis * 100) if cost_basis > 0 else 0

        # Check if position exists
        for pos in self.positions:
            if pos.ticker == ticker.upper():
                pos.shares = shares
                pos.avg_cost = avg_cost
                pos.current_price = current_price
                pos.market_value = market_value
                pos.total_return = total_return
                pos.total_return_pct = return_pct
                self._save_cache()
                return True, f"Updated {ticker}"

        # Add new
        self.positions.append(RobinhoodPosition(
            ticker=ticker.upper(),
            shares=shares,
            avg_cost=avg_cost,
            current_price=current_price,
            market_value=market_value,
            total_return=total_return,
            total_return_pct=return_pct,
            equity_pct=0
        ))
        self._recalculate_percentages()
        self._save_cache()
        return True, f"Added {ticker}"

    def remove_position(self, ticker: str) -> Tuple[bool, str]:
        """Remove a position"""
        ticker = ticker.upper()
        for i, pos in enumerate(self.positions):
            if pos.ticker == ticker:
                del self.positions[i]
                self._recalculate_percentages()
                self._save_cache()
                return True, f"Removed {ticker}"
        return False, f"Position {ticker} not found"

    def _recalculate_percentages(self):
        """Recalculate equity percentages"""
        total = sum(p.market_value for p in self.positions)
        for pos in self.positions:
            pos.equity_pct = (pos.market_value / total * 100) if total > 0 else 0

    # =========================================================================
    # METHOD 3: robin_stocks API (Optional)
    # =========================================================================

    def import_from_api(self, username: str = None, password: str = None,
                       mfa_code: str = None) -> Tuple[bool, str]:
        """
        Import using robin_stocks API.
        Requires: pip install robin_stocks

        WARNING: Stores NO credentials. You must authenticate each session.
        """
        try:
            import robin_stocks.robinhood as rh
        except ImportError:
            return False, "robin_stocks not installed. Run: pip install robin_stocks"

        try:
            # Login
            if username and password:
                if mfa_code:
                    rh.login(username, password, mfa_code=mfa_code)
                else:
                    rh.login(username, password)
            else:
                # Try to use stored session (if previously logged in)
                rh.login()

            # Get positions
            holdings = rh.build_holdings()

            positions = []
            total_value = 0

            for ticker, data in holdings.items():
                shares = float(data.get('quantity', 0))
                avg_cost = float(data.get('average_buy_price', 0))
                current = float(data.get('price', 0))
                market_value = float(data.get('equity', shares * current))
                pct_change = float(data.get('percent_change', 0))

                cost_basis = shares * avg_cost
                total_return = market_value - cost_basis

                total_value += market_value

                positions.append(RobinhoodPosition(
                    ticker=ticker,
                    shares=shares,
                    avg_cost=avg_cost,
                    current_price=current,
                    market_value=market_value,
                    total_return=total_return,
                    total_return_pct=pct_change,
                    equity_pct=0
                ))

            # Calculate percentages
            for pos in positions:
                pos.equity_pct = (pos.market_value / total_value * 100) if total_value > 0 else 0

            self.positions = positions
            self._save_cache()

            # Logout for security
            rh.logout()

            return True, f"Imported {len(positions)} positions via API"

        except Exception as e:
            return False, f"API error: {e}"

    # =========================================================================
    # OUTPUT METHODS
    # =========================================================================

    def get_positions(self) -> List[RobinhoodPosition]:
        """Get all positions"""
        return self.positions

    def get_tickers(self) -> List[str]:
        """Get list of held tickers"""
        return [p.ticker for p in self.positions]

    def get_position(self, ticker: str) -> Optional[RobinhoodPosition]:
        """Get specific position"""
        ticker = ticker.upper()
        for pos in self.positions:
            if pos.ticker == ticker:
                return pos
        return None

    def get_summary(self) -> Dict:
        """Get portfolio summary"""
        total_value = sum(p.market_value for p in self.positions)
        total_cost = sum(p.shares * p.avg_cost for p in self.positions)
        total_return = total_value - total_cost
        return_pct = (total_return / total_cost * 100) if total_cost > 0 else 0

        return {
            'total_positions': len(self.positions),
            'total_value': total_value,
            'total_cost': total_cost,
            'total_return': total_return,
            'total_return_pct': return_pct,
            'last_updated': self.last_updated,
            'tickers': self.get_tickers()
        }

    def print_positions(self):
        """Print positions table"""
        print("\n" + "="*80)
        print("   ROBINHOOD POSITIONS")
        if self.last_updated:
            print(f"   Last Updated: {self.last_updated}")
        print("="*80)

        if not self.positions:
            print("   No positions loaded. Use import_from_csv() or add_position_manual()")
            return

        print(f"\n{'Ticker':<8} {'Shares':>10} {'Avg Cost':>10} {'Current':>10} {'Value':>12} {'Return':>10} {'%':>8}")
        print("-"*80)

        for pos in sorted(self.positions, key=lambda x: x.market_value, reverse=True):
            print(f"{pos.ticker:<8} {pos.shares:>10.2f} ${pos.avg_cost:>8.2f} ${pos.current_price:>8.2f} "
                  f"${pos.market_value:>10.2f} ${pos.total_return:>8.2f} {pos.total_return_pct:>7.1f}%")

        summary = self.get_summary()
        print("-"*80)
        print(f"{'TOTAL':<8} {'':<10} {'':<10} {'':<10} "
              f"${summary['total_value']:>10.2f} ${summary['total_return']:>8.2f} {summary['total_return_pct']:>7.1f}%")
        print("="*80)

    def export_for_two_brain(self) -> Dict[str, Dict]:
        """
        Export positions in format for Two-Brain System's Steward.
        Maps Robinhood positions to Steward Position objects.
        """
        steward_positions = {}

        for pos in self.positions:
            steward_positions[pos.ticker] = {
                'id': f"rh_{pos.ticker}_{datetime.now().strftime('%Y%m%d')}",
                'ticker': pos.ticker,
                'bucket': 'income',  # Default, can be reclassified
                'entry_date': datetime.now().isoformat(),  # Unknown from RH
                'entry_price': pos.avg_cost,
                'shares': pos.shares,
                'cost_basis': pos.shares * pos.avg_cost,
                'gate_card_id': 'imported_rh',
                'thesis': 'Imported from Robinhood',
                'invalidation': 'TBD - set invalidation criteria',
                'exit_trigger': 'TBD - set exit trigger',
                'current_price': pos.current_price,
                'current_value': pos.market_value,
                'unrealized_pnl': pos.total_return,
                'unrealized_pnl_pct': pos.total_return_pct,
                'days_held': 0,
                'max_drawdown': 0,
                'highest_price': pos.current_price,
                'options_legs': []
            }

        return steward_positions


# ==============================================================================
# CLI INTERFACE
# ==============================================================================

def main():
    """CLI for Robinhood import"""
    import sys

    importer = RobinhoodImporter()

    print("\n" + "="*60)
    print("   ROBINHOOD POSITION IMPORTER")
    print("   For Two-Brain Trading System")
    print("="*60)

    if len(sys.argv) > 1:
        command = sys.argv[1].lower()

        if command == 'csv' and len(sys.argv) > 2:
            csv_path = sys.argv[2]
            success, msg = importer.import_from_csv(csv_path)
            print(f"\n{msg}")

        elif command == 'add' and len(sys.argv) >= 5:
            ticker = sys.argv[2]
            shares = float(sys.argv[3])
            avg_cost = float(sys.argv[4])
            current = float(sys.argv[5]) if len(sys.argv) > 5 else None
            success, msg = importer.add_position_manual(ticker, shares, avg_cost, current)
            print(f"\n{msg}")

        elif command == 'remove' and len(sys.argv) > 2:
            ticker = sys.argv[2]
            success, msg = importer.remove_position(ticker)
            print(f"\n{msg}")

        elif command == 'show':
            importer.print_positions()

        elif command == 'export':
            export = importer.export_for_two_brain()
            print(json.dumps(export, indent=2))

        else:
            print("\nUsage:")
            print("  python robinhood_import.py csv <path>     - Import from CSV")
            print("  python robinhood_import.py add <ticker> <shares> <avg_cost> [current]")
            print("  python robinhood_import.py remove <ticker>")
            print("  python robinhood_import.py show           - Show positions")
            print("  python robinhood_import.py export         - Export for Two-Brain")

    else:
        # Interactive mode
        importer.print_positions()

        print("\nQuick start:")
        print("1. Export CSV from Robinhood (Account -> Statements)")
        print("2. Run: python robinhood_import.py csv your_file.csv")
        print("3. Or add manually: python robinhood_import.py add AAPL 10 150.00")


if __name__ == "__main__":
    main()
