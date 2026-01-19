"""
Stock Pipeline Integration - Connects lattice to your existing 8-agent system.

This module wraps your existing ai_stock_agent_analysis.py without modifying it.
"""

import asyncio
import importlib.util
import sys
from typing import Dict, Any, Callable, Optional
from pathlib import Path
from dataclasses import dataclass

from ..coordinator.coordinator import LatticeCoordinator, AnalysisResult


@dataclass
class PipelineConfig:
    """Configuration for connecting to your pipeline"""
    pipeline_path: str = "../ai_stock_agent_analysis.py"
    data_cache_class: str = "DataCache"
    analysis_function: str = "run_analysis"


class StockPipelineIntegration:
    """
    Integrates the Guilford Lattice with your existing stock analysis pipeline.
    
    Your existing pipeline structure:
    - ai_stock_agent_analysis.py: Core 8-agent pipeline
    - DataCache: Batch downloads all ticker data
    - Signal generation: if tepper_pass and magnet_pass and mshgfn_pass...
    
    This integration:
    1. Imports your existing functions
    2. Wraps them in the lattice protocol
    3. Adds memory, divergent thinking, and evaluation
    """
    
    def __init__(self, 
                 pipeline_path: str = None,
                 coordinator: LatticeCoordinator = None):
        """
        Args:
            pipeline_path: Path to ai_stock_agent_analysis.py
            coordinator: LatticeCoordinator instance
        """
        self.pipeline_path = pipeline_path
        self.coordinator = coordinator
        self.pipeline_module = None
        self._loaded = False
    
    def load_pipeline(self) -> bool:
        """
        Dynamically load your existing pipeline module.
        
        Returns True if successful.
        """
        if not self.pipeline_path:
            print("No pipeline path specified")
            return False
        
        try:
            path = Path(self.pipeline_path).resolve()
            
            if not path.exists():
                print(f"Pipeline not found: {path}")
                return False
            
            # Dynamic import
            spec = importlib.util.spec_from_file_location("stock_pipeline", path)
            module = importlib.util.module_from_spec(spec)
            sys.modules["stock_pipeline"] = module
            spec.loader.exec_module(module)
            
            self.pipeline_module = module
            self._loaded = True
            
            print(f"✓ Loaded pipeline from: {path}")
            return True
            
        except Exception as e:
            print(f"Failed to load pipeline: {e}")
            return False
    
    def run_existing_pipeline(self, 
                             ticker: str, 
                             scan_type: str = "growth") -> Dict[str, Any]:
        """
        Run your existing 8-agent pipeline.
        
        This calls your ai_stock_agent_analysis.py functions directly.
        """
        if not self._loaded:
            if not self.load_pipeline():
                return self._mock_pipeline_result(ticker, scan_type)
        
        try:
            # Try to use your existing analysis function
            if hasattr(self.pipeline_module, 'run_analysis'):
                result = self.pipeline_module.run_analysis(ticker, scan_type)
                return self._normalize_result(result)
            
            # Or try to run the agents manually
            if hasattr(self.pipeline_module, 'DataCache'):
                return self._run_agents_manually(ticker, scan_type)
            
        except Exception as e:
            print(f"Pipeline execution error: {e}")
        
        return self._mock_pipeline_result(ticker, scan_type)
    
    def _run_agents_manually(self, ticker: str, scan_type: str) -> Dict[str, Any]:
        """Run agents step by step if no unified function exists"""
        # This would be customized based on your actual code structure
        return self._mock_pipeline_result(ticker, scan_type)
    
    def _normalize_result(self, result: Any) -> Dict[str, Any]:
        """Normalize pipeline result to standard format"""
        if isinstance(result, dict):
            return {
                "ticker": result.get("ticker"),
                "signal": result.get("signal"),
                "agents": {
                    "alchemy_screener": {
                        "pass": result.get("alchemy_pass"),
                    },
                    "tepper_valuation": {
                        "pass": result.get("tepper_pass"),
                        "implied_growth": result.get("implied_growth"),
                    },
                    "coarse_grain": {
                        "sector": result.get("sector"),
                    },
                    "ricci_flow": {
                        "cluster": result.get("cluster"),
                    },
                    "magnet": {
                        "pass": result.get("magnet_pass"),
                        "cluster_return": result.get("cluster_return"),
                    },
                    "deltalag": {
                        "is_leader": result.get("is_leader"),
                        "stability_bonus": result.get("stability_bonus"),
                    },
                    "ms_hgfn": {
                        "pass": result.get("mshgfn_pass"),
                        "timeframes_aligned": result.get("timeframes_aligned"),
                    },
                    "dynamic_ml": {
                        "pass": result.get("ml_pass"),
                        "confidence": result.get("ml_confidence"),
                        "validated": result.get("ml_validated"),
                    },
                },
                "raw": result
            }
        return {"raw": result}
    
    def _mock_pipeline_result(self, ticker: str, scan_type: str) -> Dict[str, Any]:
        """Return mock result when pipeline unavailable"""
        return {
            "ticker": ticker,
            "scan_type": scan_type,
            "pipeline_available": False,
            "signal": None,
            "agents": {
                "alchemy_screener": {"pass": None},
                "tepper_valuation": {"pass": None, "implied_growth": None},
                "coarse_grain": {"sector": None},
                "ricci_flow": {"cluster": None},
                "magnet": {"pass": None, "cluster_return": None},
                "deltalag": {"is_leader": None, "stability_bonus": None},
                "ms_hgfn": {"pass": None, "timeframes_aligned": None},
                "dynamic_ml": {"pass": None, "confidence": None, "validated": None},
            }
        }


