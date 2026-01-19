"""
Cell definition for the Guilford Lattice.

Each cell represents a unique combination of:
- Operation (what cognitive process)
- Content (what type of information)
- Product (what level of output)
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, List, Dict, Any


class Operation(Enum):
    """The 5 cognitive operations from Guilford's SOI model"""
    COGNITION = "cognition"
    MEMORY = "memory"
    DIVERGENT = "divergent"
    CONVERGENT = "convergent"
    EVALUATION = "evaluation"


class Content(Enum):
    """The 4 content types from Guilford's SOI model"""
    FIGURAL = "figural"
    SYMBOLIC = "symbolic"
    SEMANTIC = "semantic"
    BEHAVIORAL = "behavioral"


class Product(Enum):
    """The 6 product levels from Guilford's SOI model"""
    UNITS = "units"
    CLASSES = "classes"
    RELATIONS = "relations"
    SYSTEMS = "systems"
    TRANSFORMATIONS = "transformations"
    IMPLICATIONS = "implications"


@dataclass(frozen=True)
class CellCoordinates:
    """Immutable coordinates identifying a cell in the lattice"""
    operation: Operation
    content: Content
    product: Product
    
    def __str__(self) -> str:
        return f"[{self.operation.value}/{self.content.value}/{self.product.value}]"
    
    def to_tuple(self) -> tuple:
        return (self.operation.value, self.content.value, self.product.value)
    
    @classmethod
    def from_strings(cls, operation: str, content: str, product: str) -> "CellCoordinates":
        return cls(
            operation=Operation(operation.lower()),
            content=Content(content.lower()),
            product=Product(product.lower())
        )
    
    @classmethod
    def from_tuple(cls, coords: tuple) -> "CellCoordinates":
        return cls.from_strings(coords[0], coords[1], coords[2])


@dataclass
class Cell:
    """A single cell in the Guilford Lattice."""
    coordinates: CellCoordinates
    description: str = ""
    stock_application: str = ""
    handlers: List[str] = field(default_factory=list)
    prompt_template: Optional[str] = None
    reliability: float = 0.5
    activation_count: int = 0
    success_rate: Optional[float] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def cell_id(self) -> str:
        return f"{self.coordinates.operation.value}_{self.coordinates.content.value}_{self.coordinates.product.value}"
    
    def activate(self, input_data: Any, context: Dict[str, Any] = None) -> Dict[str, Any]:
        self.activation_count += 1
        return {
            "cell_id": self.cell_id,
            "coordinates": str(self.coordinates),
            "handlers": self.handlers,
            "reliability": self.reliability,
            "input": input_data,
            "context": context or {},
        }
    
    def update_reliability(self, outcome: bool):
        alpha = 0.1
        self.reliability = (1 - alpha) * self.reliability + alpha * (1.0 if outcome else 0.0)


