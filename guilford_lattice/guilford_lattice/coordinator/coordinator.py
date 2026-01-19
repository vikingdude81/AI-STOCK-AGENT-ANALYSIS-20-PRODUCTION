"""
Lattice Coordinator - The executive function using your 32B Ollama model.

This is the brain of the system. It:
1. Classifies incoming tasks
2. Creates execution plans
3. Coordinates agent execution
4. Synthesizes outputs
5. Tracks provenance
"""

import asyncio
import json
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from ..core.lattice import GuilfordLattice
from ..core.routing import LatticeRouter, RoutingPlan, TaskType
from ..core.cell import CellCoordinates, Operation
from ..memory.memory_system import LatticeMemory, MemoryContext


@dataclass
class AnalysisResult:
    """Complete result from a lattice-coordinated analysis"""
    ticker: str
    signal: str
    confidence: float
    
    # Core agent results (from your 8 agents)
    agent_results: Dict[str, Any] = field(default_factory=dict)
    
    # Lattice enhancements
    lattice_path: List[str] = field(default_factory=list)
    memory_context: Optional[str] = None
    bear_case: Optional[str] = None
    alternative_scenarios: List[str] = field(default_factory=list)
    contradictions: List[str] = field(default_factory=list)
    
    # Provenance
    task_id: str = ""
    timestamp: str = ""
    execution_time_ms: int = 0
    
    # Raw data for debugging
    raw_routing_plan: Optional[Dict] = None
    raw_memory: Optional[Dict] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "ticker": self.ticker,
            "signal": self.signal,
            "confidence": self.confidence,
            "agent_results": self.agent_results,
            "lattice_path": self.lattice_path,
            "memory_context": self.memory_context,
            "bear_case": self.bear_case,
            "alternative_scenarios": self.alternative_scenarios,
            "contradictions": self.contradictions,
            "task_id": self.task_id,
            "timestamp": self.timestamp,
            "execution_time_ms": self.execution_time_ms,
        }
    
    def summary(self) -> str:
        """Human-readable summary"""
        lines = [
            f"=== {self.ticker} Analysis ===",
            f"Signal: {self.signal} (Confidence: {self.confidence:.1%})",
            f"Lattice path: {' → '.join(self.lattice_path[:5])}...",
        ]
        
        if self.memory_context:
            lines.append(f"History: {self.memory_context}")
        
        if self.bear_case:
            lines.append(f"Bear case: {self.bear_case}")
        
        if self.contradictions:
            lines.append(f"⚠ Contradictions: {', '.join(self.contradictions)}")
        
        return "\n".join(lines)


class OllamaClient:
    """Simple async client for Ollama API"""
    
    def __init__(self, model: str, host: str = "http://localhost:11434",
                 timeout: int = 120, temperature: float = 0.7):
        self.model = model
        self.host = host
        self.timeout = timeout
        self.temperature = temperature
    
    async def generate(self, prompt: str, system: str = None) -> str:
        """Generate a response from the model"""
        try:
            import httpx
            
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": self.temperature,
                }
            }
            
            if system:
                payload["system"] = system
            
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.host}/api/generate",
                    json=payload
                )
                
                if response.status_code == 200:
                    return response.json().get("response", "")
                else:
                    return f"Error: {response.status_code}"
                    
        except Exception as e:
            return f"Error: {str(e)}"
    
    def generate_sync(self, prompt: str, system: str = None) -> str:
        """Synchronous version of generate"""
        try:
            import httpx
            
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": self.temperature,
                }
            }
            
            if system:
                payload["system"] = system
            
            response = httpx.post(
                f"{self.host}/api/generate",
                json=payload,
                timeout=self.timeout
            )
            
            if response.status_code == 200:
                return response.json().get("response", "")
            else:
                return f"Error: {response.status_code}"
                
        except Exception as e:
            return f"Error: {str(e)}"


