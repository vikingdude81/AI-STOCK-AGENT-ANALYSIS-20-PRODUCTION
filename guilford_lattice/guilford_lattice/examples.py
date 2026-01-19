#!/usr/bin/env python3
"""
Example usage of the Guilford Lattice Framework.

This shows how to integrate the lattice with your existing stock analysis system.
"""

import asyncio
from pathlib import Path

# Add the package to path if running directly
import sys
sys.path.insert(0, str(Path(__file__).parent))

from guilford_lattice import LatticeCoordinator, GuilfordLattice
from guilford_lattice.integration import LatticeWrapper, create_integration


def example_basic_usage():
    """Basic usage without existing pipeline"""
    print("=" * 60)
    print("EXAMPLE 1: Basic Usage (without existing pipeline)")
    print("=" * 60)
    
    # Create coordinator with your Ollama model
    coordinator = LatticeCoordinator(
        ollama_model="your-32b-model",  # Replace with your model name
        ollama_host="http://localhost:11434"
    )
    
    # Run analysis
    print("\nAnalyzing HIMS...")
    result = coordinator.analyze_sync("HIMS", scan_type="growth")
    
    print(f"\nResult:")
    print(result.summary())
    
    return result


def example_with_pipeline():
    """Usage with your existing pipeline"""
    print("\n" + "=" * 60)
    print("EXAMPLE 2: With Existing Pipeline")
    print("=" * 60)
    
    # Create integration pointing to your pipeline
    wrapper = create_integration(
        pipeline_path="../ai_stock_agent_analysis.py",  # Your path
        ollama_model="your-32b-model",
        ollama_host="http://localhost:11434"
    )
    
    # Run enhanced analysis
    print("\nAnalyzing HIMS with lattice enhancement...")
    result = wrapper.analyze("HIMS", scan_type="growth")
    
    print(f"\nEnhanced Result:")
    print(f"Signal: {result.signal}")
    print(f"Confidence: {result.confidence:.1%}")
    print(f"Bear Case: {result.bear_case}")
    print(f"Memory Context: {result.memory_context}")
    
    if result.contradictions:
        print(f"⚠ Contradictions: {result.contradictions}")
    
    return result


def example_visualize_lattice():
    """Visualize the lattice structure"""
    print("\n" + "=" * 60)
    print("EXAMPLE 3: Visualize Lattice")
    print("=" * 60)
    
    lattice = GuilfordLattice()
    
    # Print statistics
    stats = lattice.get_lattice_statistics()
    print(f"\nLattice Statistics:")
    print(f"  Total cells: {stats['total_cells']}")
    print(f"  Cells with handlers: {stats['cells_with_handlers']}")
    print(f"  Coverage: {stats['coverage_percent']:.1f}%")
    
    # Print mapping of your agents
    print(f"\nYour 8 Agents Mapped:")
    for agent_name, mapping in lattice.agent_mappings.items():
        print(f"  {agent_name}: {mapping.primary_cell}")
    
    # Show one slice
    print("\n" + lattice.visualize_slice("cognition"))
    
    return lattice


def example_memory_system():
    """Demonstrate memory system"""
    print("\n" + "=" * 60)
    print("EXAMPLE 4: Memory System")
    print("=" * 60)
    
    from guilford_lattice.memory import LatticeMemory
    
    memory = LatticeMemory()
    
    # Store a mock analysis
    analysis_id = memory.store_analysis(
        ticker="HIMS",
        signal="BUY",
        confidence=0.75,
        cell_path=["cognition_symbolic_classes", "evaluation_symbolic_implications"],
        agent_results={
            "tepper_pass": True,
            "magnet_pass": True,
            "mshgfn_pass": True,
        },
        metadata={"scan_type": "growth"}
    )
    
    print(f"Stored analysis: {analysis_id}")
    
    # Store an outcome
    memory.store_outcome(
        analysis_id=analysis_id,
        return_pct=12.5,
        days_held=14,
        exit_reason="target_reached",
        success=True
    )
    
    print("Stored outcome")
    
    # Retrieve context
    context = memory.retrieve_context("HIMS")
    print(f"\nRetrieved context:")
    print(f"  Similar analyses: {len(context.similar_analyses)}")
    print(f"  Pattern reliability: {context.pattern_reliability}")
    print(f"  Summary: {context.get_summary()}")
    
    # Get statistics
    stats = memory.get_statistics()
    print(f"\nMemory Statistics:")
    print(f"  Total analyses: {stats['total_analyses']}")
    print(f"  Total outcomes: {stats['total_outcomes']}")
    
    return memory


def example_batch_analysis():
    """Batch analyze multiple tickers"""
    print("\n" + "=" * 60)
    print("EXAMPLE 5: Batch Analysis")
    print("=" * 60)
    
    wrapper = create_integration(
        ollama_model="your-32b-model"
    )
    
    tickers = ["HIMS", "CAVA", "DDOG"]
    
    print(f"\nAnalyzing {len(tickers)} tickers...")
    results = wrapper.batch_analyze(tickers, scan_type="growth")
    
    print("\nResults Summary:")
    print("-" * 40)
    for ticker, result in results.items():
        print(f"{ticker}: {result.signal} ({result.confidence:.1%})")
    
    return results


async def example_async_usage():
    """Async usage for better performance"""
    print("\n" + "=" * 60)
    print("EXAMPLE 6: Async Usage")
    print("=" * 60)
    
    coordinator = LatticeCoordinator(
        ollama_model="your-32b-model"
    )
    
    # Run multiple analyses concurrently
    tickers = ["HIMS", "CAVA", "DDOG"]
    
    print(f"\nAsync analyzing {len(tickers)} tickers...")
    
    tasks = [
        coordinator.analyze(ticker, "growth")
        for ticker in tickers
    ]
    
    results = await asyncio.gather(*tasks)
    
    print("\nResults:")
    for ticker, result in zip(tickers, results):
        print(f"  {ticker}: {result.signal} ({result.confidence:.1%})")
    
    return results


def main():
    """Run all examples"""
    print("GUILFORD LATTICE FRAMEWORK EXAMPLES")
    print("=" * 60)
    
    # Example 1: Basic
    try:
        example_basic_usage()
    except Exception as e:
        print(f"Example 1 skipped: {e}")
    
    # Example 2: With pipeline (will fail without actual pipeline)
    try:
        example_with_pipeline()
    except Exception as e:
        print(f"Example 2 skipped (no pipeline): {e}")
    
    # Example 3: Visualize (no LLM needed)
    example_visualize_lattice()
    
    # Example 4: Memory (no LLM needed)
    example_memory_system()
    
    # Example 5: Batch
    try:
        example_batch_analysis()
    except Exception as e:
        print(f"Example 5 skipped: {e}")
    
    # Example 6: Async
    try:
        asyncio.run(example_async_usage())
    except Exception as e:
        print(f"Example 6 skipped: {e}")
    
    print("\n" + "=" * 60)
    print("Examples complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()
