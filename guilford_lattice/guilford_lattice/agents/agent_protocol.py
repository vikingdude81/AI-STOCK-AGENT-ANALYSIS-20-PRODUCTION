"""
Agent Protocol - Standard interface for all agents.

Defines how agents communicate with the lattice coordinator.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional
from enum import Enum


class AgentStatus(Enum):
    """Status of an agent execution"""
    SUCCESS = "success"
    PARTIAL = "partial"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class AgentResult:
    """Standard result format from any agent"""
    agent_name: str
    status: AgentStatus
    
    # The main output
    output: Dict[str, Any] = field(default_factory=dict)
    
    # Pass/fail for signal logic
    passed: Optional[bool] = None
    
    # Confidence in the result (0-1)
    confidence: float = 0.5
    
    # Reasoning/explanation
    reasoning: str = ""
    
    # Warnings or issues encountered
    warnings: List[str] = field(default_factory=list)
    
    # Execution time in milliseconds
    execution_time_ms: int = 0
    
    # Raw data for debugging
    raw_data: Optional[Dict] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "agent_name": self.agent_name,
            "status": self.status.value,
            "output": self.output,
            "passed": self.passed,
            "confidence": self.confidence,
            "reasoning": self.reasoning,
            "warnings": self.warnings,
            "execution_time_ms": self.execution_time_ms,
        }


class AgentProtocol(ABC):
    """
    Base protocol that all agents must implement.
    
    This provides a standard interface for the lattice coordinator
    to interact with any agent, whether it's one of your existing
    8 agents or a new LLM-based module.
    """
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Unique name for this agent"""
        pass
    
    @property
    @abstractmethod
    def cell_mapping(self) -> tuple:
        """Primary cell this agent maps to: (operation, content, product)"""
        pass
    
    @property
    def description(self) -> str:
        """Human-readable description"""
        return f"Agent: {self.name}"
    
    @abstractmethod
    async def execute(self, 
                     ticker: str,
                     data: Dict[str, Any],
                     context: Dict[str, Any] = None) -> AgentResult:
        """
        Execute the agent's analysis.
        
        Args:
            ticker: Stock ticker to analyze
            data: Input data (prices, fundamentals, etc.)
            context: Additional context from other agents
        
        Returns:
            AgentResult with output and metadata
        """
        pass
    
    def execute_sync(self,
                    ticker: str,
                    data: Dict[str, Any],
                    context: Dict[str, Any] = None) -> AgentResult:
        """
        Synchronous version of execute.
        
        Default implementation runs the async version.
        Override for truly synchronous agents.
        """
        import asyncio
        return asyncio.run(self.execute(ticker, data, context))


class ExistingAgentWrapper(AgentProtocol):
    """
    Wrapper to adapt your existing agents to the protocol.
    
    Use this to wrap your existing agent functions without
    modifying their code.
    """
    
    def __init__(self,
                 name: str,
                 cell_mapping: tuple,
                 execute_func,
                 description: str = ""):
        """
        Args:
            name: Agent name
            cell_mapping: (operation, content, product) tuple
            execute_func: Your existing agent function
            description: Human-readable description
        """
        self._name = name
        self._cell_mapping = cell_mapping
        self._execute_func = execute_func
        self._description = description or f"Wrapped agent: {name}"
    
    @property
    def name(self) -> str:
        return self._name
    
    @property
    def cell_mapping(self) -> tuple:
        return self._cell_mapping
    
    @property
    def description(self) -> str:
        return self._description
    
    async def execute(self,
                     ticker: str,
                     data: Dict[str, Any],
                     context: Dict[str, Any] = None) -> AgentResult:
        """Execute by calling the wrapped function"""
        import time
        
        start = time.time()
        
        try:
            # Call the existing function
            result = self._execute_func(ticker, data, context)
            
            execution_time = int((time.time() - start) * 1000)
            
            # Convert to AgentResult
            if isinstance(result, dict):
                return AgentResult(
                    agent_name=self.name,
                    status=AgentStatus.SUCCESS,
                    output=result,
                    passed=result.get("pass", result.get("passed")),
                    confidence=result.get("confidence", 0.5),
                    reasoning=result.get("reason", result.get("reasoning", "")),
                    execution_time_ms=execution_time
                )
            else:
                return AgentResult(
                    agent_name=self.name,
                    status=AgentStatus.SUCCESS,
                    output={"result": result},
                    execution_time_ms=execution_time
                )
                
        except Exception as e:
            execution_time = int((time.time() - start) * 1000)
            return AgentResult(
                agent_name=self.name,
                status=AgentStatus.FAILED,
                output={"error": str(e)},
                warnings=[f"Agent failed: {str(e)}"],
                execution_time_ms=execution_time
            )


# Factory function to create wrappers for your existing agents
def wrap_existing_agents(agent_functions: Dict[str, tuple]) -> Dict[str, AgentProtocol]:
    """
    Create wrapped agents from your existing functions.
    
    Args:
        agent_functions: Dict mapping name to (func, cell_mapping, description)
    
    Returns:
        Dict of wrapped agents
    
    Example:
        from your_module import run_tepper, run_magnet
        
        wrapped = wrap_existing_agents({
            "tepper_valuation": (
                run_tepper,
                ("evaluation", "symbolic", "implications"),
                "Reverse DCF valuation"
            ),
            "magnet": (
                run_magnet,
                ("cognition", "behavioral", "systems"),
                "Network momentum analysis"
            )
        })
    """
    wrapped = {}
    
    for name, (func, cell_mapping, description) in agent_functions.items():
        wrapped[name] = ExistingAgentWrapper(
            name=name,
            cell_mapping=cell_mapping,
            execute_func=func,
            description=description
        )
    
    return wrapped
