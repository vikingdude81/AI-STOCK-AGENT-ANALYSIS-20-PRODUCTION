"""
Lattice Memory System - Combines vector search with structured storage.

Provides context retrieval for the coordinator, tracking:
- Past analyses and their outcomes
- Signal history
- Pattern reliability
- Cell activation statistics
"""

import os
import sqlite3
import json
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

from .vector_store import VectorStore


@dataclass
class MemoryContext:
    """Context retrieved from memory for a given analysis"""
    ticker: str
    
    # Similar past analyses
    similar_analyses: List[Dict[str, Any]] = field(default_factory=list)
    
    # Outcomes of similar setups
    similar_outcomes: List[Dict[str, Any]] = field(default_factory=list)
    
    # Pattern reliability based on history
    pattern_reliability: Optional[float] = None
    
    # Historical summary
    historical_summary: str = ""
    
    # Cell-specific reliability
    cell_reliability: Dict[str, float] = field(default_factory=dict)
    
    # Market regime context
    regime_context: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "ticker": self.ticker,
            "similar_analyses_count": len(self.similar_analyses),
            "similar_outcomes_count": len(self.similar_outcomes),
            "pattern_reliability": self.pattern_reliability,
            "historical_summary": self.historical_summary,
            "cell_reliability": self.cell_reliability,
            "regime_context": self.regime_context
        }
    
    def get_summary(self) -> str:
        """Get a human-readable summary of the memory context"""
        parts = []
        
        if self.similar_analyses:
            parts.append(f"Found {len(self.similar_analyses)} similar past analyses for {self.ticker}")
        
        if self.pattern_reliability is not None:
            pct = self.pattern_reliability * 100
            parts.append(f"Historical pattern reliability: {pct:.1f}%")
        
        if self.historical_summary:
            parts.append(self.historical_summary)
        
        if self.regime_context:
            parts.append(f"Regime context: {self.regime_context}")
        
        return " | ".join(parts) if parts else "No historical context available"


