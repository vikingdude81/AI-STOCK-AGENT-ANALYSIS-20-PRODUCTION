"""
Output Synthesizer - Combines all inputs into final output.

Implements the convergent thinking phase of the lattice.
"""

from typing import Dict, Any, List, Optional
from dataclasses import dataclass
import json


@dataclass
class SynthesisResult:
    """Result of synthesis phase"""
    signal: str
    confidence: float
    rationale: str
    key_factors: List[str]
    risks: List[str]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "signal": self.signal,
            "confidence": self.confidence,
            "rationale": self.rationale,
            "key_factors": self.key_factors,
            "risks": self.risks
        }


class OutputSynthesizer:
    """
    Synthesizes all analysis inputs into a final output.
    
    This is the convergent thinking phase - taking all the
    disparate inputs and producing a unified conclusion.
    """
    
    SYNTHESIS_PROMPT = """Synthesize all inputs into a final trading signal for {ticker}.

=== AGENT RESULTS ===
{agent_results}

=== HISTORICAL CONTEXT ===
{memory_context}

=== ALTERNATIVE PERSPECTIVES ===
Bear Case: {bear_case}
Scenarios: {scenarios}

=== YOUR TASK ===
Combine ALL inputs to determine:

1. SIGNAL: BUY, WATCHLIST, or HOLD
   - BUY: Strong conviction, multiple confirming signals
   - WATCHLIST: Promising but needs confirmation
   - HOLD: Insufficient evidence or conflicting signals

2. CONFIDENCE: 0.0 to 1.0
   - Consider agreement between agents
   - Consider historical pattern reliability
   - Consider severity of bear case

3. KEY_FACTORS: Top 3 factors driving the signal

4. RISKS: Top 3 risks to monitor

Respond in JSON:
{{
    "signal": "BUY|WATCHLIST|HOLD",
    "confidence": 0.0-1.0,
    "rationale": "...",
    "key_factors": ["factor1", "factor2", "factor3"],
    "risks": ["risk1", "risk2", "risk3"]
}}
"""
    
    def __init__(self, llm_client):
        self.llm = llm_client
    
    async def synthesize(self,
                        ticker: str,
                        agent_results: Dict[str, Any],
                        memory_context: str,
                        divergent_results: Dict[str, Any]) -> SynthesisResult:
        """
        Synthesize all inputs into final output.
        """
        prompt = self.SYNTHESIS_PROMPT.format(
            ticker=ticker,
            agent_results=json.dumps(agent_results, indent=2),
            memory_context=memory_context,
            bear_case=divergent_results.get("bear_case", "N/A"),
            scenarios=divergent_results.get("scenarios", [])
        )
        
        response = await self.llm.generate(prompt)
        return self._parse_response(response, agent_results)
    
    def synthesize_sync(self,
                       ticker: str,
                       agent_results: Dict[str, Any],
                       memory_context: str,
                       divergent_results: Dict[str, Any]) -> SynthesisResult:
        """Synchronous version"""
        prompt = self.SYNTHESIS_PROMPT.format(
            ticker=ticker,
            agent_results=json.dumps(agent_results, indent=2),
            memory_context=memory_context,
            bear_case=divergent_results.get("bear_case", "N/A"),
            scenarios=divergent_results.get("scenarios", [])
        )
        
        response = self.llm.generate_sync(prompt)
        return self._parse_response(response, agent_results)
    
    def _parse_response(self, response: str, 
                       agent_results: Dict[str, Any]) -> SynthesisResult:
        """Parse LLM response"""
        try:
            start = response.find('{')
            end = response.rfind('}') + 1
            if start >= 0 and end > start:
                data = json.loads(response[start:end])
                return SynthesisResult(
                    signal=data.get("signal", "HOLD"),
                    confidence=data.get("confidence", 0.5),
                    rationale=data.get("rationale", ""),
                    key_factors=data.get("key_factors", []),
                    risks=data.get("risks", [])
                )
        except (json.JSONDecodeError, KeyError):
            pass
        
        # Fallback
        return self._fallback_synthesis(agent_results)
    
    def _fallback_synthesis(self, agent_results: Dict[str, Any]) -> SynthesisResult:
        """
        Fallback using original signal logic:
        
        if tepper_pass and magnet_pass and mshgfn_pass:
            signal = "BUY"
        elif (tepper_pass or magnet_pass) and mshgfn_pass:
            signal = "WATCHLIST"
        else:
            signal = "HOLD"
        """
        agents = agent_results.get("agents", {})
        
        tepper_pass = agents.get("tepper_valuation", {}).get("pass", False)
        magnet_pass = agents.get("magnet", {}).get("pass", False)
        mshgfn_pass = agents.get("ms_hgfn", {}).get("pass", False)
        ml_confidence = agents.get("dynamic_ml", {}).get("confidence", 0)
        
        key_factors = []
        if tepper_pass:
            key_factors.append("Tepper valuation passed")
        if magnet_pass:
            key_factors.append("MaGNet momentum positive")
        if mshgfn_pass:
            key_factors.append("Multi-scale trends aligned")
        
        if tepper_pass and magnet_pass and mshgfn_pass:
            signal = "BUY"
            confidence = 0.75 + (ml_confidence - 0.5) * 0.1 if ml_confidence else 0.75
        elif (tepper_pass or magnet_pass) and mshgfn_pass:
            signal = "WATCHLIST"
            confidence = 0.55 + (ml_confidence - 0.5) * 0.1 if ml_confidence else 0.55
        else:
            signal = "HOLD"
            confidence = 0.3
        
        return SynthesisResult(
            signal=signal,
            confidence=min(max(confidence, 0), 1),
            rationale="Fallback signal logic (LLM unavailable)",
            key_factors=key_factors or ["Insufficient passing criteria"],
            risks=["LLM synthesis unavailable - using rule-based fallback"]
        )


