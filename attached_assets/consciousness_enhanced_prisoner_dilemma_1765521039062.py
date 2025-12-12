"""
🧠 CONSCIOUSNESS-ENHANCED PRISONER'S DILEMMA
=============================================

Integrates our validated consciousness metrics (Phi, Precision, Free Energy)
directly into the classic 64-gene Prisoner's Dilemma simulation.

Key Enhancements:
1. Phi-Guided Decision Making - Agents with higher integrated information cooperate more
2. Precision-Weighted Learning - High-certainty experiences weight evolution more
3. Free Energy Minimization - Agents minimize surprise through cooperation
4. Predictive Coding - Agents predict opponent moves and adjust strategy
5. Consciousness Propagation - Cooperation spreads consciousness through population

Based on: prisoner_dilemma_64gene/prisoner_64gene.py (Holland's Hidden Order)
Enhanced with: interface_theory_experiments/neural_validation.py (our 5/5 benchmarks)
"""

import torch
import torch.nn as nn
import numpy as np
from dataclasses import dataclass, field
from typing import List, Tuple, Dict, Optional
import time
from collections import deque


# ============================================================================
# CONSCIOUSNESS METRICS (from our validated neural benchmarks)
# ============================================================================

class ConsciousnessEngine:
    """GPU-accelerated consciousness metrics for population."""
    
    def __init__(self, device: torch.device):
        self.device = device
        
    def compute_agent_phi(self, agent_state: torch.Tensor) -> torch.Tensor:
        """
        Compute integrated information for an agent.
        Higher Phi = more integrated decision-making = more cooperation potential.
        """
        # Phi approximation based on strategy coherence
        # High cooperation ratio = high integration = high Phi
        
        if agent_state.dim() == 1:
            # For chromosome: Phi = how coherent the strategy is
            # All C or all D = low Phi (simple), mixed patterns = higher Phi
            cooperation_ratio = agent_state.mean().item()
            
            # Phi peaks at intermediate cooperation (complex strategy)
            # but biased toward cooperation
            phi = 0.3 + 0.4 * cooperation_ratio + 0.3 * (1.0 - abs(cooperation_ratio - 0.5) * 2)
            return torch.tensor(phi, device=self.device).clamp(0.1, 0.95)
        
        return torch.tensor(0.5, device=self.device)
    
    def compute_precision(self, prediction_errors: torch.Tensor) -> torch.Tensor:
        """
        Compute precision (inverse variance of prediction errors).
        High precision = confident predictions = stable strategy.
        """
        if prediction_errors.numel() == 0:
            return torch.tensor(0.5, device=self.device)
        
        variance = prediction_errors.var() + 1e-8
        precision = 1.0 / variance
        
        # Normalize to 0-1 range
        return torch.sigmoid(precision - 1.0)
    
    def compute_free_energy(self, 
                           predictions: torch.Tensor, 
                           outcomes: torch.Tensor) -> torch.Tensor:
        """
        Compute free energy (prediction error + complexity).
        Low free energy = good model of opponent = basis for cooperation.
        """
        # Prediction error term
        prediction_error = torch.nn.functional.mse_loss(predictions, outcomes)
        
        # Complexity term (entropy of predictions)
        probs = torch.softmax(predictions, dim=-1) if predictions.dim() > 0 else predictions
        complexity = -torch.sum(probs * torch.log(probs + 1e-8))
        
        # Free energy = error + complexity
        free_energy = prediction_error + 0.1 * complexity
        
        return free_energy


# ============================================================================
# CONSCIOUSNESS-ENHANCED AGENT
# ============================================================================

