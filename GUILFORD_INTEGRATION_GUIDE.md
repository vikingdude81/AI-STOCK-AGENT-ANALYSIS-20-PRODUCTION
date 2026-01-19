# Guilford Lattice Integration Guide

## Overview

This guide explains how to use the Guilford Lattice Framework integrated with your AI Stock Agent Analysis system. The integration adds advanced cognitive coordination, memory management, and LLM-based synthesis using your local Ollama model.

## Table of Contents

1. [What is the Guilford Lattice?](#what-is-the-guilford-lattice)
2. [Prerequisites](#prerequisites)
3. [Quick Start](#quick-start)
4. [Configuration](#configuration)
5. [Usage Examples](#usage-examples)
6. [Advanced Features](#advanced-features)
7. [Troubleshooting](#troubleshooting)

---

## What is the Guilford Lattice?

The Guilford Lattice is a cognitive architecture based on J.P. Guilford's Structure of Intellect (SOI) model. It provides:

- **Cognitive Coordination**: Routes analysis tasks through a 120-cell lattice (5 Operations × 6 Products × 4 Contents)
- **Memory System**: Stores and retrieves past analyses and outcomes using ChromaDB and SQLite
- **Divergent Thinking**: Generates bear cases and alternative scenarios using your local LLM
- **Convergent Synthesis**: Combines outputs from your 8 agents with LLM-based reasoning
- **Contradiction Detection**: Identifies conflicts between different agents' conclusions

### Your 8 Agents Mapped to Lattice Cells

| Agent | Content | Operation | Product |
|-------|---------|-----------|---------|
| Alchemy Screener | Symbolic | Cognition | Classes |
| Tepper Valuation | Symbolic | Evaluation | Implications |
| Coarse Grain | Semantic | Cognition | Classes |
| Ricci Flow | Figural | Cognition | Relations |
| MaGNet | Behavioral | Cognition | Systems |
| DeltaLag | Behavioral | Cognition | Relations |
| MS-HGFN | Figural | Convergent | Systems |
| Dynamic ML | Symbolic | Evaluation | Implications |

---

## Prerequisites

### 1. Install Ollama

Download and install Ollama from [ollama.ai](https://ollama.ai)

```bash
# Download a model (choose one based on your hardware)
ollama pull llama3.2          # Lightweight (7B params)
ollama pull mistral           # Medium (7B params)
ollama pull qwen2.5:32b       # Large (32B params, recommended if you have GPU)

# Verify Ollama is running
ollama list
```

### 2. Install Python Dependencies

The Guilford Lattice dependencies have already been installed. To verify:

```bash
cd guilford_lattice/guilford_lattice
pip list | grep -E "(chromadb|ollama|pydantic|httpx)"
```

### 3. Initialize Memory System

The memory system database has been initialized. To verify:

```bash
ls -l guilford_lattice/guilford_lattice/data/
# You should see:
# - lattice_memory.db (SQLite database)
# - chroma/ (Vector database directory)
```

---

## Quick Start

### Step 1: Configure Your Ollama Model

Edit the configuration file to match your installed model:

```bash
# Open the config file
nano guilford_lattice/guilford_lattice/config/settings.yaml
```

Change the `model` field to your model name:

```yaml
ollama:
  model: "llama3.2"  # Change to your model name
  host: "http://localhost:11434"
```

### Step 2: Run Your First Analysis

```python
#!/usr/bin/env python3
from guilford_integration import StockAnalysisWithLattice

# Initialize (make sure Ollama is running!)
analyzer = StockAnalysisWithLattice(ollama_model="llama3.2")

# Analyze a stock
result = analyzer.analyze_stock("HIMS", scan_type="growth")

# Access enhanced fields
print(f"Signal: {result.signal}")
print(f"Confidence: {result.confidence:.1%}")
print(f"Bear Case: {result.bear_case}")
print(f"Memory Context: {result.memory_context}")
```

### Step 3: Run the Integration Test

```bash
python guilford_integration.py
```

This will:
- Initialize the lattice system
- Show system status
- Run example analyses on HIMS, CAVA, and DDOG
- Display enhanced analysis results

---

## Configuration

### Ollama Settings

Edit `guilford_lattice/guilford_lattice/config/settings.yaml`:

```yaml
ollama:
  model: "your-model-name"      # Your Ollama model
  host: "http://localhost:11434"  # Ollama server URL
  timeout: 120                    # Request timeout (seconds)
  temperature: 0.7                # LLM creativity (0.0-1.0)
```

### Memory Settings

```yaml
memory:
  db_path: "./data/lattice_memory.db"    # SQLite database
  vector_db_path: "./data/chroma"         # Vector embeddings
  embedding_model: "nomic-embed-text"     # Embedding model for ChromaDB
  retrieval_limit: 5                      # How many past analyses to retrieve
  similarity_threshold: 0.7               # Minimum similarity for relevance
```

### Agent Pipeline Settings

```yaml
agents:
  pipeline_path: "../../ai_stock_agent_analysis.py"  # Path to your pipeline
  agent_timeout: 60                                  # Agent execution timeout
```

---

## Usage Examples

### Example 1: Single Stock Analysis

```python
from guilford_integration import StockAnalysisWithLattice

# Initialize
analyzer = StockAnalysisWithLattice(ollama_model="llama3.2")

# Analyze
result = analyzer.analyze_stock("HIMS", scan_type="growth")

# Print results
print(result.summary())

# Access specific fields
print(f"\nSignal: {result.signal}")
print(f"Confidence: {result.confidence:.1%}")
print(f"Lattice Path: {' → '.join(result.lattice_path)}")

if result.bear_case:
    print(f"\nBear Case Analysis:")
    print(result.bear_case)

if result.contradictions:
    print(f"\n⚠ Contradictions Detected:")
    for contradiction in result.contradictions:
        print(f"  - {contradiction}")
```

### Example 2: Batch Analysis

```python
# Analyze multiple stocks
tickers = ["HIMS", "CAVA", "DDOG", "SNOW", "NET"]
results = analyzer.batch_analyze(tickers, scan_type="growth")

# Generate report
for ticker, result in results.items():
    print(f"\n{ticker}:")
    print(f"  Signal: {result.signal} ({result.confidence:.1%})")
    if result.bear_case:
        print(f"  Bear Case: {result.bear_case[:80]}...")
```

### Example 3: Store Trade Outcomes (for Learning)

```python
# After executing a trade based on analysis
analyzer.store_outcome(
    ticker="HIMS",
    analysis_id=result.task_id,  # From the original analysis
    return_pct=12.5,              # 12.5% return
    days_held=14,                 # Held for 14 days
    exit_reason="target_reached", # Why you exited
    success=True                  # Was it successful?
)

# The memory system will use this to improve future analyses
```

### Example 4: View System Status

```python
# Get lattice system status
status = analyzer.get_system_status()
print(f"Total Cells: {status['total_cells']}")
print(f"Active Agents: {status['active_agents']}")
print(f"Memory Statistics: {status['memory_stats']}")

# Visualize the lattice structure
print(analyzer.visualize_lattice())
```

---

## Advanced Features

### 1. Memory-Based Learning

The system learns from outcomes:

```python
from guilford_lattice.memory import LatticeMemory

memory = LatticeMemory()

# Retrieve context for a ticker
context = memory.retrieve_context("HIMS")
print(f"Similar past analyses: {len(context.similar_analyses)}")
print(f"Pattern reliability: {context.pattern_reliability:.1%}")
print(context.get_summary())

# Get statistics
stats = memory.get_statistics()
print(f"Total analyses stored: {stats['total_analyses']}")
print(f"Total outcomes tracked: {stats['total_outcomes']}")
```

### 2. Custom Prompts

Edit prompts in `guilford_lattice/guilford_lattice/prompts/` directory to customize:
- Bear case generation
- Alternative scenario synthesis
- Contradiction detection logic
- Signal synthesis reasoning

### 3. Async Batch Analysis (for better performance)

```python
import asyncio
from guilford_lattice import LatticeCoordinator

async def analyze_batch_async():
    coordinator = LatticeCoordinator(ollama_model="llama3.2")

    tickers = ["HIMS", "CAVA", "DDOG", "SNOW", "NET"]

    # Run all analyses concurrently
    tasks = [
        coordinator.analyze(ticker, "growth")
        for ticker in tickers
    ]

    results = await asyncio.gather(*tasks)

    for ticker, result in zip(tickers, results):
        print(f"{ticker}: {result.signal} ({result.confidence:.1%})")

# Run it
asyncio.run(analyze_batch_async())
```

### 4. Direct LLM Access

```python
from guilford_lattice.coordinator.coordinator import OllamaClient

# Create client
client = OllamaClient(model="llama3.2")

# Generate custom analysis
prompt = """
Analyze this stock data and provide insights:
- Ticker: HIMS
- Revenue Growth: 45%
- P/S Ratio: 8.5
- Market Cap: $2.1B

Provide bull and bear cases.
"""

response = client.generate_sync(prompt)
print(response)
```

---

## Troubleshooting

### Issue: "Error: Connection refused" when running analysis

**Cause**: Ollama server not running

**Solution**:
```bash
# Check if Ollama is running
curl http://localhost:11434/api/version

# If not, start it
ollama serve  # Run in a separate terminal
```

### Issue: "Model not found" error

**Cause**: Model not downloaded

**Solution**:
```bash
# List available models
ollama list

# Pull the model you want to use
ollama pull llama3.2
```

### Issue: Analysis is very slow

**Cause**: Large model or CPU inference

**Solutions**:
1. Use a smaller model: `ollama pull llama3.2` (7B params)
2. Lower the timeout in `settings.yaml`
3. Use GPU acceleration if available
4. Reduce batch size

### Issue: "Memory database not initialized"

**Solution**:
```bash
cd guilford_lattice/guilford_lattice
python -m memory.init_db
```

### Issue: Import errors for Guilford modules

**Cause**: Python path not set correctly

**Solution**:
```python
# Add this at the top of your script
import sys
from pathlib import Path
guilford_path = Path(__file__).parent / "guilford_lattice" / "guilford_lattice"
sys.path.insert(0, str(guilford_path))
```

---

## Performance Tips

1. **Model Selection**:
   - For fast prototyping: Use `llama3.2` (7B)
   - For best quality: Use `qwen2.5:32b` (requires 20GB+ RAM)
   - For balance: Use `mistral` or `mixtral`

2. **Batch Processing**:
   - Use async batch analysis for multiple stocks
   - Process in chunks of 5-10 stocks at a time

3. **Memory Management**:
   - Periodically clean old analyses from the database
   - Set appropriate `retrieval_limit` in config

4. **Caching**:
   - The system caches ticker data for 1 hour by default
   - Adjust `cache_timeout` in your main analysis config

---

## Next Steps

1. **Customize Prompts**: Edit files in `guilford_lattice/guilford_lattice/prompts/`
2. **Train the Memory**: Run analyses and store outcomes to build historical context
3. **Monitor Performance**: Track which lattice cells produce the best signals
4. **Integrate with Trading**: Use the enhanced signals in your actual trading workflow

---

## Additional Resources

- **Guilford Lattice README**: `guilford_lattice/guilford_lattice/README.md`
- **Quick Start Guide**: `guilford_lattice/guilford_lattice/QUICKSTART.md`
- **Example Scripts**: `guilford_lattice/guilford_lattice/examples.py`
- **Original Pipeline**: `ai_stock_agent_analysis.py`

---

## Support

For issues or questions:
1. Check the troubleshooting section above
2. Review the comprehensive error report in project documentation
3. Verify Ollama is running: `ollama list`
4. Check Python dependencies: `pip list | grep -E "(chromadb|ollama|pydantic)"`

---

**Last Updated**: January 2026
**Version**: 1.0.0