class WeightedVoteSynthesizer:
    """
    Alternative synthesizer using weighted voting.
    
    Doesn't require LLM - uses cell reliability scores as weights.
    """
    
    def __init__(self, cell_weights: Dict[str, float] = None):
        self.cell_weights = cell_weights or {}
    
    def synthesize(self,
                  agent_results: Dict[str, Any],
                  cell_reliability: Dict[str, float]) -> SynthesisResult:
        """
        Synthesize using weighted voting.
        """
        # Each agent casts a vote weighted by its cell reliability
        votes = {"BUY": 0, "WATCHLIST": 0, "HOLD": 0}
        
        agents = agent_results.get("agents", {})
        
        # Map agent results to votes
        agent_votes = {
            "tepper_valuation": "BUY" if agents.get("tepper_valuation", {}).get("pass") else "HOLD",
            "magnet": "BUY" if agents.get("magnet", {}).get("pass") else "HOLD",
            "ms_hgfn": "BUY" if agents.get("ms_hgfn", {}).get("pass") else "HOLD",
            "dynamic_ml": "BUY" if agents.get("dynamic_ml", {}).get("pass") else "HOLD",
        }
        
        # Weight by reliability
        for agent, vote in agent_votes.items():
            cell_id = self._agent_to_cell(agent)
            weight = cell_reliability.get(cell_id, 0.5)
            votes[vote] += weight
        
        # Determine signal
        total = sum(votes.values())
        if total > 0:
            buy_ratio = votes["BUY"] / total
            if buy_ratio > 0.6:
                signal = "BUY"
                confidence = buy_ratio
            elif buy_ratio > 0.4:
                signal = "WATCHLIST"
                confidence = 0.5 + buy_ratio * 0.2
            else:
                signal = "HOLD"
                confidence = 1 - buy_ratio
        else:
            signal = "HOLD"
            confidence = 0.5
        
        return SynthesisResult(
            signal=signal,
            confidence=confidence,
            rationale="Weighted vote synthesis",
            key_factors=[f"{k}: {v:.2f}" for k, v in votes.items()],
            risks=["Using weighted voting - no LLM reasoning"]
        )
    
    def _agent_to_cell(self, agent: str) -> str:
        """Map agent name to primary cell ID"""
        mapping = {
            "tepper_valuation": "evaluation_symbolic_implications",
            "magnet": "cognition_behavioral_systems",
            "ms_hgfn": "convergent_figural_systems",
            "dynamic_ml": "evaluation_symbolic_implications",
        }
        return mapping.get(agent, "unknown")
