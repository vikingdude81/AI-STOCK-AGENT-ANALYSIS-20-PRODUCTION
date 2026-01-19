"""
Guilford Lattice Framework for Autonomous Agent Management

A cognitive architecture based on J.P. Guilford's Structure of Intellect (SOI) model,
designed to coordinate autonomous agents for stock research and analysis.
"""

__version__ = "0.1.0"

from .core.lattice import GuilfordLattice
from .core.cell import Cell, CellCoordinates
from .core.routing import LatticeRouter
from .coordinator.coordinator import LatticeCoordinator
from .memory.memory_system import LatticeMemory
from .agents.divergent import DivergentModule
from .agents.evaluator import EvaluationModule

__all__ = [
    "GuilfordLattice",
    "Cell",
    "CellCoordinates", 
    "LatticeRouter",
    "LatticeCoordinator",
    "LatticeMemory",
    "DivergentModule",
    "EvaluationModule",
]