# Pre-defined stock research cell descriptions
STOCK_CELL_DESCRIPTIONS = {
    ("cognition", "figural", "units"): {
        "description": "Perceive individual visual elements",
        "stock_application": "Identify single candlestick patterns, price points on chart"
    },
    ("cognition", "figural", "classes"): {
        "description": "Categorize visual patterns",
        "stock_application": "Classify chart patterns (head & shoulders, flags, etc.)"
    },
    ("cognition", "figural", "relations"): {
        "description": "Understand spatial relationships",
        "stock_application": "Identify support/resistance, trend lines, geometric relationships"
    },
    ("cognition", "figural", "systems"): {
        "description": "Perceive complete visual systems",
        "stock_application": "Full technical analysis view, multi-indicator dashboard"
    },
    ("cognition", "figural", "transformations"): {
        "description": "Detect visual changes",
        "stock_application": "Pattern breakouts, trend reversals on chart"
    },
    ("cognition", "figural", "implications"): {
        "description": "Predict from visual patterns",
        "stock_application": "Price targets from chart patterns"
    },
    ("cognition", "symbolic", "units"): {
        "description": "Process individual numbers/symbols",
        "stock_application": "Individual price, volume, ratio values"
    },
    ("cognition", "symbolic", "classes"): {
        "description": "Categorize by quantitative criteria",
        "stock_application": "Market cap tiers, P/E ranges, volatility buckets (Alchemy Screener)"
    },
    ("cognition", "symbolic", "relations"): {
        "description": "Understand numeric relationships",
        "stock_application": "Correlations, ratios between metrics, peer comparisons"
    },
    ("cognition", "symbolic", "systems"): {
        "description": "Comprehend numeric models",
        "stock_application": "Full DCF model, multi-factor quantitative model"
    },
    ("cognition", "symbolic", "transformations"): {
        "description": "Detect numeric changes",
        "stock_application": "Growth rates, momentum calculations, delta analysis"
    },
    ("cognition", "symbolic", "implications"): {
        "description": "Predict from numbers",
        "stock_application": "Implied growth from reverse DCF (Tepper Valuation)"
    },
    ("cognition", "semantic", "units"): {
        "description": "Understand individual concepts",
        "stock_application": "Single news headline, key term extraction"
    },
    ("cognition", "semantic", "classes"): {
        "description": "Categorize by meaning",
        "stock_application": "Sector classification, thematic grouping (Coarse Grain)"
    },
    ("cognition", "semantic", "relations"): {
        "description": "Understand conceptual connections",
        "stock_application": "Causal narratives, company relationships"
    },
    ("cognition", "semantic", "systems"): {
        "description": "Comprehend complex narratives",
        "stock_application": "Full investment thesis, market narrative"
    },
    ("cognition", "semantic", "transformations"): {
        "description": "Detect meaning shifts",
        "stock_application": "Sentiment changes, narrative pivots"
    },
    ("cognition", "semantic", "implications"): {
        "description": "Predict from meanings",
        "stock_application": "Forward guidance interpretation"
    },
    ("cognition", "behavioral", "units"): {
        "description": "Perceive individual actions",
        "stock_application": "Single trade, insider transaction"
    },
    ("cognition", "behavioral", "classes"): {
        "description": "Categorize by behavior type",
        "stock_application": "Buyer/seller classification, institutional vs retail"
    },
    ("cognition", "behavioral", "relations"): {
        "description": "Understand action relationships",
        "stock_application": "Lead-lag between actors (DeltaLag)"
    },
    ("cognition", "behavioral", "systems"): {
        "description": "Comprehend behavioral networks",
        "stock_application": "Network momentum, flow analysis (MaGNet)"
    },
    ("cognition", "behavioral", "transformations"): {
        "description": "Detect behavior changes",
        "stock_application": "Regime shifts in trading patterns"
    },
    ("cognition", "behavioral", "implications"): {
        "description": "Predict from behaviors",
        "stock_application": "Flow-based price predictions"
    },
    ("memory", "figural", "relations"): {
        "description": "Recall visual pattern relationships",
        "stock_application": "Historical chart pattern outcomes"
    },
    ("memory", "symbolic", "systems"): {
        "description": "Recall quantitative models",
        "stock_application": "Past valuation model results"
    },
    ("memory", "semantic", "implications"): {
        "description": "Recall narrative outcomes",
        "stock_application": "How similar narratives played out"
    },
    ("memory", "behavioral", "systems"): {
        "description": "Recall behavioral patterns",
        "stock_application": "Historical flow regime outcomes"
    },
    ("divergent", "semantic", "implications"): {
        "description": "Generate multiple scenarios",
        "stock_application": "Bull/bear/base case scenarios"
    },
    ("divergent", "symbolic", "transformations"): {
        "description": "Generate numeric scenarios",
        "stock_application": "Sensitivity analysis, what-if calculations"
    },
    ("convergent", "figural", "systems"): {
        "description": "Synthesize visual information",
        "stock_application": "Multi-timeframe trend alignment (MS-HGFN)"
    },
    ("convergent", "symbolic", "implications"): {
        "description": "Synthesize to best numeric prediction",
        "stock_application": "Combined model output, final price target"
    },
    ("convergent", "semantic", "systems"): {
        "description": "Synthesize to coherent narrative",
        "stock_application": "Unified investment thesis"
    },
    ("evaluation", "symbolic", "implications"): {
        "description": "Judge numeric predictions",
        "stock_application": "ML model validation, confidence scoring (Dynamic ML)"
    },
    ("evaluation", "semantic", "relations"): {
        "description": "Judge logical consistency",
        "stock_application": "Thesis contradiction detection"
    },
    ("evaluation", "behavioral", "systems"): {
        "description": "Judge behavioral predictions",
        "stock_application": "Flow signal validation"
    },
}


def create_cell(operation: str, content: str, product: str) -> Cell:
    """Factory function to create a cell with stock research descriptions"""
    coords = CellCoordinates.from_strings(operation, content, product)
    key = (operation.lower(), content.lower(), product.lower())
    desc = STOCK_CELL_DESCRIPTIONS.get(key, {})
    
    return Cell(
        coordinates=coords,
        description=desc.get("description", f"{operation} {content} {product}"),
        stock_application=desc.get("stock_application", ""),
    )
