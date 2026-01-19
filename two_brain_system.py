#!/usr/bin/env python3
"""
Two-Brain Trading System
========================

A cognitive architecture that separates DISCOVERY (Scout) from MANAGEMENT (Steward)
to prevent mode contamination and improve decision quality.

Brain A - Scout (Hunter): Finds opportunities, writes Gate Cards, NEVER trades
Brain B - Steward (Farmer): Manages positions, follows rules, NEVER adds new tickers

The Gate: Policy layer that enforces separation and tracks decisions

Based on the principle: "Hunting doesn't contaminate managing,
and managing doesn't kill your curiosity."
"""

import json
import os
import sys
from datetime import datetime, timedelta
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Optional, Tuple, Any
from enum import Enum
from pathlib import Path
import hashlib

# Add parent path for imports
sys.path.insert(0, str(Path(__file__).parent))

# Import existing agents (using actual function names from ai_stock_agent_analysis.py)
from ai_stock_agent_analysis import (
    agent_alchemy_screen,
    agent_tepper_valuation,
    agent_value_score,
    agent_ricci_peers,
    agent_deltalag,
    agent_magnet_confirmation,
    agent_mshgfn_timing,
    agent_finrs_risk,
    agent_dynamic_ml_vote,
    agent_distributional_risk,
    DataCache,
    CONFIG
)
from finrs_portfolio_manager import FinRSPortfolioManager


def prefetch_stock_data(tickers, verbose=True):
    """Wrapper to prefetch data using DataCache"""
    cache = DataCache(use_openbb=False)
    cache.prefetch(tickers, verbose=verbose)

    # Return dict format expected by Scout
    result = {
        'info': cache.stock_info,
        'prices': {},
        'returns': cache.returns_data,
        'correlation': cache.correlation_matrix
    }

    # Convert price data to per-ticker format
    if cache.price_data is not None:
        for ticker in tickers:
            if ticker in cache.price_data.columns:
                result['prices'][ticker] = cache.price_data[[ticker]].rename(columns={ticker: 'Close'})
            elif hasattr(cache.price_data, 'name') and cache.price_data.name == ticker:
                result['prices'][ticker] = cache.price_data.to_frame(name='Close')

    return result


# ==============================================================================
# ENUMS AND DATA CLASSES
# ==============================================================================

class Bucket(Enum):
    """Position bucket classification"""
    CORE = "core"           # 5-7 names, highest conviction, longer horizon
    INCOME = "income"       # Premium-focused, can rotate
    EXPEDITION = "expedition"  # Small sizing, strict stop/exit, time-boxed


