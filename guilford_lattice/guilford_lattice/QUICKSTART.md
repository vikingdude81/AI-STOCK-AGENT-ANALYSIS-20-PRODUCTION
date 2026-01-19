# Guilford Lattice - Quick Start Guide

## 1. Setup

```bash
cd guilford_lattice
pip install -r requirements.txt
python -m memory.init_db
```

## 2. Configure Your Model

Edit `config/settings.yaml`:

```yaml
ollama:
  model: "your-32b-model"  # Change to your actual model name
  host: "http://localhost:11434"
```

## 3. Basic Usage

```python
from guilford_lattice import LatticeCoordinator

# Initialize with your model
coordinator = LatticeCoordinator(
    ollama_model="your-32b-model",
    ollama_host="http://localhost:11434"
)

# Analyze a stock
result = coordinator.analyze_sync("HIMS", scan_type="growth")

# Access results
print(f"Signal: {result.signal}")
print(f"Confidence: {result.confidence:.1%}")
print(f"Bear Case: {result.bear_case}")
print(f"Memory Context: {result.memory_context}")
```

## 4. Integrate with Your Existing Pipeline

```python
from guilford_lattice.integration import create_integration

# Point to your existing code
wrapper = create_integration(
    pipeline_path="../ai_stock_agent_analysis.py",
    ollama_model="your-32b-model"
)

# Now your analysis includes:
# - Memory of past analyses
# - Bear case generation
# - Alternative scenarios
# - Contradiction detection
result = wrapper.analyze("HIMS")
```

## 5. Visualize the Lattice

```python
from guilford_lattice import GuilfordLattice

lattice = GuilfordLattice()
print(lattice.visualize_full())

# See your agent mappings
for name, mapping in lattice.agent_mappings.items():
    print(f"{name}: {mapping.primary_cell}")
```

## 6. Use the Memory System

```python
from guilford_lattice.memory import LatticeMemory

memory = LatticeMemory()

# Retrieve context for analysis
context = memory.retrieve_context("HIMS")
print(context.get_summary())

# Store outcomes to improve future analyses
memory.store_outcome(
    analysis_id="analysis_HIMS_20240115",
    return_pct=12.5,
    days_held=14,
    exit_reason="target_reached",
    success=True
)
```

## Next Steps

1. **Connect your pipeline**: Update `pipeline_path` in integration
2. **Customize prompts**: Edit files in `prompts/` directory
3. **Train memory**: Run analyses and store outcomes
4. **Monitor reliability**: Check cell statistics over time

See `examples.py` for complete usage examples.