class LatticeMemory:
    """
    Main memory system for the Guilford Lattice.
    
    Combines:
    - Vector store for semantic search (ChromaDB)
    - SQLite for structured data (signals, outcomes, statistics)
    """
    
    def __init__(self, 
                 db_path: str = "./data/lattice_memory.db",
                 vector_db_path: str = "./data/chroma",
                 ollama_host: str = "http://localhost:11434",
                 embedding_model: str = "nomic-embed-text"):
        """
        Initialize the memory system.
        
        Args:
            db_path: Path to SQLite database
            vector_db_path: Path to ChromaDB storage
            ollama_host: Ollama server URL
            embedding_model: Model for embeddings
        """
        self.db_path = db_path
        
        # Initialize vector store
        self.vector_store = VectorStore(
            persist_directory=vector_db_path,
            ollama_host=ollama_host,
            embedding_model=embedding_model
        )
        
        # Initialize SQLite
        self._init_database()
    
    def _init_database(self):
        """Initialize the SQLite database schema"""
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Analyses table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS analyses (
                id TEXT PRIMARY KEY,
                ticker TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                signal TEXT,
                confidence REAL,
                cell_path TEXT,
                agent_results TEXT,
                metadata TEXT
            )
        """)
        
        # Outcomes table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS outcomes (
                id TEXT PRIMARY KEY,
                analysis_id TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                return_pct REAL,
                days_held INTEGER,
                exit_reason TEXT,
                success INTEGER,
                metadata TEXT,
                FOREIGN KEY (analysis_id) REFERENCES analyses(id)
            )
        """)
        
        # Cell statistics table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS cell_stats (
                cell_id TEXT PRIMARY KEY,
                activation_count INTEGER DEFAULT 0,
                success_count INTEGER DEFAULT 0,
                total_return REAL DEFAULT 0,
                last_activated TEXT,
                metadata TEXT
            )
        """)
        
        # Signal history table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS signal_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL,
                signal TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                acted_on INTEGER DEFAULT 0,
                outcome_id TEXT,
                metadata TEXT
            )
        """)
        
        # Market regime table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS market_regimes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                regime TEXT NOT NULL,
                indicators TEXT,
                metadata TEXT
            )
        """)
        
        # Create indices
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_analyses_ticker ON analyses(ticker)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_analyses_signal ON analyses(signal)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_outcomes_analysis ON outcomes(analysis_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_signal_history_ticker ON signal_history(ticker)")
        
        conn.commit()
        conn.close()
    
    def store_analysis(self, 
                      ticker: str,
                      signal: str,
                      confidence: float,
                      cell_path: List[str],
                      agent_results: Dict[str, Any],
                      metadata: Dict[str, Any] = None) -> str:
        """
        Store an analysis result.
        
        Returns the analysis ID for future reference.
        """
        analysis_id = f"analysis_{ticker}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        timestamp = datetime.now().isoformat()
        
        # Store in SQLite
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO analyses (id, ticker, timestamp, signal, confidence, cell_path, agent_results, metadata)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            analysis_id,
            ticker,
            timestamp,
            signal,
            confidence,
            json.dumps(cell_path),
            json.dumps(agent_results),
            json.dumps(metadata or {})
        ))
        
        # Update cell statistics
        for cell_id in cell_path:
            cursor.execute("""
                INSERT INTO cell_stats (cell_id, activation_count, last_activated)
                VALUES (?, 1, ?)
                ON CONFLICT(cell_id) DO UPDATE SET
                    activation_count = activation_count + 1,
                    last_activated = ?
            """, (cell_id, timestamp, timestamp))
        
        # Add to signal history
        cursor.execute("""
            INSERT INTO signal_history (ticker, signal, timestamp, metadata)
            VALUES (?, ?, ?, ?)
        """, (ticker, signal, timestamp, json.dumps(metadata or {})))
        
        conn.commit()
        conn.close()
        
        # Store in vector DB for semantic search
        self.vector_store.add_analysis(ticker, agent_results, signal, cell_path)
        
        return analysis_id
    
    def store_outcome(self,
                     analysis_id: str,
                     return_pct: float,
                     days_held: int,
                     exit_reason: str,
                     success: bool,
                     metadata: Dict[str, Any] = None):
        """Store the outcome of a previous analysis"""
        outcome_id = f"outcome_{analysis_id}"
        timestamp = datetime.now().isoformat()
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Store outcome
        cursor.execute("""
            INSERT OR REPLACE INTO outcomes (id, analysis_id, timestamp, return_pct, days_held, exit_reason, success, metadata)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            outcome_id,
            analysis_id,
            timestamp,
            return_pct,
            days_held,
            exit_reason,
            1 if success else 0,
            json.dumps(metadata or {})
        ))
        
        # Update cell statistics with outcome
        cursor.execute("SELECT cell_path FROM analyses WHERE id = ?", (analysis_id,))
        row = cursor.fetchone()
        if row:
            cell_path = json.loads(row[0])
            for cell_id in cell_path:
                cursor.execute("""
                    UPDATE cell_stats SET
                        success_count = success_count + ?,
                        total_return = total_return + ?
                    WHERE cell_id = ?
                """, (1 if success else 0, return_pct, cell_id))
        
        # Update signal history
        cursor.execute("""
            UPDATE signal_history SET outcome_id = ?
            WHERE ticker = (SELECT ticker FROM analyses WHERE id = ?)
            AND timestamp = (SELECT timestamp FROM analyses WHERE id = ?)
        """, (outcome_id, analysis_id, analysis_id))
        
        conn.commit()
        conn.close()
        
        # Store in vector DB
        self.vector_store.add_outcome(analysis_id, {
            "return_pct": return_pct,
            "days_held": days_held,
            "exit_reason": exit_reason,
            "success": success
        })
    
    def retrieve_context(self, 
                        ticker: str,
                        current_setup: Dict[str, Any] = None,
                        cell_coords: List[str] = None) -> MemoryContext:
        """
        Retrieve relevant memory context for an analysis.
        
        Args:
            ticker: Stock ticker
            current_setup: Current analysis setup (for finding similar)
            cell_coords: Cells being activated (for reliability)
        
        Returns:
            MemoryContext with historical information
        """
        context = MemoryContext(ticker=ticker)
        
        # Get similar past analyses from vector store
        if current_setup:
            similar = self.vector_store.search_similar_setups(current_setup, n_results=5)
            context.similar_analyses = similar
        else:
            # Search by ticker
            similar = self.vector_store.search_by_ticker(ticker, n_results=5)
            context.similar_analyses = similar
        
        # Get outcomes for similar analyses
        for analysis in context.similar_analyses[:3]:
            analysis_id = analysis.get("id", "")
            if analysis_id.startswith("analysis_"):
                outcomes = self._get_outcomes_for_analysis(analysis_id)
                context.similar_outcomes.extend(outcomes)
        
        # Calculate pattern reliability
        if context.similar_outcomes:
            successes = sum(1 for o in context.similar_outcomes if o.get("success"))
            context.pattern_reliability = successes / len(context.similar_outcomes)
        
        # Get cell reliability
        if cell_coords:
            for cell_id in cell_coords:
                reliability = self._get_cell_reliability(cell_id)
                if reliability is not None:
                    context.cell_reliability[cell_id] = reliability
        
        # Build historical summary
        context.historical_summary = self._build_historical_summary(ticker, context)
        
        # Get market regime
        context.regime_context = self._get_current_regime()
        
        return context
    
    def _get_outcomes_for_analysis(self, analysis_id: str) -> List[Dict[str, Any]]:
        """Get outcomes linked to an analysis"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT return_pct, days_held, exit_reason, success, metadata
            FROM outcomes WHERE analysis_id = ?
        """, (analysis_id,))
        
        outcomes = []
        for row in cursor.fetchall():
            outcomes.append({
                "return_pct": row[0],
                "days_held": row[1],
                "exit_reason": row[2],
                "success": bool(row[3]),
                "metadata": json.loads(row[4]) if row[4] else {}
            })
        
        conn.close()
        return outcomes
    
    def _get_cell_reliability(self, cell_id: str) -> Optional[float]:
        """Get reliability score for a cell"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT activation_count, success_count
            FROM cell_stats WHERE cell_id = ?
        """, (cell_id,))
        
        row = cursor.fetchone()
        conn.close()
        
        if row and row[0] > 0:
            return row[1] / row[0]
        return None
    
    def _build_historical_summary(self, ticker: str, context: MemoryContext) -> str:
        """Build a human-readable historical summary"""
        parts = []
        
        # Recent signals for this ticker
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT signal, timestamp, outcome_id
            FROM signal_history
            WHERE ticker = ?
            ORDER BY timestamp DESC
            LIMIT 5
        """, (ticker,))
        
        signals = cursor.fetchall()
        conn.close()
        
        if signals:
            recent = signals[0]
            parts.append(f"Last signal for {ticker}: {recent[0]} on {recent[1][:10]}")
            
            if len(signals) > 1:
                parts.append(f"({len(signals)} signals in history)")
        
        # Outcome summary
        if context.similar_outcomes:
            avg_return = sum(o.get("return_pct", 0) for o in context.similar_outcomes) / len(context.similar_outcomes)
            parts.append(f"Similar setups avg return: {avg_return:.1f}%")
        
        return " | ".join(parts) if parts else ""
    
    def _get_current_regime(self) -> Optional[str]:
        """Get the current market regime"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT regime, timestamp FROM market_regimes
            ORDER BY timestamp DESC LIMIT 1
        """)
        
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return row[0]
        return None
    
    def set_market_regime(self, regime: str, indicators: Dict[str, Any] = None):
        """Set the current market regime"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO market_regimes (timestamp, regime, indicators)
            VALUES (?, ?, ?)
        """, (datetime.now().isoformat(), regime, json.dumps(indicators or {})))
        
        conn.commit()
        conn.close()
    
    def get_ticker_history(self, ticker: str, days: int = 90) -> Dict[str, Any]:
        """Get complete history for a ticker"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cutoff = (datetime.now() - timedelta(days=days)).isoformat()
        
        # Get analyses
        cursor.execute("""
            SELECT id, timestamp, signal, confidence, cell_path, agent_results
            FROM analyses
            WHERE ticker = ? AND timestamp > ?
            ORDER BY timestamp DESC
        """, (ticker, cutoff))
        
        analyses = []
        for row in cursor.fetchall():
            analyses.append({
                "id": row[0],
                "timestamp": row[1],
                "signal": row[2],
                "confidence": row[3],
                "cell_path": json.loads(row[4]) if row[4] else [],
                "agent_results": json.loads(row[5]) if row[5] else {}
            })
        
        # Get outcomes
        analysis_ids = [a["id"] for a in analyses]
        outcomes = {}
        if analysis_ids:
            placeholders = ",".join("?" * len(analysis_ids))
            cursor.execute(f"""
                SELECT analysis_id, return_pct, days_held, success
                FROM outcomes
                WHERE analysis_id IN ({placeholders})
            """, analysis_ids)
            
            for row in cursor.fetchall():
                outcomes[row[0]] = {
                    "return_pct": row[1],
                    "days_held": row[2],
                    "success": bool(row[3])
                }
        
        conn.close()
        
        # Calculate statistics
        total_signals = len(analyses)
        buy_signals = sum(1 for a in analyses if a["signal"] == "BUY")
        outcomes_tracked = len(outcomes)
        successes = sum(1 for o in outcomes.values() if o["success"])
        
        return {
            "ticker": ticker,
            "period_days": days,
            "total_signals": total_signals,
            "buy_signals": buy_signals,
            "outcomes_tracked": outcomes_tracked,
            "success_rate": successes / outcomes_tracked if outcomes_tracked else None,
            "analyses": analyses,
            "outcomes": outcomes
        }
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get overall memory statistics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        stats = {}
        
        # Total analyses
        cursor.execute("SELECT COUNT(*) FROM analyses")
        stats["total_analyses"] = cursor.fetchone()[0]
        
        # Total outcomes
        cursor.execute("SELECT COUNT(*) FROM outcomes")
        stats["total_outcomes"] = cursor.fetchone()[0]
        
        # Success rate
        cursor.execute("SELECT AVG(success) FROM outcomes")
        row = cursor.fetchone()
        stats["overall_success_rate"] = row[0] if row[0] else None
        
        # Average return
        cursor.execute("SELECT AVG(return_pct) FROM outcomes")
        row = cursor.fetchone()
        stats["average_return"] = row[0] if row[0] else None
        
        # Unique tickers
        cursor.execute("SELECT COUNT(DISTINCT ticker) FROM analyses")
        stats["unique_tickers"] = cursor.fetchone()[0]
        
        # Signal distribution
        cursor.execute("""
            SELECT signal, COUNT(*) FROM analyses
            GROUP BY signal
        """)
        stats["signal_distribution"] = dict(cursor.fetchall())
        
        # Most active cells
        cursor.execute("""
            SELECT cell_id, activation_count, success_count
            FROM cell_stats
            ORDER BY activation_count DESC
            LIMIT 10
        """)
        stats["most_active_cells"] = [
            {"cell_id": row[0], "activations": row[1], "successes": row[2]}
            for row in cursor.fetchall()
        ]
        
        conn.close()
        return stats