class LatticeWrapper:
    """
    High-level wrapper that adds lattice capabilities to your existing pipeline.
    
    Usage:
        from guilford_lattice.integration import LatticeWrapper
        from guilford_lattice import LatticeCoordinator
        
        # Your existing function
        from ai_stock_agent_analysis import run_analysis
        
        coordinator = LatticeCoordinator(ollama_model="your-32b-model")
        wrapper = LatticeWrapper(
            existing_pipeline=run_analysis,
            coordinator=coordinator
        )
        
        # Enhanced analysis
        result = wrapper.analyze("HIMS")
    """
    
    def __init__(self,
                 existing_pipeline: Callable = None,
                 coordinator: LatticeCoordinator = None,
                 ollama_model: str = "your-32b-model",
                 ollama_host: str = "http://localhost:11434"):
        """
        Args:
            existing_pipeline: Your existing analysis function
            coordinator: Pre-configured coordinator (optional)
            ollama_model: Ollama model name (if creating coordinator)
            ollama_host: Ollama host URL
        """
        self.existing_pipeline = existing_pipeline
        
        if coordinator:
            self.coordinator = coordinator
        else:
            self.coordinator = LatticeCoordinator(
                ollama_model=ollama_model,
                ollama_host=ollama_host,
                existing_pipeline=existing_pipeline
            )
    
    def analyze(self, 
               ticker: str, 
               scan_type: str = "growth",
               context: Dict[str, Any] = None) -> AnalysisResult:
        """
        Run enhanced analysis with lattice coordination.
        
        Args:
            ticker: Stock ticker
            scan_type: Type of scan
            context: Additional context
        
        Returns:
            AnalysisResult with signal, confidence, and enrichments
        """
        return self.coordinator.analyze_sync(ticker, scan_type, context)
    
    async def analyze_async(self,
                           ticker: str,
                           scan_type: str = "growth", 
                           context: Dict[str, Any] = None) -> AnalysisResult:
        """Async version of analyze"""
        return await self.coordinator.analyze(ticker, scan_type, context)
    
    def batch_analyze(self, 
                     tickers: list,
                     scan_type: str = "growth") -> Dict[str, AnalysisResult]:
        """
        Analyze multiple tickers.
        
        Args:
            tickers: List of ticker symbols
            scan_type: Type of scan
        
        Returns:
            Dict mapping ticker to AnalysisResult
        """
        results = {}
        for ticker in tickers:
            try:
                results[ticker] = self.analyze(ticker, scan_type)
            except Exception as e:
                print(f"Error analyzing {ticker}: {e}")
        return results
    
    def get_status(self) -> Dict[str, Any]:
        """Get status of the lattice system"""
        return self.coordinator.get_lattice_status()
    
    def visualize(self) -> str:
        """Get ASCII visualization of the lattice"""
        return self.coordinator.visualize_lattice()


def create_integration(
    pipeline_path: str = None,
    ollama_model: str = "your-32b-model",
    ollama_host: str = "http://localhost:11434"
) -> LatticeWrapper:
    """
    Factory function to create a fully configured integration.
    
    Args:
        pipeline_path: Path to your ai_stock_agent_analysis.py
        ollama_model: Your Ollama model name
        ollama_host: Ollama server URL
    
    Returns:
        Configured LatticeWrapper ready to use
    """
    # Create pipeline integration
    pipeline_integration = StockPipelineIntegration(pipeline_path=pipeline_path)
    
    # Try to load the pipeline
    if pipeline_path:
        pipeline_integration.load_pipeline()
    
    # Create coordinator
    coordinator = LatticeCoordinator(
        ollama_model=ollama_model,
        ollama_host=ollama_host,
        existing_pipeline=pipeline_integration.run_existing_pipeline if pipeline_path else None
    )
    
    # Create and return wrapper
    return LatticeWrapper(
        existing_pipeline=pipeline_integration.run_existing_pipeline if pipeline_path else None,
        coordinator=coordinator
    )