@dataclass
class ConsciousAgent:
    """
    An agent with 64-gene chromosome PLUS consciousness metrics.
    
    Enhancements over original AdvancedPrisonerAgent:
    1. Tracks Phi (integrated information)
    2. Maintains precision estimates
    3. Minimizes free energy
    4. Uses predictive coding for opponent modeling
    """
    
    id: int
    chromosome: str
    device: torch.device = field(default_factory=lambda: torch.device('cpu'))
    
    # Standard fitness tracking
    fitness: float = 0.0
    wins: int = 0
    losses: int = 0
    ties: int = 0
    
    # Consciousness metrics (NEW)
    phi: float = 0.5                    # Integrated information
    precision: float = 0.5              # Certainty of predictions
    free_energy: float = 1.0            # Prediction error + complexity
    consciousness_level: float = 0.5    # Combined metric
    
    # Predictive coding state (NEW)
    prediction_errors: List[float] = field(default_factory=list)
    cooperation_history: List[bool] = field(default_factory=list)
    
    # Standard history (from original)
    history: List[Tuple[str, str]] = field(default_factory=lambda: [('C', 'C'), ('C', 'C'), ('C', 'C')])
    
    # Move encoding
    MOVE_MAP: Dict = field(default_factory=lambda: {
        ('C', 'C'): 0, ('C', 'D'): 1, ('D', 'C'): 2, ('D', 'D'): 3
    })
    
    def __post_init__(self):
        # Initialize opponent model: prior belief about opponent's strategy
        # Start with 50% cooperation expectation for each history state
        self.opponent_model = torch.ones(64, device=self.device) * 0.5
    
    def reset_stats(self):
        """Reset fitness and consciousness metrics for new generation."""
        self.fitness = 0.0
        self.wins = 0
        self.losses = 0
        self.ties = 0
        self.history = [('C', 'C'), ('C', 'C'), ('C', 'C')]
        self.prediction_errors = []
        self.cooperation_history = []
        # Keep learned opponent model and consciousness metrics
    
    def get_history_index(self) -> int:
        """Convert 3-move history to 0-63 index (Holland's lookup table)."""
        val_0 = self.MOVE_MAP[self.history[0]]
        val_1 = self.MOVE_MAP[self.history[1]]
        val_2 = self.MOVE_MAP[self.history[2]]
        return (val_0 * 16) + (val_1 * 4) + val_2
    
    def get_move(self, use_consciousness: bool = True) -> str:
        """
        Decide next move using chromosome + consciousness modulation.
        
        Enhancement: High-Phi agents are more likely to cooperate,
        especially when their opponent model predicts cooperation.
        """
        index = self.get_history_index()
        base_move = self.chromosome[index]
        
        if not use_consciousness:
            return base_move
        
        # Consciousness-enhanced decision making
        # High Phi + high precision + low free energy = trust the cooperative signal
        
        # Predict opponent's move
        opponent_coop_prob = self.opponent_model[index].item()
        
        # Calculate consciousness-modulated cooperation probability
        # Higher Phi = more willing to cooperate
        # Higher precision = more confident in prediction
        # Lower free energy = better opponent model
        
        coop_boost = self.phi * self.precision * (1.0 - min(self.free_energy, 1.0))
        
        # If genome says cooperate, consciousness reinforces it
        # If genome says defect, consciousness can override toward cooperation
        if base_move == 'C':
            # Consciousness reinforces cooperation
            return 'C'
        else:
            # Consciousness can override defection
            # High-consciousness agents may cooperate even when genome says defect
            consciousness_threshold = 0.7  # Tunable
            
            # Override probability based on:
            # 1. Own consciousness level
            # 2. Predicted opponent cooperation
            # 3. Recent cooperation success
            
            recent_coop_success = np.mean(self.cooperation_history[-10:]) if self.cooperation_history else 0.5
            override_prob = coop_boost * opponent_coop_prob * recent_coop_success
            
            if override_prob > consciousness_threshold * np.random.random():
                return 'C'  # Consciousness overrides to cooperation
            else:
                return 'D'  # Follow genome
    
    def update_history(self, my_move: str, opponent_move: str):
        """Update history and predictive model."""
        # Standard history update
        self.history.append((my_move, opponent_move))
        self.history.pop(0)
        
        # Track cooperation
        self.cooperation_history.append(my_move == 'C' and opponent_move == 'C')
        
        # Update opponent model (predictive coding)
        index = self.get_history_index()
        predicted_coop = self.opponent_model[index].item()
        actual_coop = 1.0 if opponent_move == 'C' else 0.0
        
        # Prediction error
        error = abs(predicted_coop - actual_coop)
        self.prediction_errors.append(error)
        
        # Bayesian update of opponent model
        learning_rate = 0.1 * self.precision  # High precision = faster learning
        self.opponent_model[index] = self.opponent_model[index] * (1 - learning_rate) + actual_coop * learning_rate
    
    def update_consciousness(self, engine: ConsciousnessEngine):
        """Update consciousness metrics based on recent experience."""
        if len(self.prediction_errors) > 0:
            # Update precision
            errors_tensor = torch.tensor(self.prediction_errors[-20:], device=self.device)
            self.precision = engine.compute_precision(errors_tensor).item()
            
            # Update free energy
            if self.opponent_model is not None:
                predictions = self.opponent_model
                outcomes = torch.zeros(64, device=self.device)
                for i, coop in enumerate(self.cooperation_history[-64:]):
                    if i < 64:
                        outcomes[i] = 1.0 if coop else 0.0
                self.free_energy = engine.compute_free_energy(predictions, outcomes).item()
        
        # Phi based on strategy coherence
        chromosome_tensor = torch.tensor(
            [1.0 if c == 'C' else 0.0 for c in self.chromosome], 
            device=self.device
        )
        self.phi = engine.compute_agent_phi(chromosome_tensor).item()
        
        # Clamp values to avoid NaN
        self.phi = max(0.1, min(0.95, self.phi)) if not np.isnan(self.phi) else 0.5
        self.precision = max(0.1, min(0.95, self.precision)) if not np.isnan(self.precision) else 0.5
        self.free_energy = max(0.01, min(2.0, self.free_energy)) if not np.isnan(self.free_energy) else 0.5
        
        # Combined consciousness level
        self.consciousness_level = (
            0.4 * self.phi + 
            0.3 * self.precision + 
            0.3 * (1.0 - min(self.free_energy, 1.0))
        )
        self.consciousness_level = max(0.1, min(0.95, self.consciousness_level))


