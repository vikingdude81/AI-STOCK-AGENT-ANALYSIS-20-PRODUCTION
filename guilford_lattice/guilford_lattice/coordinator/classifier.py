"""
Task Classifier - LLM-based task classification.

Uses your 32B model to classify tasks along the three lattice dimensions.
"""

from typing import Dict, Any, List, Tuple
from dataclasses import dataclass
import json


@dataclass
class Classification:
    """Classification result"""
    contents: List[Tuple[str, float]]
    operations: List[Tuple[str, float]]
    products: List[Tuple[str, float]]
    task_type: str
    reasoning: str
    confidence: float


class TaskClassifier:
    """Classifies tasks along the three lattice dimensions using LLM."""
    
    CLASSIFIER_PROMPT = """You are a task classifier for a stock analysis system.

Classify this task along THREE dimensions:

TASK: {query}
CONTEXT: {context}

DIMENSION 1 - CONTENT TYPE (what kind of information):
- figural: Visual patterns, charts
- symbolic: Numbers, ratios, quantitative
- semantic: Text, news, narrative
- behavioral: Actions, flows, movements

DIMENSION 2 - OPERATION (what cognitive process):
- cognition: Perceive, understand, identify
- memory: Recall history, retrieve similar
- divergent: Generate alternatives
- convergent: Synthesize, select best
- evaluation: Judge, validate

DIMENSION 3 - PRODUCT (output level):
- units: Single facts
- classes: Categories
- relations: Connections
- systems: Complete models
- transformations: Changes, trends
- implications: Predictions

TASK TYPE:
- analyze_stock / run_scan / explain_signal / backtest / compare / research / custom

Respond ONLY with valid JSON:
{{
    "contents": [["type", confidence], ...],
    "operations": [["type", confidence], ...],
    "products": [["type", confidence], ...],
    "task_type": "type",
    "reasoning": "brief explanation"
}}
"""

    def __init__(self, llm_client):
        self.llm = llm_client
    
    async def classify(self, query: str, context: Dict[str, Any] = None) -> Classification:
        prompt = self.CLASSIFIER_PROMPT.format(
            query=query,
            context=json.dumps(context or {})
        )
        response = await self.llm.generate(prompt)
        return self._parse_response(response, query)
    
    def classify_sync(self, query: str, context: Dict[str, Any] = None) -> Classification:
        prompt = self.CLASSIFIER_PROMPT.format(
            query=query,
            context=json.dumps(context or {})
        )
        response = self.llm.generate_sync(prompt)
        return self._parse_response(response, query)
    
    def _parse_response(self, response: str, query: str) -> Classification:
        try:
            start = response.find('{')
            end = response.rfind('}') + 1
            if start >= 0 and end > start:
                data = json.loads(response[start:end])
                return Classification(
                    contents=data.get("contents", [["symbolic", 0.5]]),
                    operations=data.get("operations", [["cognition", 0.5]]),
                    products=data.get("products", [["implications", 0.5]]),
                    task_type=data.get("task_type", "custom"),
                    reasoning=data.get("reasoning", ""),
                    confidence=self._calculate_confidence(data)
                )
        except (json.JSONDecodeError, KeyError):
            pass
        return self._fallback_classify(query)
    
    def _calculate_confidence(self, data: Dict) -> float:
        scores = []
        for dim in ["contents", "operations", "products"]:
            if dim in data and data[dim]:
                scores.append(max(s for _, s in data[dim]))
        return sum(scores) / len(scores) if scores else 0.5
    
    def _fallback_classify(self, query: str) -> Classification:
        query_lower = query.lower()
        contents = []
        if any(w in query_lower for w in ["chart", "pattern", "technical"]):
            contents.append(("figural", 0.7))
        if any(w in query_lower for w in ["price", "valuation", "metric"]):
            contents.append(("symbolic", 0.7))
        if any(w in query_lower for w in ["news", "sentiment", "earnings"]):
            contents.append(("semantic", 0.7))
        if any(w in query_lower for w in ["flow", "momentum"]):
            contents.append(("behavioral", 0.7))
        if not contents:
            contents = [("symbolic", 0.5)]
        
        task_type = "analyze_stock"
        if "scan" in query_lower:
            task_type = "run_scan"
        elif "why" in query_lower:
            task_type = "explain_signal"
        
        return Classification(
            contents=contents,
            operations=[("cognition", 0.6)],
            products=[("implications", 0.6)],
            task_type=task_type,
            reasoning="Fallback classification",
            confidence=0.5
        )
