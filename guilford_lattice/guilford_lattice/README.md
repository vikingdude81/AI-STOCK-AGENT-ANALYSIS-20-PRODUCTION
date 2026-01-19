# Guilford Lattice Framework for Autonomous Agent Management

A cognitive architecture based on J.P. Guilford's Structure of Intellect (SOI) model, 
designed to coordinate autonomous agents for stock research and analysis.

## Overview

This framework implements a 120-cell lattice (5 Operations × 6 Products × 4 Contents) 
that serves as a routing and coordination layer for your existing stock analysis agents.
Your 32B Ollama model acts as the "executive function" - classifying tasks, routing them
through the lattice, and synthesizing outputs.

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                      INCOMING QUERY                              │
│            "Analyze HIMS" / "Run growth scan"                   │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                   32B COORDINATOR (Ollama)                       │
│                                                                  │
│  • Task Classification → [Content, Operation, Product]          │
│  • Query Decomposition → Sub-tasks with cell assignments        │
│  • Execution Planning  → Agent sequence and parallelization     │
└─────────────────────────────────────────────────────────────────┘
                              │
              ┌───────────────┼───────────────┐
              ▼               ▼               ▼
┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
│  MEMORY SYSTEM  │ │  YOUR 8 AGENTS  │ │   DIVERGENT     │
│                 │ │                 │ │   MODULE        │
│ • Past analyses │ │ Alchemy →       │ │                 │
│ • Signal history│ │ Tepper →        │ │ • Bear cases    │
│ • Outcomes      │ │ Coarse →        │ │ • Scenarios     │
│ • Patterns      │ │ Ricci →         │ │ • Alternatives  │
│                 │ │ MaGNet →        │ │                 │
│ (ChromaDB)      │ │ DeltaLag →      │ │ (LLM generated) │
│                 │ │ MS-HGFN →       │ │                 │
│                 │ │ Dynamic ML      │ │                 │
└────────┬────────┘ └────────┬────────┘ └────────┬────────┘
         │                   │                   │
         └───────────────────┼───────────────────┘
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                   CONVERGENT SYNTHESIS                           │
│                                                                  │
│  Enhanced signal logic with memory and divergent context        │
└─────────────────────────────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                   EVALUATION & OUTPUT                            │
└─────────────────────────────────────────────────────────────────┘
```

## Installation

```bash
cd guilford_lattice
pip install -r requirements.txt
python -m memory.init_db
```

## Quick Start

```python
from guilford_lattice import LatticeCoordinator

coordinator = LatticeCoordinator(
    ollama_model="your-32b-model",
    ollama_host="http://localhost:11434"
)

result = coordinator.analyze("HIMS", scan_type="growth")
```

## Your 8 Agents Mapped to Lattice Cells

| Agent | Content | Operation | Product |
|-------|---------|-----------|---------|
| Alchemy Screener | Symbolic | Cognition | Classes |
| Tepper Valuation | Symbolic | Evaluation | Implications |
| Coarse Grain | Semantic | Cognition | Classes |
| Ricci Flow | Figural/Symbolic | Cognition | Relations |
| MaGNet | Behavioral | Cognition | Systems |
| DeltaLag | Behavioral | Cognition | Relations |
| MS-HGFN | Figural | Convergent | Systems |
| Dynamic ML | Symbolic | Evaluation | Implications |