class RiskLevel(Enum):
    """Risk classification for positions"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class Structure(Enum):
    """Trade structure types"""
    SHARES = "shares"
    CSP = "cash_secured_put"
    CC = "covered_call"
    CALL_SPREAD = "call_spread"
    PUT_SPREAD = "put_spread"
    IRON_CONDOR = "iron_condor"


class GateStatus(Enum):
    """Gate Card approval status"""
    DRAFT = "draft"
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPIRED = "expired"
    EXECUTED = "executed"


@dataclass
class GateCard:
    """
    The core interface between Scout and Steward.
    Everything must pass through a Gate Card to be tradeable.
    """
    # Identity
    id: str = ""
    ticker: str = ""
    created_at: str = ""

    # Thesis (required)
    thesis: str = ""  # 1 sentence max
    invalidation: str = ""  # What proves me wrong?

    # Triggers
    entry_trigger: str = ""  # Price/vol/flow condition
    exit_trigger: str = ""   # When to close

    # Risk Management
    max_risk_dollars: float = 0.0
    max_risk_percent: float = 0.0
    time_horizon_days: int = 0

    # Structure
    suggested_structure: str = "shares"
    bucket: str = "expedition"

    # Scoring (from Scout agents)
    confidence_score: float = 0.0
    agent_scores: Dict[str, Any] = field(default_factory=dict)

    # Status
    status: str = "draft"
    approved_at: Optional[str] = None
    approved_by: str = ""  # "weekly_review" or "manual"
    rejection_reason: str = ""

    # Execution tracking
    executed_at: Optional[str] = None
    execution_price: float = 0.0
    position_id: str = ""

    def __post_init__(self):
        if not self.id:
            self.id = self._generate_id()
        if not self.created_at:
            self.created_at = datetime.now().isoformat()

    def _generate_id(self) -> str:
        """Generate unique ID for gate card"""
        data = f"{self.ticker}{self.created_at}{self.thesis}"
        return hashlib.md5(data.encode()).hexdigest()[:12]

    def is_valid(self) -> Tuple[bool, List[str]]:
        """Check if gate card has all required fields"""
        errors = []
        if not self.ticker:
            errors.append("Missing ticker")
        if not self.thesis or len(self.thesis) > 200:
            errors.append("Thesis must be 1-200 characters")
        if not self.invalidation:
            errors.append("Missing invalidation criteria")
        if not self.entry_trigger:
            errors.append("Missing entry trigger")
        if not self.exit_trigger:
            errors.append("Missing exit trigger")
        if self.max_risk_dollars <= 0 and self.max_risk_percent <= 0:
            errors.append("Must specify max risk ($ or %)")
        if self.time_horizon_days <= 0:
            errors.append("Must specify time horizon")

        return len(errors) == 0, errors

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> 'GateCard':
        return cls(**data)


@dataclass
class Position:
    """Active position managed by Steward"""
    id: str
    ticker: str
    bucket: str

    # Entry
    entry_date: str
    entry_price: float
    shares: float
    cost_basis: float

    # Gate Card reference
    gate_card_id: str
    thesis: str
    invalidation: str
    exit_trigger: str

    # Options (if any)
    options_legs: List[Dict] = field(default_factory=list)

    # Current state
    current_price: float = 0.0
    current_value: float = 0.0
    unrealized_pnl: float = 0.0
    unrealized_pnl_pct: float = 0.0
    days_held: int = 0

    # Risk metrics
    max_drawdown: float = 0.0
    highest_price: float = 0.0

    # Steward rules
    roll_triggered: bool = False
    stop_triggered: bool = False
    target_triggered: bool = False
    time_stop_triggered: bool = False


@dataclass
class StewardAction:
    """Action recommended by Steward"""
    position_id: str
    ticker: str
    action_type: str  # hold, roll, close, hedge, reduce, add
    reason: str
    rule_triggered: str
    urgency: str  # low, medium, high
    details: Dict = field(default_factory=dict)
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


# ==============================================================================
# THE GATE - Policy & Memory Layer
# ==============================================================================

class TheGate:
    """
    The Gate enforces separation between Scout and Steward.

    Rules:
    1. No same-day discover -> buy
    2. Steward trades only from checklist
    3. Scout cannot look at P/L
    4. Steward cannot browse new tickers
    """

    def __init__(self, config_file: str = "gate_config.json"):
        self.config_file = config_file
        self.gate_cards_file = "gate_cards.json"
        self.positions_file = "steward_positions.json"
        self.decisions_log = "gate_decisions.json"

        # Load configuration
        self.config = self._load_config()
        self.gate_cards: List[GateCard] = self._load_gate_cards()
        self.positions: Dict[str, Position] = self._load_positions()
        self.decisions: List[Dict] = self._load_decisions()

    def _load_config(self) -> dict:
        """Load or create default configuration"""
        defaults = {
            # Portfolio Constitution
            "core_tickers": [],  # User's 5-7 highest conviction names
            "max_core_positions": 7,
            "max_income_positions": 10,
            "max_expedition_positions": 5,

            # Risk Limits
            "max_expedition_size_pct": 2.0,  # Max 2% per expedition
            "max_core_size_pct": 15.0,       # Max 15% per core position
            "max_income_size_pct": 8.0,      # Max 8% per income position
            "max_total_expedition_pct": 10.0,  # Max 10% total in expeditions
            "max_drawdown_pct": 20.0,        # Max portfolio drawdown

            # Time Rules
            "same_day_entry_blocked": True,  # THE KEY RULE
            "min_hours_before_entry": 24,    # Minimum cooling off period
            "max_expedition_days": 10,       # Auto-review expeditions

            # Income Engine Rules
            "min_iv_rank_for_premium": 30,   # Don't sell premium below this
            "cc_delta_range": [0.15, 0.30],  # Covered call delta targets
            "csp_delta_range": [0.20, 0.35], # CSP delta targets
            "roll_at_profit_pct": 50,        # Roll when 50% profit captured
            "roll_at_delta_above": 0.50,     # Roll if delta exceeds this

            # Earnings Rules
            "no_new_short_within_days": 14,  # No new short options within 14 days of earnings

            # Steward Checklist Items
            "steward_checklist": [
                "earnings_within_14_days",
                "iv_rank_sufficient",
                "delta_in_target_band",
                "roll_rule_triggered",
                "max_position_risk_ok"
            ],

            # Scout Quality Filters
            "scout_checklist": [
                "one_reason_to_move",
                "falsification_data",
                "catalyst_window",
                "not_extended",
                "liquidity_ok"
            ]
        }

        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r') as f:
                    saved = json.load(f)
                    defaults.update(saved)
            except:
                pass

        return defaults

    def _load_gate_cards(self) -> List[GateCard]:
        """Load existing gate cards"""
        if os.path.exists(self.gate_cards_file):
            try:
                with open(self.gate_cards_file, 'r') as f:
                    data = json.load(f)
                    return [GateCard.from_dict(d) for d in data]
            except:
                pass
        return []

    def _load_positions(self) -> Dict[str, Position]:
        """Load Steward-managed positions"""
        if os.path.exists(self.positions_file):
            try:
                with open(self.positions_file, 'r') as f:
                    data = json.load(f)
                    return {k: Position(**v) for k, v in data.items()}
            except:
                pass
        return {}

    def _load_decisions(self) -> List[Dict]:
        """Load decision audit log"""
        if os.path.exists(self.decisions_log):
            try:
                with open(self.decisions_log, 'r') as f:
                    return json.load(f)
            except:
                pass
        return []

    def save_all(self):
        """Persist all state"""
        with open(self.config_file, 'w') as f:
            json.dump(self.config, f, indent=2)

        with open(self.gate_cards_file, 'w') as f:
            json.dump([gc.to_dict() for gc in self.gate_cards], f, indent=2)

        with open(self.positions_file, 'w') as f:
            json.dump({k: asdict(v) for k, v in self.positions.items()}, f, indent=2)

        with open(self.decisions_log, 'w') as f:
            json.dump(self.decisions[-1000:], f, indent=2)  # Keep last 1000

    def log_decision(self, brain: str, action: str, ticker: str,
                     reason: str, rule: str = "", blocked: bool = False):
        """Log every decision for audit trail"""
        self.decisions.append({
            "timestamp": datetime.now().isoformat(),
            "brain": brain,  # "scout" or "steward"
            "action": action,
            "ticker": ticker,
            "reason": reason,
            "rule_triggered": rule,
            "blocked": blocked
        })

    # Gate Card Management
    def submit_gate_card(self, card: GateCard) -> Tuple[bool, str]:
        """Scout submits a gate card - does NOT approve it"""
        is_valid, errors = card.is_valid()
        if not is_valid:
            return False, f"Invalid gate card: {', '.join(errors)}"

        card.status = GateStatus.PENDING.value
        self.gate_cards.append(card)
        self.log_decision("scout", "submit_card", card.ticker,
                         f"Gate card submitted: {card.thesis}")
        self.save_all()
        return True, f"Gate card {card.id} submitted for review"

    def approve_gate_card(self, card_id: str, approved_by: str = "weekly_review") -> Tuple[bool, str]:
        """Approve a gate card (during weekly capital allocation meeting)"""
        for card in self.gate_cards:
            if card.id == card_id:
                if card.status != GateStatus.PENDING.value:
                    return False, f"Card is {card.status}, cannot approve"

                card.status = GateStatus.APPROVED.value
                card.approved_at = datetime.now().isoformat()
                card.approved_by = approved_by

                self.log_decision("gate", "approve_card", card.ticker,
                                 f"Approved by {approved_by}", "weekly_review")
                self.save_all()
                return True, f"Gate card {card_id} approved"

        return False, f"Gate card {card_id} not found"

    def can_execute_card(self, card_id: str) -> Tuple[bool, str]:
        """Check if a gate card can be executed (same-day rule, etc.)"""
        for card in self.gate_cards:
            if card.id == card_id:
                if card.status != GateStatus.APPROVED.value:
                    return False, f"Card not approved (status: {card.status})"

                # Same-day rule
                if self.config["same_day_entry_blocked"]:
                    created = datetime.fromisoformat(card.created_at)
                    hours_since = (datetime.now() - created).total_seconds() / 3600
                    min_hours = self.config["min_hours_before_entry"]

                    if hours_since < min_hours:
                        remaining = min_hours - hours_since
                        return False, f"Same-day rule: {remaining:.1f} hours remaining"

                # Check bucket limits
                bucket = Bucket(card.bucket)
                current_count = sum(1 for p in self.positions.values()
                                   if p.bucket == bucket.value)

                if bucket == Bucket.CORE and current_count >= self.config["max_core_positions"]:
                    return False, "Core positions at maximum"
                if bucket == Bucket.EXPEDITION and current_count >= self.config["max_expedition_positions"]:
                    return False, "Expedition positions at maximum"

                return True, "Ready to execute"

        return False, f"Gate card {card_id} not found"

    def get_approved_cards(self) -> List[GateCard]:
        """Get all approved cards ready for execution"""
        approved = []
        for card in self.gate_cards:
            if card.status == GateStatus.APPROVED.value:
                can_exec, reason = self.can_execute_card(card.id)
                if can_exec:
                    approved.append(card)
        return approved

    def get_pending_cards(self) -> List[GateCard]:
        """Get cards pending review"""
        return [c for c in self.gate_cards if c.status == GateStatus.PENDING.value]


# ==============================================================================
# BRAIN A: SCOUT (Hunter)
# ==============================================================================

class ScoutBrain:
    """
    Brain A - The Hunter

    Purpose: Find new edges and opportunities
    Output: Gate Cards with thesis, triggers, and risk parameters
    Rule: Scout NEVER places a trade, NEVER sees P/L

    Uses existing agents for analysis:
    - Agent 1: Alchemy Screening
    - Agent 2: Tepper Valuation
    - Agent 3: Ricci Community
    - Agent 4: DeltaLag Signal
    - Agent 5: Magnet Network
    - Agent 6: MS-HGFN Timing
    - Agent 9B: Distributional Risk
    """

    def __init__(self, gate: TheGate):
        self.gate = gate
        self.cache = {}

    def scan_universe(self, tickers: List[str], verbose: bool = True) -> List[GateCard]:
        """
        Scan a universe of stocks and generate Gate Cards for promising candidates.
        Scout does NOT see any portfolio P/L or positions.
        """
        if verbose:
            print("\n" + "="*70)
            print("   SCOUT BRAIN - DISCOVERY MODE")
            print("   Rule: No trading, no P/L visibility, output = Gate Cards only")
            print("="*70)

        # Prefetch data for all candidates
        if verbose:
            print(f"\n[Scout] Scanning {len(tickers)} candidates...")

        self.cache = prefetch_stock_data(tickers, verbose=verbose)

        gate_cards = []

        for ticker in tickers:
            if verbose:
                print(f"\n--- SCOUT ANALYZING: {ticker} ---")

            card = self._analyze_candidate(ticker, verbose)
            if card:
                gate_cards.append(card)

        # Sort by confidence score
        gate_cards.sort(key=lambda x: x.confidence_score, reverse=True)

        if verbose:
            print(f"\n[Scout] Generated {len(gate_cards)} Gate Cards")
            self._print_scout_summary(gate_cards)

        return gate_cards

    def _analyze_candidate(self, ticker: str, verbose: bool = True) -> Optional[GateCard]:
        """Run all Scout agents on a candidate"""
        agent_scores = {}

        try:
            # Get cached info for this ticker
            info = self.cache.get('info', {}).get(ticker, {})
            prices = self.cache.get('prices', {}).get(ticker)

            if prices is None or prices.empty:
                if verbose:
                    print(f"  [Scout] {ticker}: No price data, skipping")
                return None

            # Agent 1: Alchemy Screen (check FCF and market cap)
            fcf = info.get('freeCashflow')
            market_cap = info.get('marketCap', 0)
            shares = info.get('sharesOutstanding', 1)
            price = prices['Close'].iloc[-1] if not prices.empty else 0

            fcf_yield = (fcf / market_cap * 100) if (fcf and market_cap) else 0
            passed_alchemy = fcf_yield > 0 and market_cap < CONFIG['alchemy']['max_market_cap']

            agent_scores['alchemy'] = {
                'passed': passed_alchemy,
                'fcf_yield': fcf_yield,
                'market_cap': market_cap
            }

            if not passed_alchemy:
                if verbose:
                    print(f"  [Scout] {ticker}: Failed Alchemy (FCF: {fcf_yield:.1f}%), skipping")
                return None

            if verbose:
                print(f"  [+] Alchemy: FCF Yield {fcf_yield:.1f}%, MCap ${market_cap/1e9:.1f}B")

            # Agent 2: Tepper Valuation
            try:
                passed_val, implied_growth, metrics = agent_tepper_valuation(
                    ticker, self.cache, verbose=False
                )
                agent_scores['tepper'] = {
                    'passed': passed_val,
                    'implied_growth': implied_growth,
                    'metrics': metrics
                }
                if verbose:
                    print(f"  [i] Tepper: Implied growth {implied_growth:.1%}")
            except:
                agent_scores['tepper'] = {'passed': False, 'implied_growth': 0, 'metrics': {}}

            # Agent 2B: Value Score
            try:
                value_score, value_details = agent_value_score(ticker, self.cache, verbose=False)
                agent_scores['value'] = {'score': value_score, 'details': value_details}
                if verbose:
                    print(f"  [i] Value Score: {value_score}/100")
            except:
                agent_scores['value'] = {'score': 0, 'details': {}}

            # Agent 3: Ricci Peers (find correlated stocks)
            try:
                all_tickers = list(self.cache.get('prices', {}).keys())
                cluster = agent_ricci_peers(ticker, all_tickers, self.cache, verbose=False)
                agent_scores['ricci'] = {'cluster': cluster}
                if verbose and cluster:
                    print(f"  [+] Ricci Cluster: {cluster[:3]}")
            except:
                cluster = []
                agent_scores['ricci'] = {'cluster': []}

            # Agent 5: Magnet Network (cluster momentum)
            try:
                passed_mag, momentum = agent_magnet_confirmation(cluster, verbose=False)
                direction = 'bullish' if momentum > 0.01 else ('bearish' if momentum < -0.01 else 'neutral')
                agent_scores['magnet'] = {
                    'passed': passed_mag,
                    'direction': direction,
                    'momentum': momentum
                }
                if verbose:
                    print(f"  [i] Magnet: {direction} ({momentum:+.1%})")
            except:
                agent_scores['magnet'] = {'passed': False, 'direction': 'neutral', 'momentum': 0}

            # Agent 6: MS-HGFN Timing
            try:
                passed_timing, timing_data = agent_mshgfn_timing(
                    ticker, self.cache, verbose=False
                )
                agent_scores['timing'] = {
                    'passed': passed_timing,
                    'data': timing_data if isinstance(timing_data, dict) else {}
                }
                if verbose:
                    alignment = timing_data.get('alignment', 0) if isinstance(timing_data, dict) else 0
                    print(f"  [i] Timing: {alignment}/3 aligned")
            except:
                agent_scores['timing'] = {'passed': False, 'data': {}}

            # Agent 8: Dynamic Manager ML
            try:
                passed_ml, ml_prob, ml_data = agent_dynamic_ml_vote(
                    ticker, self.cache, verbose=False
                )
                agent_scores['ml'] = {
                    'passed': passed_ml,
                    'probability': ml_prob,
                    'data': ml_data if isinstance(ml_data, dict) else {}
                }
                if verbose:
                    print(f"  [i] ML Vote: {ml_prob:.0%} bullish")
            except:
                agent_scores['ml'] = {'passed': False, 'probability': 0.5, 'data': {}}

            # Calculate confidence score
            confidence = self._calculate_confidence(agent_scores)

            # Only create gate card if confidence is reasonable
            if confidence < 0.3:
                if verbose:
                    print(f"  [Scout] {ticker}: Low confidence ({confidence:.1%}), no card")
                return None

            # Generate Gate Card
            card = self._create_gate_card(ticker, agent_scores, confidence, verbose)

            return card

        except Exception as e:
            if verbose:
                print(f"  [Scout] Error analyzing {ticker}: {e}")
            return None

    def _calculate_confidence(self, scores: Dict) -> float:
        """Calculate overall confidence from agent scores"""
        confidence = 0.0
        weights = {
            'alchemy': 0.15,
            'tepper': 0.15,
            'magnet': 0.20,
            'timing': 0.25,
            'ml': 0.25
        }

        if scores.get('alchemy', {}).get('passed'):
            confidence += weights['alchemy']

        if scores.get('tepper', {}).get('passed'):
            confidence += weights['tepper']

        if scores.get('magnet', {}).get('passed'):
            confidence += weights['magnet']
        elif scores.get('magnet', {}).get('direction') == 'neutral':
            confidence += weights['magnet'] * 0.5

        if scores.get('timing', {}).get('passed'):
            confidence += weights['timing']

        ml_prob = scores.get('ml', {}).get('probability', 0.5)
        if ml_prob > 0.5:
            confidence += weights['ml'] * ml_prob

        return min(confidence, 1.0)

    def _create_gate_card(self, ticker: str, scores: Dict,
                          confidence: float, verbose: bool) -> GateCard:
        """Create a Gate Card from analysis"""
        timing = scores.get('timing', {}).get('data', {})
        tepper = scores.get('tepper', {})

        # Auto-generate thesis based on analysis
        thesis_parts = []
        if scores.get('alchemy', {}).get('fcf_yield', 0) > 3:
            thesis_parts.append("strong FCF yield")
        if tepper.get('implied_growth', 100) < 5:
            thesis_parts.append("priced below growth")
        if scores.get('timing', {}).get('passed'):
            thesis_parts.append("trend aligned")
        if scores.get('magnet', {}).get('direction') == 'bullish':
            thesis_parts.append("sector momentum")

        thesis = f"{ticker}: " + ", ".join(thesis_parts) if thesis_parts else f"{ticker}: Multi-agent consensus"

        # Auto-generate invalidation
        invalidation_parts = []
        if timing.get('support'):
            invalidation_parts.append(f"break below ${timing['support']:.2f}")
        invalidation_parts.append("trend reversal on 3 timeframes")
        invalidation = " OR ".join(invalidation_parts)

        # Determine bucket based on confidence
        if confidence >= 0.7:
            bucket = Bucket.INCOME.value
            structure = Structure.CSP.value if confidence > 0.8 else Structure.SHARES.value
        else:
            bucket = Bucket.EXPEDITION.value
            structure = Structure.SHARES.value

        # Risk parameters based on bucket
        if bucket == Bucket.EXPEDITION.value:
            max_risk_pct = self.gate.config.get('max_expedition_size_pct', 2.0)
            time_horizon = min(10, self.gate.config.get('max_expedition_days', 10))
        else:
            max_risk_pct = self.gate.config.get('max_income_size_pct', 8.0)
            time_horizon = 30

        card = GateCard(
            ticker=ticker,
            thesis=thesis[:200],  # Enforce length limit
            invalidation=invalidation,
            entry_trigger=f"Price holds above 20d MA, volume confirms",
            exit_trigger=f"20% gain OR invalidation triggered OR {time_horizon} days",
            max_risk_percent=max_risk_pct,
            time_horizon_days=time_horizon,
            suggested_structure=structure,
            bucket=bucket,
            confidence_score=confidence,
            agent_scores=scores
        )

        if verbose:
            print(f"\n  [Scout] Created Gate Card for {ticker}")
            print(f"    Thesis: {card.thesis}")
            print(f"    Confidence: {confidence:.1%}")
            print(f"    Bucket: {bucket}")
            print(f"    Structure: {structure}")

        return card

    def _print_scout_summary(self, cards: List[GateCard]):
        """Print Scout session summary"""
        print("\n" + "="*70)
        print("   SCOUT SUMMARY - Gate Cards Generated")
        print("="*70)

        if not cards:
            print("   No opportunities found meeting criteria")
            return

        print(f"\n{'Ticker':<8} {'Confidence':<12} {'Bucket':<12} {'Thesis'}")
        print("-"*70)

        for card in cards[:10]:  # Top 10
            thesis_preview = card.thesis[:40] + "..." if len(card.thesis) > 40 else card.thesis
            print(f"{card.ticker:<8} {card.confidence_score:>10.1%}  {card.bucket:<12} {thesis_preview}")

        print("\n" + "-"*70)
        print(f"Total Cards: {len(cards)}")
        print("Cards require approval before execution (no same-day trades)")
        print("="*70)


# ==============================================================================
# BRAIN B: STEWARD (Farmer)
# ==============================================================================

class StewardBrain:
    """
    Brain B - The Farmer

    Purpose: Manage existing positions and generate income
    Output: Adjustments, rolls, hedges, exits (from checklist only)
    Rule: Steward NEVER adds a new ticker, NEVER browses

    Works from:
    - Pre-approved Gate Cards only
    - Position management checklist
    - Rule-based triggers
    """

    def __init__(self, gate: TheGate, portfolio_manager: FinRSPortfolioManager = None):
        self.gate = gate
        self.pm = portfolio_manager or FinRSPortfolioManager()
        self.cache = {}

    def generate_daily_plan(self, verbose: bool = True) -> List[StewardAction]:
        """
        Generate Steward's daily management plan.

        Checks:
        1. Position P/L bands
        2. IV/earnings/news for held tickers ONLY
        3. Option expirations/roll windows
        4. Risk triggers

        Does NOT:
        - Browse new tickers
        - Look at market-wide opportunities
        - Add positions not from approved Gate Cards
        """
        if verbose:
            print("\n" + "="*70)
            print("   STEWARD BRAIN - MANAGEMENT MODE")
            print("   Rule: Manage only, no browsing, checklist-based actions")
            print("="*70)

        actions = []
        positions = self.gate.positions

        if not positions:
            if verbose:
                print("\n[Steward] No positions to manage")
            return actions

        # Prefetch data for held tickers ONLY
        held_tickers = list(positions.keys())
        if verbose:
            print(f"\n[Steward] Managing {len(held_tickers)} positions...")

        self.cache = prefetch_stock_data(held_tickers, verbose=False)

        # Update position data
        self._update_positions()

        # Run checklist for each position
        for ticker, position in positions.items():
            if verbose:
                print(f"\n--- STEWARD CHECK: {ticker} ---")

            position_actions = self._check_position(position, verbose)
            actions.extend(position_actions)

        # Check for approved Gate Cards ready to execute
        approved_cards = self.gate.get_approved_cards()
        if approved_cards and verbose:
            print(f"\n[Steward] {len(approved_cards)} approved cards ready for execution")

        # Sort by urgency
        actions.sort(key=lambda x: {'high': 0, 'medium': 1, 'low': 2}.get(x.urgency, 3))

        if verbose:
            self._print_steward_plan(actions, approved_cards)

        return actions

    def _update_positions(self):
        """Update position metrics from market data"""
        for ticker, position in self.gate.positions.items():
            if ticker in self.cache.get('prices', {}):
                prices = self.cache['prices'][ticker]
                if not prices.empty:
                    current = prices['Close'].iloc[-1]
                    position.current_price = current
                    position.current_value = current * position.shares
                    position.unrealized_pnl = position.current_value - position.cost_basis
                    position.unrealized_pnl_pct = position.unrealized_pnl / position.cost_basis * 100

                    # Update highest price for trailing stop
                    position.highest_price = max(position.highest_price, current)

                    # Calculate days held
                    entry = datetime.fromisoformat(position.entry_date)
                    position.days_held = (datetime.now() - entry).days

    def _check_position(self, position: Position, verbose: bool) -> List[StewardAction]:
        """Run Steward checklist on a position"""
        actions = []
        ticker = position.ticker

        # Rule 1: Drawdown Stop
        if position.unrealized_pnl_pct < -15:
            position.stop_triggered = True
            actions.append(StewardAction(
                position_id=position.id,
                ticker=ticker,
                action_type="close",
                reason=f"Drawdown stop triggered ({position.unrealized_pnl_pct:.1f}%)",
                rule_triggered="max_drawdown_position",
                urgency="high"
            ))
            if verbose:
                print(f"  [!] STOP TRIGGERED: {position.unrealized_pnl_pct:.1f}% loss")

        # Rule 2: Profit Target
        elif position.unrealized_pnl_pct > 20:
            position.target_triggered = True
            actions.append(StewardAction(
                position_id=position.id,
                ticker=ticker,
                action_type="reduce",
                reason=f"Profit target reached ({position.unrealized_pnl_pct:.1f}%)",
                rule_triggered="profit_target",
                urgency="medium",
                details={"reduce_pct": 50}  # Take half off
            ))
            if verbose:
                print(f"  [+] TARGET: Consider taking profits ({position.unrealized_pnl_pct:.1f}%)")

        # Rule 3: Time Stop (Expeditions)
        if position.bucket == Bucket.EXPEDITION.value:
            max_days = self.gate.config.get('max_expedition_days', 10)
            if position.days_held >= max_days:
                position.time_stop_triggered = True
                actions.append(StewardAction(
                    position_id=position.id,
                    ticker=ticker,
                    action_type="review",
                    reason=f"Expedition time limit ({position.days_held} days)",
                    rule_triggered="time_stop",
                    urgency="medium"
                ))
                if verbose:
                    print(f"  [!] TIME STOP: Expedition at {position.days_held} days")

        # Rule 4: Invalidation Check
        # (Would check against original thesis invalidation criteria)

        # Rule 5: Trailing Stop (from highest price)
        if position.highest_price > 0:
            trailing_pct = (position.current_price - position.highest_price) / position.highest_price * 100
            if trailing_pct < -10:
                actions.append(StewardAction(
                    position_id=position.id,
                    ticker=ticker,
                    action_type="close",
                    reason=f"Trailing stop ({trailing_pct:.1f}% from high)",
                    rule_triggered="trailing_stop",
                    urgency="high"
                ))
                if verbose:
                    print(f"  [!] TRAILING STOP: {trailing_pct:.1f}% from high")

        # If no actions, log hold
        if not actions:
            actions.append(StewardAction(
                position_id=position.id,
                ticker=ticker,
                action_type="hold",
                reason="All rules pass, continue holding",
                rule_triggered="none",
                urgency="low"
            ))
            if verbose:
                print(f"  [OK] HOLD: P/L {position.unrealized_pnl_pct:+.1f}%, {position.days_held}d")

        return actions

    def _print_steward_plan(self, actions: List[StewardAction],
                           approved_cards: List[GateCard]):
        """Print Steward's daily plan"""
        print("\n" + "="*70)
        print("   STEWARD DAILY PLAN")
        print("="*70)

        # Critical actions first
        critical = [a for a in actions if a.urgency == 'high']
        if critical:
            print("\n[!] CRITICAL ACTIONS:")
            for a in critical:
                print(f"    {a.ticker}: {a.action_type.upper()} - {a.reason}")

        # Medium priority
        medium = [a for a in actions if a.urgency == 'medium']
        if medium:
            print("\n[~] REVIEW:")
            for a in medium:
                print(f"    {a.ticker}: {a.action_type} - {a.reason}")

        # Holds
        holds = [a for a in actions if a.action_type == 'hold']
        if holds:
            print(f"\n[OK] HOLDING: {len(holds)} positions - no action needed")

        # Approved cards
        if approved_cards:
            print("\n[+] APPROVED FOR ENTRY (past cooling period):")
            for card in approved_cards:
                print(f"    {card.ticker}: {card.thesis[:50]}")

        print("\n" + "="*70)