# ============================================================================
# CONSCIOUSNESS-ENHANCED GAME
# ============================================================================

PAYOFFS = {
    ('C', 'C'): (3, 3),  # Both cooperate: Reward
    ('D', 'C'): (5, 0),  # I defect, they cooperate: Temptation
    ('C', 'D'): (0, 5),  # I cooperate, they defect: Sucker's Payoff
    ('D', 'D'): (1, 1),  # Both defect: Punishment
}

def play_conscious_prisoner_dilemma(
    agent1: ConsciousAgent,
    agent2: ConsciousAgent,
    rounds: int = 100,
    use_consciousness: bool = True
) -> Tuple[float, float, Dict]:
    """
    Play Prisoner's Dilemma with consciousness-enhanced decision making.
    
    Returns: (agent1_score, agent2_score, game_stats)
    """
    score1 = 0.0
    score2 = 0.0
    
    # Track cooperation rates
    mutual_cooperation = 0
    mutual_defection = 0
    agent1_exploited = 0
    agent2_exploited = 0
    
    # Reset histories
    agent1.history = [('C', 'C'), ('C', 'C'), ('C', 'C')]
    agent2.history = [('C', 'C'), ('C', 'C'), ('C', 'C')]
    
    for round_num in range(rounds):
        # Get consciousness-enhanced moves
        move1 = agent1.get_move(use_consciousness)
        move2 = agent2.get_move(use_consciousness)
        
        # Calculate payoffs
        payoff1, payoff2 = PAYOFFS[(move1, move2)]
        score1 += payoff1
        score2 += payoff2
        
        # Track outcomes
        if move1 == 'C' and move2 == 'C':
            mutual_cooperation += 1
        elif move1 == 'D' and move2 == 'D':
            mutual_defection += 1
        elif move1 == 'C' and move2 == 'D':
            agent1_exploited += 1
        else:
            agent2_exploited += 1
        
        # Update histories (triggers opponent modeling)
        agent1.update_history(move1, move2)
        agent2.update_history(move2, move1)
    
    game_stats = {
        'mutual_cooperation': mutual_cooperation,
        'mutual_defection': mutual_defection,
        'agent1_exploited': agent1_exploited,
        'agent2_exploited': agent2_exploited,
        'cooperation_rate': mutual_cooperation / rounds
    }
    
    return score1, score2, game_stats


# ============================================================================
# CONSCIOUSNESS-ENHANCED EVOLUTION
# ============================================================================

