"""
Divergent Module - Generate alternative hypotheses and scenarios.
"""

from typing import Dict, Any, List
from dataclasses import dataclass
import json

from .agent_protocol import AgentProtocol, AgentResult, AgentStatus


@dataclass
class DivergentOutput:
    """Output from divergent thinking"""
    bear_case: str
    scenarios: List[str]
    blind_spots: List[str]
    alternative_interpretations: List[str]
    what_if_questions: List[str]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "bear_case": self.bear_case,
            "scenarios": self.scenarios,
            "blind_spots": self.blind_spots,
            "alternative_interpretations": self.alternative_interpretations,
            "what_if_questions": self.what_if_questions
        }


class DivergentModule(AgentProtocol):
    """Generates alternative hypotheses, bear cases, and scenarios."""
    
    PROMPT = """Generate alternative perspectives for {ticker}.

CURRENT ANALYSIS:
{agent_results}

HISTORICAL CONTEXT:
{memory_context}

Generate:
1. BEAR_CASE: Strongest argument against this stock
2. SCENARIOS: 3 alternative scenarios (best/worst/unexpected)
3. BLIND_SPOTS: What might we be missing?
4. ALTERNATIVE_INTERPRETATIONS: Different ways to read the data
5. WHAT_IF_QUESTIONS: Questions that could change the thesis

Respond in JSON:
{{
    "bear_case": "...",
    "scenarios": ["...", "...", "..."],
    "blind_spots": ["...", "..."],
    "alternative_interpretations": ["...", "..."],
    "what_if_questions": ["...", "..."]
}}
"""
    
    def __init__(self, llm_client):
        self.llm = llm_client
    
    @property
    def name(self) -> str:
        return "divergent_module"
    
    @property
    def cell_mapping(self) -> tuple:
        return ("divergent", "semantic", "implications")
    
    @property
    def description(self) -> str:
        return "Generates alternative hypotheses and bear cases"
    
    async def execute(self, ticker: str, data: Dict[str, Any],
                     context: Dict[str, Any] = None) -> AgentResult:
        import time
        start = time.time()
        context = context or {}
        
        prompt = self.PROMPT.format(
            ticker=ticker,
            agent_results=json.dumps(data.get("agent_results", {}), indent=2),
            memory_context=context.get("memory_context", "No context")
        )
        
        response = await self.llm.generate(prompt)
        output = self._parse_response(response)
        
        return AgentResult(
            agent_name=self.name,
            status=AgentStatus.SUCCESS,
            output=output.to_dict(),
            confidence=0.7,
            reasoning="Generated alternative perspectives",
            execution_time_ms=int((time.time() - start) * 1000)
        )
    
    def execute_sync(self, ticker: str, data: Dict[str, Any],
                    context: Dict[str, Any] = None) -> AgentResult:
        import time
        start = time.time()
        context = context or {}
        
        prompt = self.PROMPT.format(
            ticker=ticker,
            agent_results=json.dumps(data.get("agent_results", {}), indent=2),
            memory_context=context.get("memory_context", "No context")
        )
        
        response = self.llm.generate_sync(prompt)
        output = self._parse_response(response)
        
        return AgentResult(
            agent_name=self.name,
            status=AgentStatus.SUCCESS,
            output=output.to_dict(),
            confidence=0.7,
            reasoning="Generated alternative perspectives",
            execution_time_ms=int((time.time() - start) * 1000)
        )
    
    def _parse_response(self, response: str) -> DivergentOutput:
        try:
            start = response.find('{')
            end = response.rfind('}') + 1
            if start >= 0 and end > start:
                data = json.loads(response[start:end])
                return DivergentOutput(
                    bear_case=data.get("bear_case", "Unable to generate"),
                    scenarios=data.get("scenarios", []),
                    blind_spots=data.get("blind_spots", []),
                    alternative_interpretations=data.get("alternative_interpretations", []),
                    what_if_questions=data.get("what_if_questions", [])
                )
        except (json.JSONDecodeError, KeyError):
            pass
        return self._fallback()
    
    def _fallback(self) -> DivergentOutput:
        return DivergentOutput(
            bear_case="Consider: valuation risk, competition, execution risk",
            scenarios=["Bull: Growth exceeds", "Bear: Multiples compress", "Unexpected: Macro shock"],
            blind_spots=["Historical reliability", "Regime changes"],
            alternative_interpretations=["Bears see momentum as overextension"],
            what_if_questions=["What if growth decelerates?"]
        )