# ==============================================================================
# TWO-BRAIN COORDINATOR
# ==============================================================================

class TwoBrainSystem:
    """
    Main coordinator for the Two-Brain Trading System.

    Orchestrates Scout and Steward while enforcing The Gate's rules.
    Provides the daily/weekly workflow interface.
    """

    def __init__(self, config_file: str = "gate_config.json"):
        self.gate = TheGate(config_file)
        self.scout = ScoutBrain(self.gate)
        self.steward = StewardBrain(self.gate)

    def morning_steward_check(self, verbose: bool = True) -> List[StewardAction]:
        """
        Morning routine: Steward checks positions first.
        Quick review of what needs attention TODAY.
        """
        if verbose:
            print("\n" + "#"*70)
            print("   MORNING CHECK - STEWARD FIRST")
            print("   (Scout mode blocked until this completes)")
            print("#"*70)

        return self.steward.generate_daily_plan(verbose)

    def scout_session(self, tickers: List[str], verbose: bool = True) -> List[GateCard]:
        """
        Scout session: Find new opportunities.
        Returns Gate Cards for review, does NOT trade.
        """
        if verbose:
            print("\n" + "#"*70)
            print("   SCOUT SESSION - DISCOVERY")
            print("   (No trading, no P/L visibility)")
            print("#"*70)

        cards = self.scout.scan_universe(tickers, verbose)

        # Auto-submit to gate (still requires approval)
        for card in cards:
            success, msg = self.gate.submit_gate_card(card)
            if verbose:
                print(f"  Submitted: {card.ticker} -> {msg}")

        return cards

    def weekly_capital_meeting(self, verbose: bool = True):
        """
        Weekly capital allocation meeting.
        Review pending Gate Cards and approve/reject.
        """
        if verbose:
            print("\n" + "#"*70)
            print("   WEEKLY CAPITAL ALLOCATION MEETING")
            print("#"*70)

        pending = self.gate.get_pending_cards()

        if verbose:
            print(f"\n{len(pending)} Gate Cards pending review:")
            print("-"*70)
            print(f"{'ID':<14} {'Ticker':<8} {'Conf':<8} {'Bucket':<12} {'Thesis'}")
            print("-"*70)

            for card in pending:
                thesis = card.thesis[:35] + "..." if len(card.thesis) > 35 else card.thesis
                print(f"{card.id:<14} {card.ticker:<8} {card.confidence_score:>6.1%}  {card.bucket:<12} {thesis}")

        return pending

    def approve_cards(self, card_ids: List[str], verbose: bool = True):
        """Approve multiple Gate Cards (during weekly meeting)"""
        for card_id in card_ids:
            success, msg = self.gate.approve_gate_card(card_id, "weekly_review")
            if verbose:
                print(f"  {card_id}: {msg}")

    def get_portfolio_status(self, verbose: bool = True) -> Dict:
        """Get current portfolio status"""
        positions = self.gate.positions

        # Calculate totals by bucket
        buckets = {b.value: {'count': 0, 'value': 0} for b in Bucket}

        for pos in positions.values():
            bucket = pos.bucket
            buckets[bucket]['count'] += 1
            buckets[bucket]['value'] += pos.current_value

        status = {
            'total_positions': len(positions),
            'buckets': buckets,
            'pending_cards': len(self.gate.get_pending_cards()),
            'approved_cards': len(self.gate.get_approved_cards()),
            'core_tickers': self.gate.config.get('core_tickers', [])
        }

        if verbose:
            print("\n" + "="*70)
            print("   PORTFOLIO STATUS")
            print("="*70)
            print(f"\n  Positions: {status['total_positions']}")
            print(f"  Core: {buckets['core']['count']} / {self.gate.config['max_core_positions']}")
            print(f"  Income: {buckets['income']['count']} / {self.gate.config['max_income_positions']}")
            print(f"  Expedition: {buckets['expedition']['count']} / {self.gate.config['max_expedition_positions']}")
            print(f"\n  Pending Gate Cards: {status['pending_cards']}")
            print(f"  Ready to Execute: {status['approved_cards']}")

        return status

    def configure_core_tickers(self, tickers: List[str]):
        """Set your 5-7 core conviction tickers"""
        self.gate.config['core_tickers'] = tickers[:7]  # Max 7
        self.gate.save_all()
        print(f"Core tickers set: {', '.join(tickers[:7])}")

    def get_scoreboard(self, verbose: bool = True) -> Dict:
        """
        Weekly scoreboard tracking:
        - Scout: # cards written, # promoted, hit rate
        - Steward: premiums, drawdown control, rule compliance
        """
        decisions = self.gate.decisions

        # Scout metrics
        scout_decisions = [d for d in decisions if d['brain'] == 'scout']
        cards_written = len([d for d in scout_decisions if d['action'] == 'submit_card'])

        # Gate metrics
        gate_decisions = [d for d in decisions if d['brain'] == 'gate']
        cards_approved = len([d for d in gate_decisions if d['action'] == 'approve_card'])

        # Steward metrics
        steward_decisions = [d for d in decisions if d['brain'] == 'steward']

        scoreboard = {
            'scout': {
                'cards_written': cards_written,
                'cards_promoted': cards_approved,
            },
            'steward': {
                'total_decisions': len(steward_decisions),
                'rule_compliance': 100.0  # Would calculate from blocked actions
            },
            'system': {
                'discretionary_decisions': len([d for d in decisions if d.get('rule_triggered') == ''])
            }
        }

        if verbose:
            print("\n" + "="*70)
            print("   TWO-BRAIN SCOREBOARD")
            print("="*70)
            print(f"\n  SCOUT:")
            print(f"    Gate Cards Written: {scoreboard['scout']['cards_written']}")
            print(f"    Cards Promoted: {scoreboard['scout']['cards_promoted']}")
            print(f"\n  STEWARD:")
            print(f"    Decisions Made: {scoreboard['steward']['total_decisions']}")
            print(f"    Rule Compliance: {scoreboard['steward']['rule_compliance']:.0f}%")
            print(f"\n  SYSTEM:")
            print(f"    Discretionary Decisions: {scoreboard['system']['discretionary_decisions']}")
            print(f"    (Lower = better system)")

        return scoreboard

    # =========================================================================
    # INFERENCE MODE INTEGRATION
    # =========================================================================

    def reason(self, question: str, context: Dict = None, verbose: bool = True) -> Dict:
        """
        Route a reasoning question to the appropriate brain using inference modes.

        The question is classified into one of 12 reasoning modes, then
        dispatched to the appropriate brain (Scout, Steward, or Gate).

        Modes by Brain:
        - Scout (Strange Attractor): abduction, qualitative, equilibrium
        - Steward (Code Duality): deduction, syntactic, diagrammatic, metonymic, type_token
        - Gate (Tensegrity): induction, analogical, indexical, contrastive
        """
        try:
            from inference_modes import TwoBrainModeDispatcher
            dispatcher = TwoBrainModeDispatcher()
            result = dispatcher.dispatch(question, context)

            if verbose:
                print(f"\n[Inference] Question: {question[:50]}...")
                print(f"  Mode: {result['mode']}")
                print(f"  Architecture: {result['architecture']}")
                print(f"  Dispatched to: {result['dispatched_to']}")

            return result
        except ImportError:
            return {"error": "inference_modes.py not found"}

    def scout_think(self, question: str, context: Dict = None) -> Dict:
        """
        Force Scout-style reasoning (Strange Attractor architecture).
        Uses abduction, qualitative, or equilibrium modes.
        """
        try:
            from inference_modes import TwoBrainModeDispatcher
            dispatcher = TwoBrainModeDispatcher()
            return dispatcher.scout_reason(question, context)
        except ImportError:
            return {"error": "inference_modes.py not found"}

    def steward_think(self, question: str, context: Dict = None) -> Dict:
        """
        Force Steward-style reasoning (Code Duality architecture).
        Uses deduction, syntactic, or type_token modes.
        """
        try:
            from inference_modes import TwoBrainModeDispatcher
            dispatcher = TwoBrainModeDispatcher()
            return dispatcher.steward_reason(question, context)
        except ImportError:
            return {"error": "inference_modes.py not found"}

    def gate_think(self, question: str, context: Dict = None) -> Dict:
        """
        Force Gate-style reasoning (Tensegrity architecture).
        Uses induction, analogical, indexical, or contrastive modes.
        """
        try:
            from inference_modes import TwoBrainModeDispatcher
            dispatcher = TwoBrainModeDispatcher()
            return dispatcher.gate_reason(question, context)
        except ImportError:
            return {"error": "inference_modes.py not found"}

    def show_inference_modes(self):
        """Display all inference modes and their brain mappings"""
        try:
            from inference_modes import TwoBrainModeDispatcher
            dispatcher = TwoBrainModeDispatcher()
            dispatcher.print_mode_summary()
        except ImportError:
            print("inference_modes.py not found")


