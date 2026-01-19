"""
Evaluation Module - Validate and assess analysis quality.
"""

from typing import Dict, Any, List
from dataclasses import dataclass
import json

from .agent_protocol import AgentProtocol, AgentResult, AgentStatus


@dataclass 
class EvaluationOutput:
    """Output from evaluation"""
    contradictions: List[str]
    risks: List[str]
    confidence_appropriate: bool
    adjusted_confidence: float
    validation_notes: List[str]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "contradictions": self.contradictions,
            "risks": self.risks,
            "confidence_appropriate": self.confidence_appropriate,
            "adjusted_confidence": self.adjusted_confidence,
            "validation_notes": self.validation_notes
        }


class EvaluationModule(AgentProtocol):
    """Evaluates and validates the analysis."""
    
    PROMPT = """Evaluate this analysis for {ticker}.

PROPOSED SIGNAL: {signal} (confidence: {confidence})
RATIONALE: {rationale}

AGENT RESULTS:
{agent_results}

HISTORICAL RELIABILITY:
Pattern reliability: {pattern_reliability}
Cell reliability: {cell_reliability}

DIVERGENT ANALYSIS:
Bear case: {bear_case}

Evaluate:
1. CONTRADICTIONS: Conflicting signals between agents or with history
2. RISKS: Key risks not captured
3. CONFIDENCE_APPROPRIATE: Is the confidence level justified?
4. ADJUSTED_CONFIDENCE: Suggested adjustment (0-1) or null
5. VALIDATION_NOTES: Other observations

Respond in JSON:
{{
    "contradictions": ["...", "..."],
    "risks": ["...", "..."],
    "confidence_appropriate": true/false,
    "adjusted_confidence": 0.0-1.0 or null,
    "validation_notes": ["...", "..."]
}}
"""
    
    def __init__(self, llm_client):
        self.llm = llm_client
    
    @property
    def name(self) -> str:
        return "evaluation_module"
    
    @property
    def cell_mapping(self) -> tuple:
        return ("evaluation", "semantic", "relations")
    
    @property
    def description(self) -> str:
        return "Validates analysis and identifies contradictions"
    
    async def execute(self, ticker: str, data: Dict[str, Any],
                     context: Dict[str, Any] = None) -> AgentResult:
        import time
        start = time.time()
        context = context or {}
        
        prompt = self.PROMPT.format(
            ticker=ticker,
            signal=data.get("signal", "UNKNOWN"),
            confidence=data.get("confidence", 0.5),
            rationale=data.get("rationale", "N/A"),
            agent_results=json.dumps(data.get("agent_results", {}), indent=2),
            pattern_reliability=context.get("pattern_reliability", "N/A"),
            cell_reliability=context.get("cell_reliability", {}),
            bear_case=data.get("bear_case", "N/A")
        )
        
        response = await self.llm.generate(prompt)
        output = self._parse_response(response, data)
        
        return AgentResult(
            agent_name=self.name,
            status=AgentStatus.SUCCESS,
            output=output.to_dict(),
            confidence=0.8,
            reasoning="Validated analysis",
            execution_time_ms=int((time.time() - start) * 1000)
        )
    
    def execute_sync(self, ticker: str, data: Dict[str, Any],
                    context: Dict[str, Any] = None) -> AgentResult:
        import time
        start = time.time()
        context = context or {}
        
        prompt = self.PROMPT.format(
            ticker=ticker,
            signal=data.get("signal", "UNKNOWN"),
            confidence=data.get("confidence", 0.5),
            rationale=data.get("rationale", "N/A"),
            agent_results=json.dumps(data.get("agent_results", {}), indent=2),
            pattern_reliability=context.get("pattern_reliability", "N/A"),
            cell_reliability=context.get("cell_reliability", {}),
            bear_case=data.get("bear_case", "N/A")
        )
        
        response = self.llm.generate_sync(prompt)
        output = self._parse_response(response, data)
        
        return AgentResult(
            agent_name=self.name,
            status=AgentStatus.SUCCESS,
            output=output.to_dict(),
            confidence=0.8,
            reasoning="Validated analysis",
            execution_time_ms=int((time.time() - start) * 1000)
        )
    
    def _parse_response(self, response: str, data: Dict) -> EvaluationOutput:
        try:
            start = response.find('{')
            end = response.rfind('}') + 1
            if start >= 0 and end > start:
                parsed = json.loads(response[start:end])
                return EvaluationOutput(
                    contradictions=parsed.get("contradictions", []),
                    risks=parsed.get("risks", []),
                    confidence_appropriate=parsed.get("confidence_appropriate", True),
                    adjusted_confidence=parsed.get("adjusted_confidence"),
                    validation_notes=parsed.get("validation_notes", [])
                )
        except (json.JSONDecodeError, KeyError):
            pass
        return self._fallback_evaluation(data)
    
    def _fallback_evaluation(self, data: Dict) -> EvaluationOutput:
        """Rule-based fallback evaluation"""
        contradictions = []
        risks = []
        
        agents = data.get("agent_results", {}).get("agents", {})
        
        # Check for contradictions
        tepper = agents.get("tepper_valuation", {}).get("pass")
        magnet = agents.get("magnet", {}).get("pass")
        mshgfn = agents.get("ms_hgfn", {}).get("pass")
        ml = agents.get("dynamic_ml", {})
        
        if tepper and not magnet:
            contradictions.append("Valuation positive but momentum negative")
        if magnet and not tepper:
            contradictions.append("Momentum positive but valuation concerns")
        if ml.get("confidence", 0) < 0.55 and ml.get("pass"):
            contradictions.append("ML passes but confidence is low")
        
        # Standard risks
        if not ml.get("validated"):
            risks.append("ML model not validated")
        
        confidence = data.get("confidence", 0.5)
        passing_count = sum(1 for x in [tepper, magnet, mshgfn] if x)
        
        confidence_appropriate = True
        adjusted = None
        
        if confidence > 0.7 and passing_count < 3:
            confidence_appropriate = False
            adjusted = 0.6
        elif confidence > 0.8 and contradictions:
            confidence_appropriate = False
            adjusted = confidence - 0.1
        
        return EvaluationOutput(
            contradictions=contradictions,
            risks=risks or ["Standard market risk"],
            confidence_appropriate=confidence_appropriate,
            adjusted_confidence=adjusted,
            validation_notes=["Fallback evaluation - LLM unavailable"]
        )