class LatticeCoordinator:
    """
    Main coordinator for the Guilford Lattice system.
    
    Uses your 32B Ollama model to:
    - Classify and route tasks
    - Generate divergent hypotheses
    - Synthesize agent outputs
    - Evaluate and validate results
    """
    
    def __init__(self,
                 ollama_model: str = "your-32b-model",
                 ollama_host: str = "http://localhost:11434",
                 config_path: str = None,
                 existing_pipeline: Callable = None):
        """
        Initialize the coordinator.
        
        Args:
            ollama_model: Name of your Ollama model
            ollama_host: Ollama server URL
            config_path: Path to config file (optional)
            existing_pipeline: Your existing analysis function (optional)
        """
        self.ollama_model = ollama_model
        self.ollama_host = ollama_host
        
        # Initialize components
        self.llm = OllamaClient(
            model=ollama_model,
            host=ollama_host
        )
        
        self.lattice = GuilfordLattice()
        self.router = LatticeRouter(self.lattice, self.llm)
        self.memory = LatticeMemory()
        
        # Store reference to existing pipeline
        self.existing_pipeline = existing_pipeline
        
        # Load prompts
        self.prompts = self._load_prompts()
    
    def _load_prompts(self) -> Dict[str, str]:
        """Load prompt templates"""
        prompts_dir = Path(__file__).parent.parent / "prompts"
        prompts = {}
        
        prompt_files = [
            "classifier.txt",
            "divergent.txt", 
            "convergent.txt",
            "evaluator.txt"
        ]
        
        for filename in prompt_files:
            filepath = prompts_dir / filename
            if filepath.exists():
                prompts[filename.replace(".txt", "")] = filepath.read_text()
        
        return prompts
    
    async def analyze(self, ticker: str, scan_type: str = "growth",
                     context: Dict[str, Any] = None) -> AnalysisResult:
        """
        Run a complete lattice-coordinated analysis.
        
        Args:
            ticker: Stock ticker to analyze
            scan_type: Type of scan (growth, value, etc.)
            context: Additional context
        
        Returns:
            AnalysisResult with signal, confidence, and enrichments
        """
        start_time = datetime.now()
        context = context or {}
        context["ticker"] = ticker
        context["scan_type"] = scan_type
        
        # Step 1: Create routing plan
        query = f"Analyze {ticker} for {scan_type} potential"
        routing_plan = self.router.create_routing_plan(query, context)
        
        # Step 2: Retrieve memory context
        memory_context = self.memory.retrieve_context(
            ticker=ticker,
            cell_coords=[str(c) for c in routing_plan.primary_cells]
        )
        
        # Step 3: Run existing pipeline (your 8 agents)
        agent_results = await self._run_existing_pipeline(ticker, scan_type)
        
        # Step 4: Generate divergent hypotheses
        divergent_results = await self._run_divergent(
            ticker, agent_results, memory_context, routing_plan
        )
        
        # Step 5: Synthesize all inputs
        synthesis = await self._run_convergent(
            ticker, agent_results, memory_context, divergent_results
        )
        
        # Step 6: Evaluate and validate
        evaluation = await self._run_evaluation(
            ticker, synthesis, agent_results, memory_context
        )
        
        # Build final result
        execution_time = int((datetime.now() - start_time).total_seconds() * 1000)
        
        result = AnalysisResult(
            ticker=ticker,
            signal=synthesis.get("signal", "HOLD"),
            confidence=synthesis.get("confidence", 0.5),
            agent_results=agent_results,
            lattice_path=[str(c) for c in routing_plan.primary_cells],
            memory_context=memory_context.get_summary(),
            bear_case=divergent_results.get("bear_case"),
            alternative_scenarios=divergent_results.get("scenarios", []),
            contradictions=evaluation.get("contradictions", []),
            task_id=routing_plan.task_id,
            timestamp=datetime.now().isoformat(),
            execution_time_ms=execution_time,
            raw_routing_plan=routing_plan.to_dict(),
            raw_memory=memory_context.to_dict(),
        )
        
        # Store in memory
        self.memory.store_analysis(
            ticker=ticker,
            signal=result.signal,
            confidence=result.confidence,
            cell_path=result.lattice_path,
            agent_results=agent_results,
            metadata={"scan_type": scan_type}
        )
        
        return result
    
    def analyze_sync(self, ticker: str, scan_type: str = "growth",
                    context: Dict[str, Any] = None) -> AnalysisResult:
        """Synchronous version of analyze"""
        return asyncio.run(self.analyze(ticker, scan_type, context))
    
    async def _run_existing_pipeline(self, ticker: str, 
                                    scan_type: str) -> Dict[str, Any]:
        """
        Run your existing 8-agent pipeline.
        
        If existing_pipeline is provided, use it.
        Otherwise, return placeholder structure.
        """
        if self.existing_pipeline:
            # Call your existing pipeline
            try:
                result = self.existing_pipeline(ticker, scan_type)
                return result
            except Exception as e:
                return {"error": str(e), "pipeline_available": False}
        
        # Return placeholder structure matching your pipeline
        return {
            "ticker": ticker,
            "scan_type": scan_type,
            "pipeline_available": False,
            "agents": {
                "alchemy_screener": {"pass": None, "reason": "Pipeline not connected"},
                "tepper_valuation": {"pass": None, "implied_growth": None},
                "coarse_grain": {"sector": None},
                "ricci_flow": {"cluster": None},
                "magnet": {"pass": None, "cluster_return": None},
                "deltalag": {"is_leader": None, "stability_bonus": None},
                "ms_hgfn": {"pass": None, "timeframes_aligned": None},
                "dynamic_ml": {"pass": None, "confidence": None, "validated": None},
            }
        }
    
    async def _run_divergent(self, ticker: str, agent_results: Dict[str, Any],
                            memory_context: MemoryContext,
                            routing_plan: RoutingPlan) -> Dict[str, Any]:
        """
        Run divergent thinking - generate alternative hypotheses.
        """
        prompt = f"""You are analyzing {ticker}. Generate alternative hypotheses and scenarios.

AGENT RESULTS:
{json.dumps(agent_results, indent=2)}

HISTORICAL CONTEXT:
{memory_context.get_summary()}

Generate:
1. BEAR_CASE: The strongest argument AGAINST this stock right now
2. SCENARIOS: 2-3 alternative scenarios that could play out
3. BLIND_SPOTS: What might we be missing in this analysis?

Respond in JSON format:
{{
    "bear_case": "...",
    "scenarios": ["scenario 1", "scenario 2"],
    "blind_spots": ["blind spot 1", "blind spot 2"]
}}
"""
        
        response = await self.llm.generate(prompt)
        
        try:
            # Extract JSON from response
            start = response.find('{')
            end = response.rfind('}') + 1
            if start >= 0 and end > start:
                return json.loads(response[start:end])
        except json.JSONDecodeError:
            pass
        
        return {
            "bear_case": "Unable to generate bear case",
            "scenarios": [],
            "blind_spots": []
        }
    
    async def _run_convergent(self, ticker: str, agent_results: Dict[str, Any],
                             memory_context: MemoryContext,
                             divergent_results: Dict[str, Any]) -> Dict[str, Any]:
        """
        Run convergent synthesis - combine all inputs into final signal.
        """
        prompt = f"""Synthesize all analysis inputs for {ticker} into a final signal.

AGENT RESULTS:
{json.dumps(agent_results, indent=2)}

HISTORICAL CONTEXT:
{memory_context.get_summary()}

ALTERNATIVE PERSPECTIVES:
Bear case: {divergent_results.get('bear_case', 'N/A')}
Scenarios: {divergent_results.get('scenarios', [])}
Blind spots: {divergent_results.get('blind_spots', [])}

Based on ALL inputs, determine:
1. SIGNAL: BUY, WATCHLIST, or HOLD
2. CONFIDENCE: 0.0 to 1.0
3. RATIONALE: Brief explanation

Consider:
- Do the agents agree or conflict?
- Does history support or contradict current signals?
- How severe is the bear case?
- What's the risk/reward?

Respond in JSON:
{{
    "signal": "BUY|WATCHLIST|HOLD",
    "confidence": 0.0-1.0,
    "rationale": "..."
}}
"""
        
        response = await self.llm.generate(prompt)
        
        try:
            start = response.find('{')
            end = response.rfind('}') + 1
            if start >= 0 and end > start:
                return json.loads(response[start:end])
        except json.JSONDecodeError:
            pass
        
        # Fallback to original signal logic if LLM fails
        return self._fallback_signal_logic(agent_results)
    
    def _fallback_signal_logic(self, agent_results: Dict[str, Any]) -> Dict[str, Any]:
        """
        Fallback to your original signal logic.
        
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
        
        if tepper_pass and magnet_pass and mshgfn_pass:
            signal = "BUY"
            confidence = 0.8
        elif (tepper_pass or magnet_pass) and mshgfn_pass:
            signal = "WATCHLIST"
            confidence = 0.6
        else:
            signal = "HOLD"
            confidence = 0.4
        
        return {
            "signal": signal,
            "confidence": confidence,
            "rationale": "Fallback signal logic (LLM synthesis unavailable)"
        }
    
    async def _run_evaluation(self, ticker: str, synthesis: Dict[str, Any],
                             agent_results: Dict[str, Any],
                             memory_context: MemoryContext) -> Dict[str, Any]:
        """
        Run evaluation - validate the synthesis and identify contradictions.
        """
        prompt = f"""Evaluate this analysis for {ticker}.

