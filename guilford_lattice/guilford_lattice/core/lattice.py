"""
The Guilford Lattice - A 120-cell cognitive architecture.

This implements J.P. Guilford's Structure of Intellect model as a computational
framework for coordinating autonomous agents.
"""

from typing import Dict, List, Optional, Set, Tuple, Any
from itertools import product as cartesian_product
from dataclasses import dataclass, field

from .cell import (
    Cell, CellCoordinates, Operation, Content, Product,
    create_cell, STOCK_CELL_DESCRIPTIONS
)


@dataclass
class AgentMapping:
    """Maps an existing agent to lattice cells"""
    agent_name: str
    primary_cell: CellCoordinates
    secondary_cells: List[CellCoordinates] = field(default_factory=list)
    description: str = ""


# Your 8 existing agents mapped to the lattice
EXISTING_AGENT_MAPPINGS = {
    "alchemy_screener": AgentMapping(
        agent_name="alchemy_screener",
        primary_cell=CellCoordinates.from_strings("cognition", "symbolic", "classes"),
        description="Filters by market cap, FCF yield, revenue growth"
    ),
    "tepper_valuation": AgentMapping(
        agent_name="tepper_valuation", 
        primary_cell=CellCoordinates.from_strings("evaluation", "symbolic", "implications"),
        secondary_cells=[
            CellCoordinates.from_strings("cognition", "symbolic", "systems"),
        ],
        description="Reverse DCF to find implied growth rate"
    ),
    "coarse_grain": AgentMapping(
        agent_name="coarse_grain",
        primary_cell=CellCoordinates.from_strings("cognition", "semantic", "classes"),
        description="Sector classification for correlation grouping"
    ),
    "ricci_flow": AgentMapping(
        agent_name="ricci_flow",
        primary_cell=CellCoordinates.from_strings("cognition", "figural", "relations"),
        secondary_cells=[
            CellCoordinates.from_strings("cognition", "symbolic", "relations"),
        ],
        description="Geometric curvature to find peer clusters"
    ),
    "magnet": AgentMapping(
        agent_name="magnet",
        primary_cell=CellCoordinates.from_strings("cognition", "behavioral", "systems"),
        description="Network momentum - checks if peer cluster has positive returns"
    ),
    "deltalag": AgentMapping(
        agent_name="deltalag",
        primary_cell=CellCoordinates.from_strings("cognition", "behavioral", "relations"),
        description="Lead-lag detection - is this stock a leader or lagger"
    ),
    "ms_hgfn": AgentMapping(
        agent_name="ms_hgfn",
        primary_cell=CellCoordinates.from_strings("convergent", "figural", "systems"),
        description="Multi-scale trend alignment (5d/20d/60d)"
    ),
    "dynamic_ml": AgentMapping(
        agent_name="dynamic_ml",
        primary_cell=CellCoordinates.from_strings("evaluation", "symbolic", "implications"),
        description="Walk-forward validated ML model predicting next-day returns"
    ),
}