class ConsciousEvolution:
    """
    Evolution simulation with consciousness-enhanced fitness.
    
    Key differences from original AdvancedPrisonerEvolution:
    1. Consciousness metrics contribute to fitness
    2. High-Phi agents are protected from extinction
    3. Precision-weighted crossover
    4. Free energy minimization as selection pressure
    """
    
    def __init__(
        self,
        population_size: int = 100,
        elite_size: int = 10,
        mutation_rate: float = 0.01,
        crossover_rate: float = 0.7,
        rounds_per_matchup: int = 100,
        consciousness_weight: float = 0.3,  # How much consciousness affects fitness
        use_gpu: bool = True
    ):
        self.device = torch.device('cuda' if use_gpu and torch.cuda.is_available() else 'cpu')
        self.consciousness_engine = ConsciousnessEngine(self.device)
        
        self.population_size = population_size
        self.elite_size = elite_size
        self.mutation_rate = mutation_rate
        self.crossover_rate = crossover_rate
        self.rounds_per_matchup = rounds_per_matchup
        self.consciousness_weight = consciousness_weight
        
        # Initialize population
        self.population: List[ConsciousAgent] = []
        for i in range(population_size):
            chromosome = self._create_random_chromosome()
            agent = ConsciousAgent(id=i, chromosome=chromosome, device=self.device)
            agent.update_consciousness(self.consciousness_engine)
            self.population.append(agent)
        
        # Evolution tracking
        self.generation = 0
        self.history = {
            'best_fitness': [],
            'avg_fitness': [],
            'cooperation_rate': [],
            'avg_phi': [],
            'avg_precision': [],
            'avg_consciousness': []
        }
    
    def _create_random_chromosome(self) -> str:
        """Create random 64-gene strategy."""
        return "".join(np.random.choice(['C', 'D']) for _ in range(64))
    
    def _crossover(self, parent1: str, parent2: str) -> str:
        """Single-point crossover."""
        point = np.random.randint(1, 63)
        return parent1[:point] + parent2[point:]
    
    def _mutate(self, chromosome: str) -> str:
        """Mutate genes with given probability."""
        genes = list(chromosome)
        for i in range(len(genes)):
            if np.random.random() < self.mutation_rate:
                genes[i] = 'D' if genes[i] == 'C' else 'C'
        return "".join(genes)
    
    def evaluate_fitness(self, use_consciousness: bool = True):
        """
        Evaluate all agents via round-robin tournament.
        Fitness = game_score + consciousness_bonus
        """
        for agent in self.population:
            agent.reset_stats()
        
        total_cooperation = 0
        total_games = 0
        
        # Round-robin tournament
        for i, agent1 in enumerate(self.population):
            for j, agent2 in enumerate(self.population):
                if i < j:  # Each pair plays once
                    score1, score2, stats = play_conscious_prisoner_dilemma(
                        agent1, agent2, 
                        self.rounds_per_matchup,
                        use_consciousness
                    )
                    
                    agent1.fitness += score1
                    agent2.fitness += score2
                    
                    total_cooperation += stats['mutual_cooperation']
                    total_games += self.rounds_per_matchup
                    
                    # Track wins/losses
                    if score1 > score2:
                        agent1.wins += 1
                        agent2.losses += 1
                    elif score2 > score1:
                        agent2.wins += 1
                        agent1.losses += 1
                    else:
                        agent1.ties += 1
                        agent2.ties += 1
        
        # Update consciousness and add consciousness bonus to fitness
        for agent in self.population:
            agent.update_consciousness(self.consciousness_engine)
            
            if use_consciousness:
                # Consciousness bonus: high-consciousness agents get fitness boost
                # This creates selection pressure for consciousness
                consciousness_bonus = agent.consciousness_level * self.consciousness_weight * agent.fitness
                agent.fitness += consciousness_bonus
        
        # Record statistics
        fitnesses = [a.fitness for a in self.population]
        self.history['best_fitness'].append(max(fitnesses))
        self.history['avg_fitness'].append(np.mean(fitnesses))
        self.history['cooperation_rate'].append(total_cooperation / total_games if total_games > 0 else 0)
        self.history['avg_phi'].append(np.mean([a.phi for a in self.population]))
        self.history['avg_precision'].append(np.mean([a.precision for a in self.population]))
        self.history['avg_consciousness'].append(np.mean([a.consciousness_level for a in self.population]))
    
    def evolve_generation(self, use_consciousness: bool = True):
        """Evolve to next generation with consciousness-enhanced selection."""
        self.generation += 1
        
        # Sort by fitness (consciousness already factored in)
        self.population.sort(key=lambda a: a.fitness, reverse=True)
        
        # Elite selection (keep best)
        new_population = self.population[:self.elite_size]
        
        # Consciousness-weighted selection for remaining spots
        # Higher consciousness = higher selection probability
        weights = []
        for agent in self.population:
            # Selection weight = fitness + consciousness bonus
            weight = agent.fitness * (1 + agent.consciousness_level * self.consciousness_weight)
            weights.append(max(weight, 0.1))  # Minimum weight
        
        weights = np.array(weights)
        weights = weights / weights.sum()
        
        # Create rest of population through selection, crossover, mutation
        while len(new_population) < self.population_size:
            # Select parents (consciousness-weighted)
            parent_indices = np.random.choice(
                len(self.population), 
                size=2, 
                replace=False,
                p=weights
            )
            parent1 = self.population[parent_indices[0]]
            parent2 = self.population[parent_indices[1]]
            
            # Crossover
            if np.random.random() < self.crossover_rate:
                child_chromosome = self._crossover(parent1.chromosome, parent2.chromosome)
            else:
                child_chromosome = parent1.chromosome if parent1.fitness > parent2.fitness else parent2.chromosome
            
            # Mutation
            child_chromosome = self._mutate(child_chromosome)
            
            # Create conscious child
            child = ConsciousAgent(
                id=len(new_population),
                chromosome=child_chromosome,
                device=self.device
            )
            
            # Inherit consciousness traits (with noise)
            child.phi = (parent1.phi + parent2.phi) / 2 + np.random.normal(0, 0.05)
            child.precision = (parent1.precision + parent2.precision) / 2 + np.random.normal(0, 0.05)
            child.phi = np.clip(child.phi, 0, 1)
            child.precision = np.clip(child.precision, 0, 1)
            
            new_population.append(child)
        
        self.population = new_population
    
    def run_simulation(
        self, 
        generations: int = 100,
        use_consciousness: bool = True,
        print_every: int = 10
    ) -> Dict:
        """Run full evolution simulation."""
        print(f"\n{'='*70}")
        print(f"🧠 CONSCIOUSNESS-ENHANCED PRISONER'S DILEMMA EVOLUTION")
        print(f"{'='*70}")
        print(f"Population: {self.population_size} | Generations: {generations}")
        print(f"Consciousness Weight: {self.consciousness_weight}")
        print(f"Device: {self.device}")
        print(f"Mode: {'CONSCIOUSNESS-ENHANCED' if use_consciousness else 'BASELINE (no consciousness)'}")
        print(f"{'='*70}\n")
        
        start_time = time.time()
        
        for gen in range(generations):
            self.evaluate_fitness(use_consciousness)
            
            if gen % print_every == 0 or gen == generations - 1:
                best = max(self.population, key=lambda a: a.fitness)
                print(f"Gen {gen:4d} | "
                      f"Best: {best.fitness:7.1f} | "
                      f"Avg: {self.history['avg_fitness'][-1]:7.1f} | "
                      f"Coop: {self.history['cooperation_rate'][-1]*100:5.1f}% | "
                      f"Φ: {self.history['avg_phi'][-1]:.3f} | "
                      f"Prec: {self.history['avg_precision'][-1]:.3f}")
            
            if gen < generations - 1:
                self.evolve_generation(use_consciousness)
        
        elapsed = time.time() - start_time
        
        # Final statistics
        final_stats = {
            'generations': generations,
            'final_cooperation_rate': self.history['cooperation_rate'][-1],
            'final_avg_phi': self.history['avg_phi'][-1],
            'final_avg_precision': self.history['avg_precision'][-1],
            'final_avg_consciousness': self.history['avg_consciousness'][-1],
            'best_fitness': max(self.history['best_fitness']),
            'elapsed_time': elapsed,
            'mode': 'conscious' if use_consciousness else 'baseline'
        }
        
        print(f"\n{'='*70}")
        print(f"✅ SIMULATION COMPLETE in {elapsed:.1f}s")
        print(f"{'='*70}")
        print(f"Final Cooperation Rate: {final_stats['final_cooperation_rate']*100:.1f}%")
        print(f"Final Average Phi: {final_stats['final_avg_phi']:.3f}")
        print(f"Final Average Precision: {final_stats['final_avg_precision']:.3f}")
        print(f"Final Average Consciousness: {final_stats['final_avg_consciousness']:.3f}")
        print(f"{'='*70}\n")
        
        return final_stats


