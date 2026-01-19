"""
Lattice Router - Routes incoming tasks to appropriate cells.

The router classifies tasks along three dimensions and creates
execution plans that traverse the lattice.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
from enum import Enum

from .cell import Cell, CellCoordinates, Operation, Content, Product
from .lattice import GuilfordLattice


class TaskType(Enum):
    """High-level task categories"""
    ANALYZE_STOCK = "analyze_stock"
    RUN_SCAN = "run_scan"
    EXPLAIN_SIGNAL = "explain_signal"
    BACKTEST = "backtest"
    COMPARE = "compare"
    RESEARCH = "research"
    CUSTOM = "custom"


@dataclass
class RoutingPlan:
    """
    An execution plan that specifies which cells to activate and in what order.
    """
    task_id: str
    task_type: TaskType
    original_query: str
    
    # Classified dimensions
    primary_contents: List[Content]
    primary_operations: List[Operation]  
    target_products: List[Product]
    
    # Cells to activate
    primary_cells: List[CellCoordinates] = field(default_factory=list)
    
    # Memory query to run
    memory_query: Optional[str] = None
    
    # Divergent prompts to generate alternatives
    divergent_prompts: List[str] = field(default_factory=list)
    
    # Agents to invoke
    agents_to_invoke: List[str] = field(default_factory=list)
    
    # Execution hints
    parallel_execution: bool = False
    require_memory: bool = True
    require_divergent: bool = True
    require_evaluation: bool = True
    
    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def get_cell_sequence(self) -> List[CellCoordinates]:
        """Get ordered sequence of cells to traverse"""
        return self.primary_cells
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "task_type": self.task_type.value,
            "original_query": self.original_query,
            "primary_contents": [c.value for c in self.primary_contents],
            "primary_operations": [o.value for o in self.primary_operations],
            "target_products": [p.value for p in self.target_products],
            "primary_cells": [str(c) for c in self.primary_cells],
            "agents_to_invoke": self.agents_to_invoke,
            "memory_query": self.memory_query,
            "divergent_prompts": self.divergent_prompts,
        }


@dataclass
class ClassificationResult:
    """Result of classifying a task along lattice dimensions"""
    contents: List[Tuple[Content, float]]  # (content_type, confidence)
    operations: List[Tuple[Operation, float]]
    products: List[Tuple[Product, float]]
    task_type: TaskType
    confidence: float


class LatticeRouter:
    """
    Routes tasks to appropriate lattice cells.
    
    Uses either rule-based classification or LLM-based classification
    to determine which cells should handle a given task.
    """
    
    def __init__(self, lattice: GuilfordLattice, llm_client=None):
        """
        Initialize the router.
        
        Args:
            lattice: The GuilfordLattice to route to
            llm_client: Optional Ollama client for LLM-based classification
        """
        self.lattice = lattice
        self.llm_client = llm_client
        
        # Keyword patterns for rule-based classification
        self._init_patterns()
    
    def _init_patterns(self):
        """Initialize keyword patterns for classification"""
        
        # Content type indicators
        self.content_patterns = {
            Content.FIGURAL: [
                "chart", "pattern", "candlestick", "technical", "visual",
                "trend", "support", "resistance", "breakout", "formation",
                "head and shoulders", "flag", "wedge", "triangle"
            ],
            Content.SYMBOLIC: [
                "price", "volume", "ratio", "metric", "valuation", "dcf",
                "pe", "eps", "revenue", "growth", "margin", "fcf",
                "market cap", "quantitative", "number", "calculate"
            ],
            Content.SEMANTIC: [
                "news", "sentiment", "earnings", "call", "report", "analyst",
                "narrative", "thesis", "story", "sector", "industry",
                "management", "guidance", "outlook"
            ],
            Content.BEHAVIORAL: [
                "flow", "momentum", "institutional", "insider", "volume",
                "accumulation", "distribution", "smart money", "retail",
                "positioning", "action", "trade", "movement"
            ],
        }
        
        # Operation indicators
        self.operation_patterns = {
            Operation.COGNITION: [
                "what is", "identify", "find", "detect", "recognize",
                "understand", "parse", "analyze", "look at"
            ],
            Operation.MEMORY: [
                "history", "past", "previous", "similar", "before",
                "last time", "remember", "recall", "historically"
            ],
            Operation.DIVERGENT: [
                "alternatives", "scenarios", "what if", "possibilities",
                "brainstorm", "generate", "creative", "options", "ideas"
            ],
            Operation.CONVERGENT: [
                "synthesize", "combine", "best", "select", "choose",
                "conclude", "summary", "overall", "final"
            ],
            Operation.EVALUATION: [
                "evaluate", "judge", "validate", "verify", "confidence",
                "risk", "reliable", "accurate", "assess", "quality"
            ],
        }
        
        # Product level indicators
        self.product_patterns = {
            Product.UNITS: [
                "single", "individual", "specific", "one", "particular",
                "current price", "latest"
            ],
            Product.CLASSES: [
                "category", "type", "group", "tier", "bucket", "sector",
                "classify", "which kind"
            ],
            Product.RELATIONS: [
                "correlation", "relationship", "compared to", "versus",
                "lead", "lag", "connection", "between"
            ],
            Product.SYSTEMS: [
                "model", "system", "framework", "complete", "full",
                "comprehensive", "holistic", "overall"
            ],
            Product.TRANSFORMATIONS: [
                "change", "momentum", "trend", "shift", "delta",
                "growth", "acceleration", "turning"
            ],
            Product.IMPLICATIONS: [
                "predict", "forecast", "implication", "consequence",
                "future", "target", "expect", "outcome", "signal"
            ],
        }
        
        # Task type patterns
        self.task_patterns = {
            TaskType.ANALYZE_STOCK: [
                "analyze", "analysis", "look at", "evaluate", "assess"
            ],
            TaskType.RUN_SCAN: [
                "scan", "screen", "filter", "find stocks", "search"
            ],
            TaskType.EXPLAIN_SIGNAL: [
                "why", "explain", "reason", "cause", "understand signal"
            ],
            TaskType.BACKTEST: [
                "backtest", "historical", "performance", "would have"
            ],
            TaskType.COMPARE: [
                "compare", "versus", "vs", "better", "difference"
            ],
            TaskType.RESEARCH: [
                "research", "deep dive", "investigate", "study"
            ],
        }
    
    def classify_task(self, query: str, context: Dict[str, Any] = None) -> ClassificationResult:
        """
        Classify a task along lattice dimensions using rule-based matching.
        
        For more sophisticated classification, use classify_task_llm().
        """
        query_lower = query.lower()
        context = context or {}
        
        # Score each content type
        content_scores = []
        for content, patterns in self.content_patterns.items():
            score = sum(1 for p in patterns if p in query_lower)
            if score > 0:
                content_scores.append((content, min(score / 3, 1.0)))
        
        # Default to symbolic if no match
        if not content_scores:
            content_scores = [(Content.SYMBOLIC, 0.5)]
        
        # Score each operation
        operation_scores = []
        for operation, patterns in self.operation_patterns.items():
            score = sum(1 for p in patterns if p in query_lower)
            if score > 0:
                operation_scores.append((operation, min(score / 2, 1.0)))
        
        # Default operation sequence based on task
        if not operation_scores:
            operation_scores = [(Operation.COGNITION, 0.7)]
        
        # Score each product level
        product_scores = []
        for product, patterns in self.product_patterns.items():
            score = sum(1 for p in patterns if p in query_lower)
            if score > 0:
                product_scores.append((product, min(score / 2, 1.0)))
        
        # Default to implications (predictions) for stock analysis
        if not product_scores:
            product_scores = [(Product.IMPLICATIONS, 0.6)]
        
        # Determine task type
        task_type = TaskType.CUSTOM
        max_task_score = 0
        for ttype, patterns in self.task_patterns.items():
            score = sum(1 for p in patterns if p in query_lower)
            if score > max_task_score:
                max_task_score = score
                task_type = ttype
        
        # Check for ticker symbol (suggests ANALYZE_STOCK)
        if context.get("ticker"):
            task_type = TaskType.ANALYZE_STOCK
        
        # Calculate overall confidence
        all_scores = [s for _, s in content_scores + operation_scores + product_scores]
        confidence = sum(all_scores) / len(all_scores) if all_scores else 0.5
        
        return ClassificationResult(
            contents=sorted(content_scores, key=lambda x: -x[1]),
            operations=sorted(operation_scores, key=lambda x: -x[1]),
            products=sorted(product_scores, key=lambda x: -x[1]),
            task_type=task_type,
            confidence=confidence
        )
    
    async def classify_task_llm(self, query: str, context: Dict[str, Any] = None) -> ClassificationResult:
        """
        Classify a task using the LLM coordinator.
        
        This provides more nuanced classification than rule-based matching.
        """
        if not self.llm_client:
            return self.classify_task(query, context)
        
        # Use the classifier prompt
        prompt = self._build_classifier_prompt(query, context)
        
        response = await self.llm_client.generate(prompt)
        
        # Parse the response
        return self._parse_classification_response(response, query)
    
    def _build_classifier_prompt(self, query: str, context: Dict[str, Any]) -> str:
        """Build the classification prompt for the LLM"""
        return f"""Classify this stock analysis task along three dimensions.