# ==============================================================================
# MAIN / CLI
# ==============================================================================

def main():
    """Example usage of the Two-Brain System"""

    print("\n" + "="*70)
    print("   TWO-BRAIN TRADING SYSTEM")
    print("   Scout (Hunter) | Gate (Policy) | Steward (Farmer)")
    print("="*70)

    # Initialize system
    system = TwoBrainSystem()

    # Example: Set core tickers
    system.configure_core_tickers(['AAPL', 'MSFT', 'NVDA', 'GOOGL', 'AMZN'])

    # Example: Morning Steward check
    print("\n\n>>> STEP 1: Morning Steward Check <<<")
    actions = system.morning_steward_check(verbose=True)

    # Example: Scout session (later in day)
    print("\n\n>>> STEP 2: Scout Session <<<")
    test_universe = ['PLTR', 'DKNG', 'UBER', 'OKTA', 'SNOW']
    cards = system.scout_session(test_universe, verbose=True)

    # Example: Review pending cards
    print("\n\n>>> STEP 3: Weekly Capital Meeting <<<")
    pending = system.weekly_capital_meeting(verbose=True)

    # Example: Get portfolio status
    print("\n\n>>> STEP 4: Portfolio Status <<<")
    status = system.get_portfolio_status(verbose=True)

    # Example: Scoreboard
    print("\n\n>>> STEP 5: Scoreboard <<<")
    scoreboard = system.get_scoreboard(verbose=True)

    # Example: Show inference modes
    print("\n\n>>> STEP 6: Inference Modes <<<")
    system.show_inference_modes()

    # Example: Reasoning dispatch
    print("\n\n>>> STEP 7: Reasoning Demo <<<")
    demo_questions = [
        "What would explain PLTR's unusual volume spike?",  # Scout/abduction
        "Given the stop loss rule, what must I do?",        # Steward/deduction
        "Why approve this card but reject that one?",       # Gate/contrastive
    ]

    for q in demo_questions:
        system.reason(q, verbose=True)

    print("\n\n" + "="*70)
    print("   Two-Brain System initialized successfully!")
    print("   ")
    print("   DAILY WORKFLOW:")
    print("     1. morning_steward_check() - Steward reviews positions")
    print("     2. scout_session(tickers)  - Scout finds opportunities")
    print("   ")
    print("   WEEKLY WORKFLOW:")
    print("     3. weekly_capital_meeting() - Review & approve Gate Cards")
    print("   ")
    print("   REASONING:")
    print("     - reason(question)      - Auto-dispatch to right brain")
    print("     - scout_think(q)        - Force Strange Attractor mode")
    print("     - steward_think(q)      - Force Code Duality mode")
    print("     - gate_think(q)         - Force Tensegrity mode")
    print("="*70)


if __name__ == "__main__":
    main()