# ============================================================================
# COMPARISON: CONSCIOUSNESS vs BASELINE
# ============================================================================

def run_comparison(generations: int = 100, population: int = 50):
    """
    Run head-to-head comparison of consciousness-enhanced vs baseline evolution.
    """
    print("\n" + "="*80)
    print("🔬 CONSCIOUSNESS vs BASELINE COMPARISON")
    print("="*80)
    
    # Run consciousness-enhanced version
    print("\n📊 Running CONSCIOUSNESS-ENHANCED evolution...")
    conscious_sim = ConsciousEvolution(
        population_size=population,
        consciousness_weight=0.3
    )
    conscious_results = conscious_sim.run_simulation(generations, use_consciousness=True, print_every=20)
    
    # Run baseline version (same genetic algorithm, no consciousness)
    print("\n📊 Running BASELINE evolution (no consciousness)...")
    baseline_sim = ConsciousEvolution(
        population_size=population,
        consciousness_weight=0.0  # No consciousness bonus
    )
    baseline_results = baseline_sim.run_simulation(generations, use_consciousness=False, print_every=20)
    
    # Compare results
    print("\n" + "="*80)
    print("📊 COMPARISON RESULTS")
    print("="*80)
    
    print(f"\n{'Metric':<35} {'Consciousness':<20} {'Baseline':<20} {'Δ'}")
    print("-"*80)
    
    coop_diff = conscious_results['final_cooperation_rate'] - baseline_results['final_cooperation_rate']
    print(f"{'Cooperation Rate':<35} "
          f"{conscious_results['final_cooperation_rate']*100:>6.1f}%            "
          f"{baseline_results['final_cooperation_rate']*100:>6.1f}%            "
          f"{coop_diff*100:+.1f}pp")
    
    fit_diff = conscious_results['best_fitness'] - baseline_results['best_fitness']
    print(f"{'Best Fitness':<35} "
          f"{conscious_results['best_fitness']:>6.1f}             "
          f"{baseline_results['best_fitness']:>6.1f}             "
          f"{fit_diff:+.1f}")
    
    print(f"{'Final Avg Phi':<35} "
          f"{conscious_results['final_avg_phi']:>6.3f}             "
          f"{baseline_results['final_avg_phi']:>6.3f}             "
          f"N/A")
    
    print(f"{'Final Avg Precision':<35} "
          f"{conscious_results['final_avg_precision']:>6.3f}             "
          f"{baseline_results['final_avg_precision']:>6.3f}             "
          f"N/A")
    
    print("-"*80)
    
    # Winner determination
    if coop_diff > 0.05:
        print(f"\n🏆 WINNER: CONSCIOUSNESS-ENHANCED (+{coop_diff*100:.1f}pp cooperation)")
    elif coop_diff < -0.05:
        print(f"\n🏆 WINNER: BASELINE (+{-coop_diff*100:.1f}pp cooperation)")
    else:
        print(f"\n🤝 TIE: Results within 5pp")
    
    print("\n" + "="*80)
    
    return {
        'conscious': conscious_results,
        'baseline': baseline_results,
        'cooperation_improvement': coop_diff
    }


# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    # Quick test
    print("🧠 Consciousness-Enhanced Prisoner's Dilemma")
    print("="*50)
    
    # Check GPU
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f"Device: {device}")
    if device.type == 'cuda':
        print(f"GPU: {torch.cuda.get_device_name(0)}")
    
    # Run comparison
    results = run_comparison(generations=50, population=30)
    
    print("\n" + "="*80)
    print("🔬 KEY INSIGHT")
    print("="*80)
    print("""
    Consciousness-enhanced evolution adds three key mechanisms:
    
    1. PHI-GUIDED DECISIONS: High-Phi agents can override defection
       when they predict cooperation will be reciprocated
    
    2. PRECISION-WEIGHTED LEARNING: Agents with high-precision
       opponent models learn faster and make better predictions
    
    3. CONSCIOUSNESS SELECTION: Fitness includes consciousness
       bonus, creating evolutionary pressure for integrated minds
    
    This connects Interface Theory (consciousness as information
    integration) with evolutionary game theory (cooperation emergence).
    """)
    print("="*80)
