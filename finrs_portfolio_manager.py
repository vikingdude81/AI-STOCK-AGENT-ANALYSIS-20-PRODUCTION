import yfinance as yf
import pandas as pd
import numpy as np
import json
import shutil
from datetime import datetime, timedelta
import os
from pathlib import Path
import networkx as nx
import logging

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ==============================================================================
# FinRS Portfolio Manager v2.0 - Advanced Production-Ready
# 
# Key Upgrades from v1.0:
# 1. Batch Data Engine (100x speedup, prevents API rate limits)
# 2. Vectorized Correlation Matrix (instant correlation calculations)
# 3. Market Regime Detection (SPY 200 SMA bull/bear filter)
# 4. Atomic State Persistence (crash-safe file writes)
# 5. True Sharpe Ratio (equity curve volatility tracking)
# ==============================================================================

class FinRSPortfolioManager:
    """
    Advanced portfolio management system implementing FinRS methodology.
    Optimized for production use with batch data processing and regime awareness.
    """

    def __init__(self, initial_cash=1000, portfolio_file='finrs_portfolio.json',
                 trade_history_file='finrs_trade_history.json',
                 performance_file='finrs_performance.json',
                 cash_per_stock=500):
        """
        Initialize advanced portfolio manager.

        Args:
            initial_cash: Starting capital (minimum baseline)
            portfolio_file: Path to save portfolio state
            trade_history_file: Path to save trade history
            performance_file: Path to save performance metrics
            cash_per_stock: Target allocation per stock signal
        """
        self.initial_cash = initial_cash
        self.cash_per_stock = cash_per_stock
        self.portfolio_file = portfolio_file
        self.trade_history_file = trade_history_file
        self.performance_file = performance_file

        # Advanced Data Cache (The "Market Brain")
        self.market_data = pd.DataFrame()
        self.close_prices_cache = pd.DataFrame()
        self.correlation_matrix = pd.DataFrame()
        self.market_regime = "NEUTRAL"  # BULL, BEAR, or NEUTRAL
        self.cooperation_data = {}  # Store cooperation/defection analysis

        # Load or initialize state
        self.portfolio = self._load_json(self.portfolio_file, default={
            'cash': self.initial_cash,
            'positions': {},
            'total_value': self.initial_cash,
            'last_updated': datetime.now().isoformat(),
        })
        self.trade_history = self._load_json(self.trade_history_file, default=[])
        self.performance = self._load_json(self.performance_file, default={
            'equity_curve': [],
            'daily_returns': [],
            'sharpe_ratio': 0,
            'max_drawdown': 0,
            'win_rate': 0,
            'total_trades': 0,
        })

        # Advanced Risk Management Configuration
        self.config = {
            'max_position_pct': 0.30,        # Max 30% per position
            'max_total_exposure': 0.95,      # Keep 5% cash buffer
            'volatility_target': 0.70,       # 70% annualized vol target
            'max_correlation': 0.65,         # Stricter correlation limit
            'trailing_stop_atr': 2.0,        # 2x ATR trailing stop
            'profit_target_pct': 0.20,       # 20% profit target
            'max_holding_days': 90,          # Max 90-day holding period
            'max_drawdown_position': 0.15,   # Exit if position down 15%
            'bear_market_penalty': 0.50,     # Cut sizes by 50% in bear market
            'graph_correlation_threshold': 0.60,  # Edge threshold for clustering
            'use_graph_clustering': False,   # Enable/disable graph-based filtering
        }

    # ==========================================================================
    # ATOMIC I/O (Crash-Safe State Persistence)
    # ==========================================================================

    def _load_json(self, filepath, default):
        """Load JSON file with corruption handling"""
        if os.path.exists(filepath):
            try:
                with open(filepath, 'r') as f:
                    return json.load(f)
            except json.JSONDecodeError:
                logger.warning(f"Corrupted file {filepath}, using default.")
                return default
        return default

    def _save_state(self):
        """Atomic save: Write to temp file, then rename (prevents corruption)"""
        for filename, data in [
            (self.portfolio_file, self.portfolio),
            (self.trade_history_file, self.trade_history),
            (self.performance_file, self.performance)
        ]:
            temp_file = filename + '.tmp'
            try:
                with open(temp_file, 'w') as f:
                    json.dump(data, f, indent=2)
                shutil.move(temp_file, filename)  # Atomic operation
            except Exception as e:
                logger.error(f"Failed to save state to {filename}: {e}")
                if os.path.exists(temp_file):
                    os.remove(temp_file) # Clean up temp file on error


    # ==========================================================================
    # BATCH DATA ENGINE (The Performance Breakthrough)
    # ==========================================================================

    def prefetch_market_data(self, new_candidates=[]):
        """
        Download ALL required data (Portfolio + Candidates + SPY) in ONE batch request.
        Constructs correlation matrix and detects market regime.

        This is the key optimization that prevents API rate limits.
        """
        current_holdings = list(self.portfolio['positions'].keys())
        all_tickers = list(set(current_holdings + new_candidates + ['SPY']))

        if not all_tickers:
            return

        logger.info(f"🌍 MARKET CONTEXT ENGINE: Fetching data for {len(all_tickers)} assets...")

        try:
            # Batch download (200 days for 200 SMA + correlations + ATR)
            data = yf.download(
                all_tickers,
                period='200d',
                group_by='ticker',
                progress=False,
                threads=True
            )

            # Extract close prices for correlation matrix
            close_prices = pd.DataFrame()
            for ticker in all_tickers:
                try:
                    if len(all_tickers) == 1:
                        # Handle single ticker case
                        if isinstance(data.columns, pd.MultiIndex):
                            close_prices[ticker] = data.loc[:, (ticker, 'Close')]
                        else:
                            close_prices[ticker] = data['Close']
                    else:
                        if isinstance(data.columns, pd.MultiIndex):
                            close_prices[ticker] = data.loc[:, (ticker, 'Close')]
                        else:
                            # Fallback for unexpected structure
                             close_prices[ticker] = data[ticker]['Close']
                except (KeyError, TypeError, IndexError):
                    logger.warning(f"Could not retrieve close prices for {ticker}")
                    pass  # Ticker might be delisted or have bad data



    def _analyze_market_cooperation(self, returns: pd.DataFrame):
        """
        Analyze stock cooperation vs defection patterns.
        Identifies market leaders and followers based on return correlations.
        """
        try:
            from predictive_market_model import MarketCooperationDetector
            
            # Get latest daily returns
            latest_returns = returns.iloc[-1].to_dict()
            
            # Initialize detector with current tickers
            detector = MarketCooperationDetector(list(returns.columns))
            
            # Analyze cooperation
            coop_analysis = detector.analyze_cooperation(latest_returns)
            
            logger.info(f"🤝 MARKET COOPERATION ANALYSIS:")
            logger.info(f"   Cooperation Score: {coop_analysis['cooperation_score']:.1%}")
            logger.info(f"   Regime: {coop_analysis['regime']}")
            logger.info(f"   Stability: {coop_analysis['stability']:.1%}")
            
            if coop_analysis['defectors']:
                logger.info(f"   ⚠️  Defectors (diverging): {', '.join(coop_analysis['defectors'][:5])}")
            
            # Store for later use in position sizing
            self.cooperation_data = coop_analysis
            
        except ImportError:
            logger.debug("Predictive market model not available for cooperation detection")
        except Exception as e:
            logger.warning(f"Error in cooperation analysis: {e}")

            self.market_data = data
            self.close_prices_cache = close_prices

            # 1. Market Regime Detection (SPY 200 SMA)
            if 'SPY' in close_prices.columns:
                spy_history = close_prices['SPY'].dropna()
                if len(spy_history) >= 200:
                    sma_200 = spy_history.rolling(window=200).mean().iloc[-1]
                    current_spy = spy_history.iloc[-1]

                    if current_spy > sma_200:
                        self.market_regime = "BULL"
                        logger.info(f"🐂 MARKET REGIME: BULLISH (SPY ${current_spy:.2f} > 200 SMA ${sma_200:.2f})")
                    else:
                        self.market_regime = "BEAR"
                        logger.info(f"🐻 MARKET REGIME: BEARISH (SPY ${current_spy:.2f} < 200 SMA ${sma_200:.2f}) -> Defensive Mode")
                else:
                    self.market_regime = "NEUTRAL"
                    logger.warning(f"⚠️  MARKET REGIME: INSUFFICIENT DATA (< 200 days)")

            # 2. Build Vectorized Correlation Matrix
            if len(close_prices.columns) > 1:
                returns = close_prices.pct_change().dropna()
                if not returns.empty:
                    self.correlation_matrix = returns.corr()
                    logger.info(f"🔢 Correlation Matrix Built ({len(self.correlation_matrix)}x{len(self.correlation_matrix)})")
                    
                    # 3. Analyze Market Cooperation (Leader/Follower Dynamics)
                    self._analyze_market_cooperation(returns)
                else:
                    logger.warning("No returns data to compute correlation matrix.")
                    self.correlation_matrix = pd.DataFrame()
            else:
                logger.warning("Not enough tickers to compute correlation matrix.")
                self.correlation_matrix = pd.DataFrame()

            logger.info(f"✅ Market context loaded successfully")

        except Exception as e:
            logger.error(f"Critical Data Error during prefetch: {e}", exc_info=True)
            self.market_regime = "NEUTRAL" # Reset regime on critical error

    def get_price_safe(self, ticker):
        """Retrieve latest price from cache (no API call)"""
        try:
            if ticker in self.close_prices_cache.columns:
                price = self.close_prices_cache[ticker].dropna().iloc[-1]
                return float(price)
            return None
        except Exception as e:
            logger.error(f"Error getting price for {ticker}: {e}")
            return None

    def get_volatility_safe(self, ticker, days=30):
        """Calculate volatility from cached data (no API call)"""
        try:
            if ticker in self.close_prices_cache.columns:
                hist = self.close_prices_cache[ticker].dropna()
                if len(hist) >= days:
                    hist = hist.tail(days)
                    returns = hist.pct_change().dropna()
                    if not returns.empty:
                        return returns.std() * np.sqrt(252)  # Annualized
        except Exception as e:
            logger.error(f"Error calculating volatility for {ticker}: {e}")
        return 0.50  # Conservative fallback

    # ==========================================================================
    # CONSCIOUSNESS ENGINE (Market Collective Behavior)
    # ==========================================================================

    def _compute_market_consciousness(self, signal_data: dict) -> float:
        """
        Computes a 'Phi' metric representing market integration from historical returns.
        This is a simplified proxy for integrated information.
        """
        # Use the correlation matrix computed during prefetch_market_data
        if self.correlation_matrix.empty or len(self.correlation_matrix) < 2:
            logger.warning("Correlation matrix is empty or too small for consciousness computation.")
            return 0.0

        # Simplified Phi: Average absolute correlation of all pairs
        # A more sophisticated approach would involve network analysis or specific integration measures.
        try:
            # Exclude self-correlations (diagonal)
            off_diagonal_correlations = self.correlation_matrix.abs().values[np.triu_indices_from(self.correlation_matrix.values, k=1)]
            if len(off_diagonal_correlations) == 0:
                return 0.0
            
            # Simple average of absolute correlations as a proxy for Phi
            market_phi = np.mean(off_diagonal_correlations)
            
            # Clip to [0, 1] range
            return np.clip(market_phi, 0.0, 1.0)

        except Exception as e:
            logger.error(f"Error computing market consciousness (Phi): {e}")
            return 0.0

    def _assess_market_coherence(self, phi: float) -> str:
        """
        Classify market coherence level based on Phi metric.
        
        Returns:
            "CHAOTIC": Phi < 0.2 (very low integration, dangerous)
            "LOW": 0.2 <= Phi < 0.4 (low integration, cautious)
            "MODERATE": 0.4 <= Phi < 0.7 (normal market)
            "HIGH": Phi >= 0.7 (high integration, coordinated)
        """
        if phi < 0.2:
            return "CHAOTIC"
        elif phi < 0.4:
            return "LOW"
        elif phi < 0.7:
            return "MODERATE"
        else:
            return "HIGH"

    # ==========================================================================
    # MARKET GRAPH CLUSTERING (From arXiv:2511.21305)
    # ==========================================================================

    def cluster_candidates_by_correlation(self, candidates, signals_dict):
        """
        Build correlation graph and select representative assets from each cluster.

        Args:
            candidates: List of ticker symbols
            signals_dict: Dictionary mapping tickers to their signal data

        Returns:
            List of selected tickers (one per cluster)
        """
        if len(candidates) <= 1:
            return candidates

        logger.info("GRAPH-BASED DIVERSIFICATION FILTER")
        logger.info(f"Analyzing {len(candidates)} candidates for correlation clusters...")

        # Build correlation graph
        G = nx.Graph()
        G.add_nodes_from(candidates)

        # Add edges for high correlations
        edge_count = 0
        for i, ticker1 in enumerate(candidates):
            if ticker1 not in self.correlation_matrix.columns:
                continue

            for ticker2 in candidates[i+1:]:
                if ticker2 not in self.correlation_matrix.columns:
                    continue

                try:
                    corr = self.correlation_matrix.loc[ticker1, ticker2]
                    if corr >= self.config['graph_correlation_threshold']:
                        G.add_edge(ticker1, ticker2, weight=corr)
                        edge_count += 1
                        logger.debug(f"   🔗 Edge: {ticker1} ↔ {ticker2} (ρ={corr:.2f})")
                except Exception as e:
                    logger.warning(f"Could not get correlation between {ticker1} and {ticker2}: {e}")
                    continue

        # Find connected components (clusters)
        clusters = list(nx.connected_components(G))

        logger.info(f"Identified {len(clusters)} cluster(s) from {edge_count} correlation edge(s)")

        # Select best representative from each cluster
        selected = []

        for cluster_idx, cluster in enumerate(clusters, 1):
            cluster_list = list(cluster)

            logger.info(f"🎯 Cluster {cluster_idx}: {cluster_list}")

            if len(cluster_list) == 1:
                selected.append(cluster_list[0])
                logger.info(f"   ✅ Selected: {cluster_list[0]} (standalone)")
                continue

            # Rank by: 1) Technical Score, 2) ML Confidence, 3) Signal Strength
            scores = {}

            for ticker in cluster_list:
                signal = signals_dict.get(ticker, {})
                tech_score = signal.get('technical_score', 0)
                # Assuming 'agents' and 'dynamic_ml' structure exists, otherwise handle gracefully
                ml_conf = signal.get('agents', {}).get('dynamic_ml', {}).get('confidence', 0)

                # Combined score (prioritize technical agreement)
                composite_score = (tech_score * 100) + ml_conf
                scores[ticker] = composite_score

                logger.debug(f"   📊 {ticker}: Tech={tech_score}/3, ML={ml_conf:.1%} → Score={composite_score:.1f}")

            # Select best
            best_ticker = max(scores, key=scores.get)
            selected.append(best_ticker)

            rejected = [t for t in cluster_list if t != best_ticker]
            logger.info(f"   ✅ Selected: {best_ticker} (score={scores[best_ticker]:.1f})")
            logger.info(f"   ❌ Rejected: {rejected} (redundant exposure)")

        logger.info(f"GRAPH FILTER RESULTS:")
        logger.info(f"   Input: {len(candidates)} candidates")
        logger.info(f"   Output: {len(selected)} diversified picks")
        logger.info(f"   Reduction: {len(candidates) - len(selected)} redundant positions eliminated")

        return selected

    # ==========================================================================
    # ADVANCED POSITION SIZING (Regime + Matrix Aware)
    # ==========================================================================

    def calculate_position_size(self, ticker, signal_strength=1.0):
        """
        Calculate risk-sensitive position size using batch-loaded data.

        Factors:
        - Volatility scaling
        - Correlation penalties (vectorized lookup)
        - Market regime adjustment (traditional and consciousness-based)
        - Signal strength
        """
        current_price = self.get_price_safe(ticker)
        if current_price is None or current_price <= 0:
            logger.warning(f"Invalid price for {ticker}")
            return 0

        logger.info(f"ADVANCED POSITION SIZING: {ticker}")

        # 1. Portfolio State
        total_value = self.portfolio['total_value']
        available_cash = self.portfolio['cash']
        current_exposure = (total_value - available_cash) / total_value if total_value > 0 else 0

        logger.info(f"💰 Portfolio State:")
        logger.info(f"   Total Value: ${total_value:,.2f}")
        logger.info(f"   Available Cash: ${available_cash:,.2f} ({available_cash/total_value:.1%})")
        logger.info(f"   Current Exposure: {current_exposure:.1%}")

        if current_exposure >= self.config['max_total_exposure']:
            logger.warning(f"BLOCKED: Maximum exposure reached ({current_exposure:.1%})")
            return 0

        # 2. Base Size
        base_size_pct = self.config['max_position_pct']
        logger.info(f"📐 Base Position Size: {base_size_pct:.1%} of portfolio")

        # 3. Volatility Adjustment
        volatility = self.get_volatility_safe(ticker)
        vol_adjustment = self.config['volatility_target'] / volatility if volatility > 0 else 1.0
        vol_adjustment = min(vol_adjustment, 2.0)  # Cap at 2x

        logger.info(f"📉 Volatility Analysis:")
        logger.info(f"   30-Day Annualized Vol: {volatility:.1%}")
        logger.info(f"   Target Volatility: {self.config['volatility_target']:.1%}")
        logger.info(f"   Adjustment Factor: {vol_adjustment:.2f}x")

        # 4. Correlation Penalty (Vectorized Matrix Lookup)
        correlation_penalty = 1.0
        logger.info(f"🔗 Correlation Analysis:")

        if ticker in self.correlation_matrix.columns:
            existing_holdings = [t for t in self.portfolio['positions'].keys()
                               if t in self.correlation_matrix.index]

            if existing_holdings:
                correlations = self.correlation_matrix.loc[ticker, existing_holdings]
                high_corrs = correlations[correlations > self.config['max_correlation']]

                if not high_corrs.empty:
                    logger.warning(f"   ⚠️  High Correlation Detected:")
                    for holding, corr in high_corrs.items():
                        logger.warning(f"      {holding}: {corr:.2f}")
                    correlation_penalty = 0.5
                    logger.info(f"   Applying 50% size reduction")
                else:
                    logger.info(f"   ✅ No concerning correlations")
            else:
                logger.info(f"   No existing positions - no correlation check")
        else:
            logger.warning(f"   ⚠️  Ticker not in correlation matrix")

        # 5. Market Regime Adjustment (Traditional + Consciousness)
        regime_adjustment = 1.0
        logger.info(f"🌍 Market Regime Filter:")

        # Traditional Regime
        if self.market_regime == "BEAR":
            regime_adjustment *= self.config['bear_market_penalty']
            logger.info(f"   🐻 BEAR MARKET: Applying {self.config['bear_market_penalty']:.0%} penalty")
        elif self.market_regime == "BULL":
            logger.info(f"   🐂 BULL MARKET: No penalty")
        else:
            logger.info(f"   ⚪ NEUTRAL: No adjustment")

        # Consciousness-based Risk Assessment (Enhanced)
        market_phi = self._compute_market_consciousness(None)
        coherence_level = self._assess_market_coherence(market_phi)
        
        logger.info(f"   🧠 Market Consciousness (Phi): {market_phi:.2f}")
        logger.info(f"   📊 Coherence Level: {coherence_level}")
        
        if coherence_level == "CHAOTIC":
            regime_adjustment *= 0.5
            logger.warning(f"   ⚠️  CHAOTIC market (Phi={market_phi:.2f}) - reducing by 50%")
        elif coherence_level == "LOW":
            regime_adjustment *= 0.7
            logger.warning(f"   ⚠️  LOW coherence (Phi={market_phi:.2f}) - reducing by 30%")
        elif coherence_level == "HIGH":
            # High coherence = coordinated movement, slightly boost confidence
            regime_adjustment *= 1.1
            logger.info(f"   ✅ HIGH coherence (Phi={market_phi:.2f}) - boosting by 10%")

        # 6. Cooperation Analysis (Leader/Follower Detection)
        cooperation_adjustment = 1.0
        if self.cooperation_data:
            regime = self.cooperation_data.get('regime', 'divergent')
            defectors = self.cooperation_data.get('defectors', [])
            
            logger.info(f"🤝 Cooperation Analysis:")
            logger.info(f"   Market Regime: {regime}")
            
            if ticker in defectors:
                cooperation_adjustment = 0.8
                logger.warning(f"   ⚠️  {ticker} is DEFECTING from pack - reducing by 20%")
            elif regime == 'coordinated':
                cooperation_adjustment = 1.05
                logger.info(f"   ✅ Coordinated market - slight boost (+5%)")
            elif regime == 'chaotic':
                cooperation_adjustment = 0.85
                logger.warning(f"   ⚠️  Chaotic regime - reducing by 15%")
        
        # 7. Signal Strength
        signal_adjustment = min(signal_strength, 1.5)
        logger.info(f"🎯 Signal Strength: {signal_strength:.2f} (capped at 1.5x)")

        # 8. Final Calculation
        final_size_pct = base_size_pct * vol_adjustment * correlation_penalty * regime_adjustment * cooperation_adjustment * signal_adjustment
        final_size_pct = min(final_size_pct, self.config['max_position_pct'])

        position_value = total_value * final_size_pct
        shares = position_value / current_price
        shares = round(shares, 4)
        total_cost = shares * current_price

        logger.info(f"💡 FINAL CALCULATION:")
        logger.info(f"   Base:     {base_size_pct:.1%}")
        logger.info(f"   × Vol:    {vol_adjustment:.2f}x")
        logger.info(f"   × Corr:   {correlation_penalty:.2f}x")
        logger.info(f"   × Regime: {regime_adjustment:.2f}x")
        logger.info(f"   × Coop:   {cooperation_adjustment:.2f}x")
        logger.info(f"   × Signal: {signal_adjustment:.2f}x")
        logger.info(f"   ────────────────────")
        logger.info(f"   = Final:  {final_size_pct:.1%}")
        logger.info(f"")
        logger.info(f"   Shares:   {shares}")
        logger.info(f"   Cost:     ${total_cost:,.2f}")

        return shares

    def calculate_atr_stop(self, ticker, entry_price):
        """Calculate ATR-based stop loss from cached OHLC data"""
        logger.info("STOP-LOSS CALCULATION:")

        try:
            # Extract OHLC from cached batch data
            df = pd.DataFrame()
            if isinstance(self.market_data.columns, pd.MultiIndex):
                 if ticker in self.market_data.columns.get_level_values(0):
                     df = self.market_data[ticker].copy()
                 else:
                     logger.warning(f"Ticker {ticker} not found in market_data MultiIndex. Using fallback stop.")
                     fallback = entry_price * 0.90
                     logger.info(f"   Using -10% fallback: ${fallback:.2f}")
                     return fallback
            elif not self.market_data.empty:
                 # Handle case where market_data might not be a MultiIndex (e.g., single ticker download)
                 # This requires a more robust check based on expected columns.
                 # For now, assume if it's not MultiIndex, it might be problematic for ATR.
                 logger.warning(f"Market data for {ticker} has unexpected structure. Using fallback stop.")
                 fallback = entry_price * 0.90
                 logger.info(f"   Using -10% fallback: ${fallback:.2f}")
                 return fallback
            else:
                logger.warning(f"No market data available for ATR calculation for {ticker}. Using fallback stop.")
                fallback = entry_price * 0.90
                logger.info(f"   Using -10% fallback: ${fallback:.2f}")
                return fallback

            df = df.tail(20).dropna(subset=['High', 'Low', 'Close']) # Ensure essential columns exist

            if len(df) < 14:
                logger.warning(f"Insufficient data for ATR calculation ({len(df)} points). Using fallback stop.")
                fallback = entry_price * 0.90
                logger.info(f"   Using -10% fallback: ${fallback:.2f}")
                return fallback

            # Calculate True Range
            df['tr1'] = df['High'] - df['Low']
            df['tr2'] = abs(df['High'] - df['Close'].shift())
            df['tr3'] = abs(df['Low'] - df['Close'].shift())
            df['tr'] = df[['tr1', 'tr2', 'tr3']].max(axis=1)

            atr = df['tr'].rolling(14).mean().iloc[-1]

            logger.info(f"   14-Day ATR: ${atr:.2f}")
            logger.info(f"   Multiplier: {self.config['trailing_stop_atr']}x")

            stop_price = entry_price - (atr * self.config['trailing_stop_atr'])

            # Ensure stop is not more than 15% below entry
            min_stop = entry_price * 0.85
            stop_price = max(stop_price, min_stop)

            logger.info(f"   ✅ Final Stop: ${stop_price:.2f} ({(stop_price/entry_price - 1)*100:.1f}%)")

            return stop_price

        except Exception as e:
            logger.error(f"Error calculating ATR stop for {ticker}: {e}")
            fallback = entry_price * 0.90
            logger.info(f"   Using fallback: ${fallback:.2f}")
            return fallback

    # ==========================================================================
    # TRADE EXECUTION
    # ==========================================================================

    def execute_buy(self, ticker, signal_strength=1.0, reason="Agent Signal"):
        """Execute buy order with advanced risk controls"""
        logger.info(f">>> EXECUTING BUY: {ticker} <<<")

        # Check if already have position
        if ticker in self.portfolio['positions']:
            logger.warning(f"Already have position in {ticker}")
            return False

        # Get price from cache
        current_price = self.get_price_safe(ticker)
        if current_price is None:
            logger.error(f"Could not get price for {ticker}")
            return False

        # Calculate position size
        shares = self.calculate_position_size(ticker, signal_strength)

        if shares < 0.0001:
            logger.warning(f"Position size too small ({shares:.4f}) for {ticker} - skipping")
            return False

        # Calculate costs
        total_cost = shares * current_price

        if total_cost > self.portfolio['cash']:
            logger.error(f"Insufficient cash to buy {ticker}: need ${total_cost:.2f}, have ${self.portfolio['cash']:.2f}")
            return False

        # Calculate risk levels
        stop_loss = self.calculate_atr_stop(ticker, current_price)
        profit_target = current_price * (1 + self.config['profit_target_pct'])

        # Execute trade
        self.portfolio['cash'] -= total_cost
        self.portfolio['positions'][ticker] = {
            'shares': shares,
            'entry_price': current_price,
            'entry_date': datetime.now().isoformat(),
            'stop_loss': stop_loss,
            'profit_target': profit_target,
            'entry_reason': reason,
        }

        # Record trade
        trade = {
            'ticker': ticker,
            'action': 'BUY',
            'shares': shares,
            'price': current_price,
            'total_cost': total_cost,
            'date': datetime.now().isoformat(),
            'reason': reason,
            'stop_loss': stop_loss,
            'profit_target': profit_target,
        }
        self.trade_history.append(trade)

        logger.info(f"  BUY EXECUTED:")
        logger.info(f"     {shares} shares @ ${current_price:.2f} = ${total_cost:.2f}")
        logger.info(f"     Stop: ${stop_loss:.2f} | Target: ${profit_target:.2f}")
        logger.info(f"     Cash Remaining: ${self.portfolio['cash']:.2f}")

        # Save state atomically
        self._save_state()
        return True

    def execute_sell(self, ticker, reason="Manual"):
        """Execute sell order"""
        if ticker not in self.portfolio['positions']:
            logger.warning(f"No position in {ticker} to sell.")
            return False

        position = self.portfolio['positions'][ticker]
        current_price = self.get_price_safe(ticker)

        if current_price is None:
            logger.error(f"Could not get price for {ticker} during sell execution.")
            # Use entry price as fallback if current price is unavailable, but log warning
            current_price = position['entry_price']
            logger.warning(f"Using entry price ${current_price:.2f} for {ticker} due to missing current price.")


        # Calculate P&L
        shares = position['shares']
        entry_price = position['entry_price']
        total_proceeds = shares * current_price
        total_cost = shares * entry_price
        pnl = total_proceeds - total_cost
        pnl_pct = (current_price / entry_price - 1) * 100 if entry_price != 0 else 0

        # Execute trade
        self.portfolio['cash'] += total_proceeds
        del self.portfolio['positions'][ticker]

        # Record trade
        trade = {
            'ticker': ticker,
            'action': 'SELL',
            'shares': shares,
            'price': current_price,
            'total_proceeds': total_proceeds,
            'pnl': pnl,
            'pnl_pct': pnl_pct,
            'date': datetime.now().isoformat(),
            'reason': reason,
            'holding_period': (datetime.now() - datetime.fromisoformat(position['entry_date'])).days,
        }
        self.trade_history.append(trade)

        # Update performance
        self.performance['total_trades'] += 1
        if pnl > 0:
            wins = sum(1 for t in self.trade_history if t.get('pnl', 0) > 0)
            self.performance['win_rate'] = wins / self.performance['total_trades'] if self.performance['total_trades'] > 0 else 0

        logger.info(f"  SELL EXECUTED: {ticker}")
        logger.info(f"     {shares} shares @ ${current_price:.2f}")
        logger.info(f"     Proceeds: ${total_proceeds:.2f}")
        logger.info(f"     P&L: ${pnl:.2f} ({pnl_pct:+.1f}%)")
        logger.info(f"     Reason: {reason}")
        logger.info(f"     Cash Now: ${self.portfolio['cash']:.2f}")

        self._save_state()
        return True

    # ==========================================================================
    # RISK MANAGEMENT
    # ==========================================================================

    def check_exits(self):
        """Check all positions for exit conditions"""
        logger.info("RISK MANAGEMENT: EXIT CONDITION ANALYSIS")

        if not self.portfolio['positions']:
            logger.info("✅ No open positions to monitor")
            return

        exits = []

        for ticker, position in self.portfolio['positions'].items():
            current_price = self.get_price_safe(ticker)
            if current_price is None:
                logger.warning(f"Could not get current price for {ticker}, skipping exit check for this position.")
                continue

            entry_price = position['entry_price']
            stop_loss = position['stop_loss']
            profit_target = position['profit_target']
            entry_date = datetime.fromisoformat(position['entry_date'])
            holding_days = (datetime.now() - entry_date).days

            current_return = (current_price / entry_price - 1) * 100 if entry_price != 0 else 0

            logger.info(f"📊 {ticker}: ${current_price:.2f} ({current_return:+.1f}%)")
            logger.info(f"   Entry: ${entry_price:.2f} | Held: {holding_days}d")

            # Check exit triggers
            exit_reason = None

            if current_price <= stop_loss:
                exit_reason = f"Stop Loss Hit (${current_price:.2f} <= ${stop_loss:.2f})"
                logger.warning(f"   ❌ STOP LOSS HIT")
            elif current_price >= profit_target:
                exit_reason = f"Profit Target Hit (${current_price:.2f} >= ${profit_target:.2f})"
                logger.info(f"   ✅ PROFIT TARGET HIT")
            elif holding_days >= self.config['max_holding_days']:
                exit_reason = f"Max Holding Period ({holding_days} days)"
                logger.info(f"   ⏰ MAX HOLDING PERIOD")
            elif current_return <= -self.config['max_drawdown_position'] * 100:
                exit_reason = f"Max Drawdown ({current_return:.1f}%)"
                logger.warning(f"   ❌ MAX DRAWDOWN TRIGGERED")

            if exit_reason:
                exits.append((ticker, exit_reason))

        # Execute exits
        if exits:
            logger.info(f"⚠️  EXECUTING {len(exits)} EXIT(S)")
            for ticker, reason in exits:
                self.execute_sell(ticker, reason=reason)
        else:
            logger.info("✅ ALL POSITIONS WITHIN RISK PARAMETERS")

    # ==========================================================================
    # SIGNAL PROCESSING
    # ==========================================================================

    def process_buy_signals(self, signals_file='stock_analysis_*.json'):
        """Process buy signals with graph clustering and batch data pre-fetching"""
        from glob import glob

        logger.info("PROCESSING BUY SIGNALS")

        # Update signal tracker first (if available)
        try:
            from signal_tracker import SignalTracker # Assuming signal_tracker.py exists
            tracker = SignalTracker()
            tracker.update_from_latest_scan()

            # Check for degrading positions
            insights = tracker.get_actionable_insights()
            if insights.get('degrading_positions'):
                logger.warning("SIGNAL TRACKER ALERT:")
                for pos in insights['degrading_positions']:
                    logger.warning(f"   {pos['ticker']}: Signal degraded to {pos['current_score']}/3")
                    logger.warning(f"   → Consider reviewing this position")
        except ImportError:
            logger.info("Signal tracker module not found.")
        except Exception as e:
            logger.error(f"Error using signal tracker: {e}")

        # Find latest signals file (check both regular and diversified scans)
        regular_files = sorted(glob('stock_analysis_*.json'), reverse=True)
        diversified_files = sorted(glob('diversified_scan_*.json'), reverse=True)

        # Combine and sort by timestamp (most recent first)
        all_files = regular_files + diversified_files
        all_files.sort(key=os.path.getmtime, reverse=True) # Sort by modification time

        if not all_files:
            logger.error("No signal files found matching 'stock_analysis_*.json' or 'diversified_scan_*.json'")
            return

        latest_file = all_files[0]
        scan_type = "DIVERSIFIED" if "diversified_scan" in latest_file else "REGULAR"
        logger.info(f"Reading signals from: {latest_file} ({scan_type} SCAN)")

        try:
            with open(latest_file, 'r') as f:
                signals = json.load(f)
        except Exception as e:
            logger.error(f"Failed to load signals from {latest_file}: {e}")
            return

        buy_signals = signals.get('buy_signals', [])

        if not buy_signals:
            logger.info("No buy signals in latest analysis file.")
            return

        logger.info(f"Found {len(buy_signals)} buy signal(s)")

        # Extract candidate tickers and PRE-FETCH all data
        candidates = [sig['ticker'] for sig in buy_signals]
        self.prefetch_market_data(candidates) # This also builds correlation matrix

        # Update portfolio value using cached prices
        self.update_portfolio_value()

        # GRAPH CLUSTERING: Optional filter to remove redundant exposure
        signals_dict = {sig['ticker']: sig for sig in buy_signals}

        if self.config.get('use_graph_clustering', False): # Use .get for safety
            logger.info("Graph clustering ENABLED - filtering for diversification")
            filtered_candidates = self.cluster_candidates_by_correlation(candidates, signals_dict)
        else:
            logger.info("Graph clustering DISABLED - processing all signals")
            filtered_candidates = candidates

        # Process the signals (filtered or not)
        for ticker in filtered_candidates:
            if ticker not in signals_dict:
                continue # Should not happen if logic is correct, but safety check

            signal = signals_dict[ticker]
            technical_score = signal.get('technical_score', 1.0) # Default to 1 if missing
            signal_strength = min(technical_score / 3.0, 1.0) # Normalize score to 0-1 range
            reason = f"Agent Score: {technical_score}/3 | Graph-Selected: {self.config.get('use_graph_clustering', False)}"

            self.execute_buy(ticker, signal_strength=signal_strength, reason=reason)

    def update_portfolio_value(self):
        """Update total portfolio value using cached prices"""
        position_value = 0

        for ticker, position in self.portfolio['positions'].items():
            current_price = self.get_price_safe(ticker)
            if current_price:
                position_value += position['shares'] * current_price
            else:
                # Fallback to entry price if current price is unavailable
                logger.warning(f"Could not fetch current price for {ticker}, using entry price ${position['entry_price']:.2f} for value update.")
                position_value += position['shares'] * position['entry_price']

        self.portfolio['total_value'] = self.portfolio['cash'] + position_value
        self.portfolio['last_updated'] = datetime.now().isoformat()

        # Log equity point for Sharpe calculation
        today_str = datetime.now().strftime('%Y-%m-%d')
        equity_curve = self.performance.get('equity_curve', [])

        # Update today's equity or append new
        if equity_curve and equity_curve[-1]['date'] == today_str:
            equity_curve[-1]['equity'] = self.portfolio['total_value']
        else:
            equity_curve.append({
                'date': today_str,
                'equity': self.portfolio['total_value']
            })

        self.performance['equity_curve'] = equity_curve[-365:]  # Keep last year's data

        return self.portfolio['total_value']

    def update_performance_metrics(self):
        """Calculate TRUE Sharpe Ratio and Max Drawdown from equity curve"""
        equity_curve = self.performance.get('equity_curve', [])

        if len(equity_curve) > 1:
            curve_df = pd.DataFrame(equity_curve)
            curve_df['pct_change'] = curve_df['equity'].pct_change()

            daily_returns = curve_df['pct_change'].dropna()

            if not daily_returns.empty:
                avg_return = daily_returns.mean()
                std_return = daily_returns.std()

                if std_return > 0:
                    # True Sharpe: (avg daily return / std) * sqrt(252 trading days)
                    self.performance['sharpe_ratio'] = (avg_return / std_return) * np.sqrt(252)
                else:
                    self.performance['sharpe_ratio'] = 0 # Avoid division by zero

                # Max Drawdown calculation
                equity_values = curve_df['equity'].values
                peak = equity_values[0]
                max_dd = 0

                for value in equity_values:
                    if value > peak:
                        peak = value
                    # Calculate drawdown relative to the peak
                    dd = (value - peak) / peak if peak > 0 else 0
                    if dd < max_dd: # Find the most negative drawdown
                        max_dd = dd

                self.performance['max_drawdown'] = abs(max_dd) if max_dd < 0 else 0
            else:
                 logger.warning("No daily returns to calculate performance metrics.")
        else:
            logger.info("Insufficient equity curve data to calculate performance metrics.")

        self._save_state() # Save updated performance metrics

    def print_portfolio_status(self):
        """Print current portfolio status"""
        self.update_portfolio_value() # Ensure latest value is calculated

        logger.info("FINRS PORTFOLIO STATUS")

        total_pnl = self.portfolio['total_value'] - self.initial_cash
        total_pnl_pct = (total_pnl / self.initial_cash * 100) if self.initial_cash > 0 else 0

        logger.info("💰 ACCOUNT SUMMARY:")
        logger.info(f"   Starting Capital: ${self.initial_cash:,.2f}")
        logger.info(f"   Total Value: ${self.portfolio['total_value']:,.2f}")
        logger.info(f"   Cash: ${self.portfolio['cash']:,.2f} ({self.portfolio['cash']/self.portfolio['total_value']*100:.1f}%)")
        logger.info(f"   Positions Value: ${self.portfolio['total_value'] - self.portfolio['cash']:,.2f} ({(self.portfolio['total_value'] - self.portfolio['cash'])/self.portfolio['total_value']*100:.1f}%)")
        logger.info(f"   Total P&L: ${total_pnl:,.2f} ({total_pnl_pct:+.1f}%)")

        if self.portfolio['positions']:
            logger.info(f"📊 OPEN POSITIONS ({len(self.portfolio['positions'])}):")

            for ticker, pos in self.portfolio['positions'].items():
                current_price = self.get_price_safe(ticker) or pos['entry_price'] # Fallback to entry price
                entry_price = pos['entry_price']
                shares = pos['shares']

                position_value = shares * current_price
                cost_basis = shares * entry_price
                pnl = position_value - cost_basis
                pnl_pct = (current_price / entry_price - 1) * 100 if entry_price != 0 else 0

                holding_days = (datetime.now() - datetime.fromisoformat(pos['entry_date'])).days

                logger.info(f"\n   {ticker}: {shares:.4f} shares @ ${current_price:.2f}")
                logger.info(f"   Entry: ${entry_price:.2f} | Current: ${current_price:.2f}")
                logger.info(f"   Value: ${position_value:,.2f} | P&L: ${pnl:,.2f} ({pnl_pct:+.1f}%)")
                logger.info(f"   Stop: ${pos['stop_loss']:.2f} | Target: ${pos['profit_target']:.2f}")
                logger.info(f"   Held: {holding_days} days")
        else:
            logger.info(f"📊 No open positions")

        if self.trade_history: # Check if there's any trade history to display metrics
            logger.info(f"\n📈 PERFORMANCE METRICS:")
            logger.info(f"   Total Trades: {self.performance['total_trades']}")
            logger.info(f"   Win Rate: {self.performance['win_rate']*100:.1f}%")
            logger.info(f"   Sharpe Ratio: {self.performance['sharpe_ratio']:.2f}")
            logger.info(f"   Max Drawdown: {self.performance['max_drawdown']*100:.1f}%")
        else:
            logger.info("\n📈 No trades yet, performance metrics unavailable.")

    # ==========================================================================
    # MAIN WORKFLOW
    # ==========================================================================

    def run_daily_workflow(self):
        """
        Advanced daily workflow:
        1. Pre-fetch market data (positions + SPY)
        2. Check exits
        3. Process buy signals (will trigger another prefetch if new candidates)
        4. Update metrics
        5. Print visualizations
        """
        logger.info(f"\n{'#'*60}")
        logger.info(f"### FinRS Portfolio Manager v2.0 - ADVANCED ###")
        logger.info(f"### {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ###")
        logger.info('#'*60)

        # Step 1: Pre-fetch data for existing positions + benchmark
        current_holdings = list(self.portfolio['positions'].keys())
        if current_holdings:
            self.prefetch_market_data([]) # Fetch data for current holdings and SPY

        # Step 2: Check exits (uses cached data)
        self.check_exits()

        # Step 3: Process buy signals (will prefetch new candidates if any)
        self.process_buy_signals()

        # Step 4: Update performance metrics based on current state
        self.update_performance_metrics()

        # Step 5: Print current portfolio status
        self.print_portfolio_status()

        # Step 6: Generate visualizations (optional)
        try:
            from finrs_visualizer import FinRSVisualizer # Assuming finrs_visualizer.py exists
            visualizer = FinRSVisualizer(
                portfolio_file=self.portfolio_file,
                output_dir='portfolio_charts' # Directory to save charts
            )
            visualizer.generate_all_charts()
            logger.info("Charts generated successfully.")
        except ImportError:
            logger.warning("Visualizer module not found. Skipping chart generation.")
        except Exception as e:
            logger.error(f"Error during chart generation: {e}")

        logger.info(f"✅ Advanced workflow complete!")
        logger.info(f"📊 Market Regime: {self.market_regime}")


def main():
    """Main entry point for FinRS Portfolio Manager v2.0"""

    # Initialize advanced manager
    manager = FinRSPortfolioManager(
        initial_cash=10000, # Increased initial cash for better testing
        cash_per_stock=1000 # Adjusted cash allocation
    )

    # Run advanced daily workflow
    manager.run_daily_workflow()


if __name__ == "__main__":
    main()