class GuilfordLattice:
    """
    The complete 120-cell Guilford Structure of Intellect lattice.
    
    Dimensions:
    - 5 Operations: cognition, memory, divergent, convergent, evaluation
    - 4 Contents: figural, symbolic, semantic, behavioral
    - 6 Products: units, classes, relations, systems, transformations, implications
    
    Total: 5 × 4 × 6 = 120 cells
    """
    
    def __init__(self, reduced_mode: bool = False):
        """
        Initialize the lattice.
        
        Args:
            reduced_mode: If True, use 24-cell reduced lattice instead of full 120
        """
        self.reduced_mode = reduced_mode
        self.cells: Dict[str, Cell] = {}
        self.agent_mappings: Dict[str, AgentMapping] = EXISTING_AGENT_MAPPINGS.copy()
        
        self._build_lattice()
        self._apply_agent_mappings()
    
    def _build_lattice(self):
        """Construct all cells in the lattice"""
        operations = list(Operation)
        contents = list(Content)
        products = list(Product)
        
        if self.reduced_mode:
            # Reduced 24-cell lattice:
            # - 3 Operations: cognition (perceive), divergent (generate), evaluation (judge)
            # - 4 Contents: all
            # - 2 Products: relations, implications
            operations = [Operation.COGNITION, Operation.DIVERGENT, Operation.EVALUATION]
            products = [Product.RELATIONS, Product.IMPLICATIONS]
        
        for op, cont, prod in cartesian_product(operations, contents, products):
            cell = create_cell(op.value, cont.value, prod.value)
            self.cells[cell.cell_id] = cell
    
    def _apply_agent_mappings(self):
        """Link existing agents to their cells"""
        for agent_name, mapping in self.agent_mappings.items():
            # Add to primary cell
            primary_id = self._coords_to_id(mapping.primary_cell)
            if primary_id in self.cells:
                self.cells[primary_id].handlers.append(agent_name)
            
            # Add to secondary cells
            for secondary in mapping.secondary_cells:
                secondary_id = self._coords_to_id(secondary)
                if secondary_id in self.cells:
                    self.cells[secondary_id].handlers.append(agent_name)
    
    def _coords_to_id(self, coords: CellCoordinates) -> str:
        """Convert coordinates to cell ID string"""
        return f"{coords.operation.value}_{coords.content.value}_{coords.product.value}"
    
    def get_cell(self, operation: str, content: str, product: str) -> Optional[Cell]:
        """Get a specific cell by its dimensions"""
        cell_id = f"{operation}_{content}_{product}"
        return self.cells.get(cell_id)
    
    def get_cell_by_coords(self, coords: CellCoordinates) -> Optional[Cell]:
        """Get a cell by its coordinates object"""
        return self.cells.get(self._coords_to_id(coords))
    
    def get_cells_by_operation(self, operation: str) -> List[Cell]:
        """Get all cells for a given operation"""
        return [c for c in self.cells.values() 
                if c.coordinates.operation.value == operation]
    
    def get_cells_by_content(self, content: str) -> List[Cell]:
        """Get all cells for a given content type"""
        return [c for c in self.cells.values()
                if c.coordinates.content.value == content]
    
    def get_cells_by_product(self, product: str) -> List[Cell]:
        """Get all cells for a given product level"""
        return [c for c in self.cells.values()
                if c.coordinates.product.value == product]
    
    def get_cells_with_handlers(self) -> List[Cell]:
        """Get all cells that have at least one handler assigned"""
        return [c for c in self.cells.values() if c.handlers]
    
    def get_empty_cells(self) -> List[Cell]:
        """Get all cells without handlers (opportunities for new agents)"""
        return [c for c in self.cells.values() if not c.handlers]
    
    def get_agent_cells(self, agent_name: str) -> List[Cell]:
        """Get all cells an agent is mapped to"""
        return [c for c in self.cells.values() if agent_name in c.handlers]
    
    def add_agent_mapping(self, agent_name: str, primary_cell: Tuple[str, str, str],
                         secondary_cells: List[Tuple[str, str, str]] = None,
                         description: str = ""):
        """Add a new agent mapping to the lattice"""
        mapping = AgentMapping(
            agent_name=agent_name,
            primary_cell=CellCoordinates.from_tuple(primary_cell),
            secondary_cells=[CellCoordinates.from_tuple(c) for c in (secondary_cells or [])],
            description=description
        )
        self.agent_mappings[agent_name] = mapping
        
        # Apply to cells
        primary_id = self._coords_to_id(mapping.primary_cell)
        if primary_id in self.cells:
            self.cells[primary_id].handlers.append(agent_name)
        
        for secondary in mapping.secondary_cells:
            secondary_id = self._coords_to_id(secondary)
            if secondary_id in self.cells:
                self.cells[secondary_id].handlers.append(agent_name)
    
    def get_operation_sequence(self) -> List[Operation]:
        """
        Get the natural sequence of operations for processing.
        This represents the flow: perceive → remember → generate → select → judge
        """
        return [
            Operation.COGNITION,    # First: perceive and understand
            Operation.MEMORY,       # Second: retrieve relevant history
            Operation.DIVERGENT,    # Third: generate possibilities
            Operation.CONVERGENT,   # Fourth: select best option
            Operation.EVALUATION,   # Fifth: judge and validate
        ]
    
    def get_product_hierarchy(self) -> List[Product]:
        """
        Get the hierarchy of products from atomic to complex.
        """
        return [
            Product.UNITS,          # Single facts
            Product.CLASSES,        # Categories
            Product.RELATIONS,      # Connections
            Product.SYSTEMS,        # Models
            Product.TRANSFORMATIONS,# Changes
            Product.IMPLICATIONS,   # Predictions
        ]
    
    def get_lattice_statistics(self) -> Dict[str, Any]:
        """Get statistics about the lattice"""
        cells_with_handlers = self.get_cells_with_handlers()
        
        return {
            "total_cells": len(self.cells),
            "cells_with_handlers": len(cells_with_handlers),
            "empty_cells": len(self.get_empty_cells()),
            "coverage_percent": len(cells_with_handlers) / len(self.cells) * 100,
            "total_agents": len(self.agent_mappings),
            "operations": [op.value for op in Operation],
            "contents": [c.value for c in Content],
            "products": [p.value for p in Product],
        }
    
    def visualize_slice(self, operation: str) -> str:
        """
        Create ASCII visualization of a single operation slice.
        Shows a 4x6 grid (contents × products) with handler counts.
        """
        contents = [c.value for c in Content]
        products = [p.value for p in Product]
        
        # Header
        lines = [f"\n=== {operation.upper()} ===\n"]
        
        # Column headers (products)
        header = "          " + "".join(f"{p[:6]:^8}" for p in products)
        lines.append(header)
        lines.append("-" * len(header))
        
        # Rows (contents)
        for cont in contents:
            row = f"{cont:10}"
            for prod in products:
                cell = self.get_cell(operation, cont, prod)
                if cell:
                    count = len(cell.handlers)
                    marker = f"[{count}]" if count > 0 else " · "
                else:
                    marker = " - "
                row += f"{marker:^8}"
            lines.append(row)
        
        return "\n".join(lines)
    
    def visualize_full(self) -> str:
        """Create ASCII visualization of the entire lattice"""
        lines = ["=" * 60, "GUILFORD LATTICE VISUALIZATION", "=" * 60]
        
        for op in Operation:
            lines.append(self.visualize_slice(op.value))
        
        # Statistics
        stats = self.get_lattice_statistics()
        lines.extend([
            "\n" + "=" * 60,
            "STATISTICS",
            f"Total cells: {stats['total_cells']}",
            f"Cells with handlers: {stats['cells_with_handlers']}",
            f"Coverage: {stats['coverage_percent']:.1f}%",
            "=" * 60,
        ])
        
        return "\n".join(lines)


class ReducedLattice(GuilfordLattice):
    """
    A reduced 24-cell lattice for simpler deployments.
    
    Collapses to:
    - 3 Operations: perceive (cognition), generate (divergent), judge (evaluation)
    - 4 Contents: all
    - 2 Products: relations, implications
    
    Total: 3 × 4 × 2 = 24 cells
    """
    
    def __init__(self):
        super().__init__(reduced_mode=True)
    
    def get_operation_sequence(self) -> List[Operation]:
        """Reduced operation sequence"""
        return [
            Operation.COGNITION,    # Perceive
            Operation.DIVERGENT,    # Generate
            Operation.EVALUATION,   # Judge
        ]