PROPOSED SIGNAL: {synthesis.get('signal')} (confidence: {synthesis.get('confidence')})
RATIONALE: {synthesis.get('rationale', 'N/A')}

AGENT RESULTS:
{json.dumps(agent_results, indent=2)}

HISTORICAL RELIABILITY:
Pattern reliability: {memory_context.pattern_reliability}
Cell reliability: {memory_context.cell_reliability}

Identify:
1. CONTRADICTIONS: Any conflicting signals between agents or with history
2. RISKS: Key risks not captured in the signal
3. VALIDATION: Is the confidence level appropriate?

Respond in JSON:
{{
    "contradictions": ["..."],
    "risks": ["..."],
    "confidence_appropriate": true/false,
    "adjusted_confidence": 0.0-1.0 or null
}}
"""
        
        response = await self.llm.generate(prompt)
        
        try:
            start = response.find('{')
            end = response.rfind('}') + 1
            if start >= 0 and end > start:
                return json.loads(response[start:end])
        except json.JSONDecodeError:
            pass
        
        return {
            "contradictions": [],
            "risks": [],
            "confidence_appropriate": True,
            "adjusted_confidence": None
        }
    
    def get_lattice_status(self) -> Dict[str, Any]:
        """Get current status of the lattice system"""
        return {
            "lattice_stats": self.lattice.get_lattice_statistics(),
            "memory_stats": self.memory.get_statistics(),
            "model": self.ollama_model,
            "host": self.ollama_host,
        }
    
    def visualize_lattice(self) -> str:
        """Get ASCII visualization of the lattice"""
        return self.lattice.visualize_full()
