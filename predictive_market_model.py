
"""
Predictive Coding Market Model
Based on consciousness-enhanced prediction from game theory code
"""

import numpy as np
import torch
from collections import deque
from typing import Dict, List, Optional

class PredictiveMarketModel:
    """
    Uses predictive coding to model market expectations.
    
    Key insight: Markets have "memory" encoded in price patterns.
    By tracking prediction errors, we can detect regime changes
    before traditional indicators.
    """
    
    def __init__(self, ticker: str, window_size: int = 64):
        self.ticker = ticker
        self.window_size = window_size
        
        # Prior beliefs about market states (analogous to opponent_model)
        # State = (trend, volatility, volume) → probability distribution
        self.market_state_model = torch.ones(window_size) * 0.5
        
        # Track prediction errors (free energy)
        self.prediction_errors: deque = deque(maxlen=100)
        self.precision: float = 0.5
        
    def predict_next_move(self, 
                         current_state: Dict,
                         use_consciousness: bool = True) -> str:
        """
        Predict market's next move (UP/DOWN/SIDEWAYS).
        
        High precision + low free energy = trust the prediction
        Low precision + high free energy = regime change likely
        """
        # Get current state features
        trend = current_state.get('trend', 0)
        volatility = current_state.get('volatility', 0)
        volume_anomaly = current_state.get('volume_anomaly', 0)
        
        # Base prediction from model
        state_idx = self._encode_state(trend, volatility, volume_anomaly)
        base_prediction_prob = self.market_state_model[state_idx].item()
        
        if not use_consciousness:
            return "UP" if base_prediction_prob > 0.5 else "DOWN"
        
        # Consciousness-enhanced prediction
        # High precision = trust model, low precision = be cautious
        consciousness_adjustment = self.precision * (1.0 - self._compute_free_energy())
        
        adjusted_prob = base_prediction_prob * (1.0 + consciousness_adjustment * 0.3)
        
        # Regime change detection: high free energy = ignore model
        if self._compute_free_energy() > 0.7:
            return "UNCERTAIN"  # Don't trust predictions during regime shifts
        
        return "UP" if adjusted_prob > 0.5 else "DOWN"
    
    def update_model(self, predicted: str, actual: str):
        """Update model based on prediction error (Bayesian update)"""
        error = 0.0 if predicted == actual else 1.0
        self.prediction_errors.append(error)
        
        # Update precision (confidence in predictions)
        recent_errors = np.array(self.prediction_errors)
        accuracy = 1.0 - recent_errors.mean()
        self.precision = 0.3 + 0.6 * accuracy  # Range [0.3, 0.9]
    
    def _compute_free_energy(self) -> float:
        """Low free energy = good model, high = regime change"""
        if len(self.prediction_errors) < 3:
            return 0.5
        
        errors = np.array(self.prediction_errors)
        prediction_error = errors.mean()
        complexity = errors.std()
        
        return 0.7 * prediction_error + 0.3 * complexity
    
    def _encode_state(self, trend: float, vol: float, volume: float) -> int:
        """Convert continuous state to discrete index (0-63)"""
        # Simplified encoding
        trend_bin = int(np.clip((trend + 1) * 16, 0, 31))  # [-1, 1] → [0, 31]
        vol_bin = int(np.clip(vol * 16, 0, 15))  # [0, 1] → [0, 15]
        vol_bin = min(vol_bin, 1)  # Reduce to binary for simplicity
        
        return min(trend_bin * 2 + vol_bin, self.window_size - 1)


class MarketCooperationDetector:
    """
    Detect when stocks 'cooperate' vs 'defect' (analogous to Prisoner's Dilemma)
    
    Cooperation = sector moving together (healthy market)
    Defection = divergence (potential sector rotation or crisis)
    """
    
    def __init__(self, tickers: List[str]):
        self.tickers = tickers
        self.cooperation_history: List[bool] = []
        
    def analyze_cooperation(self, returns: Dict[str, float]) -> Dict:
        """
        Analyze if stocks are 'cooperating' (moving together)
        
        Returns:
            cooperation_score: 0-1 (1 = perfect cooperation)
            defectors: List of tickers breaking from pack
            regime: 'coordinated' | 'divergent' | 'chaotic'
        """
        returns_array = np.array([returns.get(t, 0) for t in self.tickers])
        
        # Check sign agreement
        positive = (returns_array > 0).sum()
        negative = (returns_array < 0).sum()
        cooperation_score = max(positive, negative) / len(returns_array)
        
        # Find defectors (stocks moving opposite to majority)
        majority_sign = 1 if positive > negative else -1
        defectors = [
            self.tickers[i] for i, r in enumerate(returns_array)
            if np.sign(r) != majority_sign and abs(r) > 0.01
        ]
        
        # Determine regime
        if cooperation_score > 0.8:
            regime = 'coordinated'
        elif cooperation_score > 0.5:
            regime = 'divergent'
        else:
            regime = 'chaotic'
        
        self.cooperation_history.append(cooperation_score > 0.7)
        
        return {
            'cooperation_score': cooperation_score,
            'defectors': defectors,
            'regime': regime,
            'stability': np.mean(self.cooperation_history[-20:]) if self.cooperation_history else 0.5
        }