TASK: {query}

CONTEXT: {context}

DIMENSIONS TO CLASSIFY:

1. CONTENT TYPE (what kind of information):
   - figural: visual/chart patterns
   - symbolic: numbers/quantitative
   - semantic: text/narrative/news
   - behavioral: actions/flows/movements

2. OPERATION (what cognitive process):
   - cognition: perceive/understand
   - memory: recall/retrieve history
   - divergent: generate alternatives
   - convergent: synthesize/select best
   - evaluation: judge/validate

3. PRODUCT (output granularity):
   - units: single facts
   - classes: categories
   - relations: connections
   - systems: complete models
   - transformations: changes/deltas
   - implications: predictions

Respond in JSON format:
{{
    "contents": [["content_type", confidence], ...],
    "operations": [["operation", confidence], ...],
    "products": [["product", confidence], ...],
    "task_type": "analyze_stock|run_scan|explain_signal|backtest|compare|research|custom",
    "reasoning": "brief explanation"
}}
"""
    
    def _parse_classification_response(self, response: str, query: str) -> ClassificationResult:
        """Parse LLM classification response"""
        import json
        
        try:
            # Try to extract JSON from response
            start = response.find('{')
            end = response.rfind('}') + 1
            if start >= 0 and end > start:
                data = json.loads(response[start:end])
                
                contents = [(Content(c), s) for c, s in data.get("contents", [])]
                operations = [(Operation(o), s) for o, s in data.get("operations", [])]
                products = [(Product(p), s) for p, s in data.get("products", [])]
                task_type = TaskType(data.get("task_type", "custom"))
                
                return ClassificationResult(
                    contents=contents or [(Content.SYMBOLIC, 0.5)],
                    operations=operations or [(Operation.COGNITION, 0.5)],
                    products=products or [(Product.IMPLICATIONS, 0.5)],
                    task_type=task_type,
                    confidence=0.8
                )
        except (json.JSONDecodeError, ValueError, KeyError):
            pass
        
        # Fall back to rule-based
        return self.classify_task(query)
    
    def create_routing_plan(self, query: str, context: Dict[str, Any] = None,
                           classification: ClassificationResult = None) -> RoutingPlan:
        """
        Create a complete routing plan for a task.
        
        Args:
            query: The original user query
            context: Additional context (ticker, scan_type, etc.)
            classification: Pre-computed classification (optional)
        
        Returns:
            RoutingPlan specifying which cells to activate and how
        """
        import uuid
        
        context = context or {}
        
        # Classify if not provided
        if classification is None:
            classification = self.classify_task(query, context)
        
        # Extract top classifications
        primary_contents = [c for c, _ in classification.contents[:2]]
        primary_operations = [o for o, _ in classification.operations[:2]]
        target_products = [p for p, _ in classification.products[:2]]
        
        # Build primary cells to activate
        primary_cells = []
        for op in primary_operations:
            for cont in primary_contents:
                for prod in target_products:
                    coords = CellCoordinates(op, cont, prod)
                    primary_cells.append(coords)
        
        # Determine which agents to invoke based on cells
        agents_to_invoke = set()
        for coords in primary_cells:
            cell = self.lattice.get_cell_by_coords(coords)
            if cell and cell.handlers:
                agents_to_invoke.update(cell.handlers)
        
        # For stock analysis, always include the core pipeline agents
        if classification.task_type == TaskType.ANALYZE_STOCK:
            core_agents = [
                "alchemy_screener", "tepper_valuation", "coarse_grain",
                "ricci_flow", "magnet", "deltalag", "ms_hgfn", "dynamic_ml"
            ]
            agents_to_invoke.update(core_agents)
        
        # Build memory query
        ticker = context.get("ticker", "")
        memory_query = self._build_memory_query(query, ticker, classification)
        
        # Build divergent prompts
        divergent_prompts = self._build_divergent_prompts(query, ticker, classification)
        
        return RoutingPlan(
            task_id=str(uuid.uuid4())[:8],
            task_type=classification.task_type,
            original_query=query,
            primary_contents=primary_contents,
            primary_operations=primary_operations,
            target_products=target_products,
            primary_cells=primary_cells,
            agents_to_invoke=list(agents_to_invoke),
            memory_query=memory_query,
            divergent_prompts=divergent_prompts,
            require_memory=True,
            require_divergent=classification.task_type != TaskType.RUN_SCAN,
            require_evaluation=True,
            metadata={
                "ticker": ticker,
                "classification_confidence": classification.confidence,
            }
        )
    
    def _build_memory_query(self, query: str, ticker: str, 
                           classification: ClassificationResult) -> str:
        """Build the query to retrieve relevant memory"""
        parts = []
        
        if ticker:
            parts.append(f"ticker:{ticker}")
        
        # Add content types
        for content, score in classification.contents[:2]:
            if score > 0.3:
                parts.append(f"content:{content.value}")
        
        # Add task context
        parts.append(f"task:{classification.task_type.value}")
        
        return " ".join(parts)
    
    def _build_divergent_prompts(self, query: str, ticker: str,
                                classification: ClassificationResult) -> List[str]:
        """Build prompts for divergent thinking module"""
        prompts = []
        
        if ticker:
            prompts.append(f"What is the strongest bear case for {ticker}?")
            prompts.append(f"What market conditions would cause {ticker} signal to fail?")
            prompts.append(f"What alternative interpretation exists for {ticker} data?")
        else:
            prompts.append("What scenarios would invalidate this analysis?")
            prompts.append("What are we potentially missing in this assessment?")
        
        return prompts
    
    def get_execution_sequence(self, plan: RoutingPlan) -> List[Dict[str, Any]]:
        """
        Convert a routing plan into an ordered execution sequence.
        
        Returns a list of steps, each specifying what to execute.
        """
        sequence = []
        
        # Step 1: Cognition - perceive and understand
        cognition_cells = [c for c in plan.primary_cells 
                         if c.operation == Operation.COGNITION]
        if cognition_cells or plan.agents_to_invoke:
            sequence.append({
                "step": 1,
                "phase": "cognition",
                "description": "Perceive and understand input data",
                "cells": [str(c) for c in cognition_cells],
                "agents": plan.agents_to_invoke,
                "parallel": True,
            })
        
        # Step 2: Memory - retrieve relevant history
        if plan.require_memory:
            sequence.append({
                "step": 2,
                "phase": "memory",
                "description": "Retrieve relevant historical context",
                "query": plan.memory_query,
                "cells": [str(c) for c in plan.primary_cells 
                         if c.operation == Operation.MEMORY],
            })
        
        # Step 3: Divergent - generate alternatives
        if plan.require_divergent:
            sequence.append({
                "step": 3,
                "phase": "divergent",
                "description": "Generate alternative hypotheses and scenarios",
                "prompts": plan.divergent_prompts,
                "cells": [str(c) for c in plan.primary_cells
                         if c.operation == Operation.DIVERGENT],
            })
        
        # Step 4: Convergent - synthesize
        convergent_cells = [c for c in plan.primary_cells
                          if c.operation == Operation.CONVERGENT]
        sequence.append({
            "step": 4,
            "phase": "convergent",
            "description": "Synthesize all inputs into coherent output",
            "cells": [str(c) for c in convergent_cells],
        })
        
        # Step 5: Evaluation - validate
        if plan.require_evaluation:
            sequence.append({
                "step": 5,
                "phase": "evaluation",
                "description": "Evaluate and validate the synthesis",
                "cells": [str(c) for c in plan.primary_cells
                         if c.operation == Operation.EVALUATION],
            })
        
        return sequence
