"""
Vector Store - ChromaDB integration for semantic memory.

Stores embeddings of past analyses, signals, and outcomes for
semantic retrieval.
"""

import os
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime
import json


@dataclass
class VectorDocument:
    """A document stored in the vector database"""
    id: str
    content: str
    metadata: Dict[str, Any]
    embedding: Optional[List[float]] = None


class InMemoryCollection:
    """Fallback in-memory collection when ChromaDB is not available"""
    
    def __init__(self):
        self.documents = {}
    
    def add(self, doc_id: str, content: str, metadata: Dict[str, Any], 
            embedding: List[float] = None):
        self.documents[doc_id] = {
            "id": doc_id,
            "content": content,
            "metadata": metadata,
            "embedding": embedding
        }
    
    def query(self, query: str, n_results: int, 
              query_embedding: List[float] = None) -> List[Dict[str, Any]]:
        """Simple keyword-based search fallback"""
        query_lower = query.lower()
        results = []
        
        for doc_id, doc in self.documents.items():
            content_lower = doc["content"].lower()
            # Simple relevance score based on keyword overlap
            score = sum(1 for word in query_lower.split() if word in content_lower)
            if score > 0:
                results.append({
                    "id": doc_id,
                    "content": doc["content"],
                    "metadata": doc["metadata"],
                    "distance": 1.0 / (score + 1)  # Lower is better
                })
        
        # Sort by score (lower distance = better)
        results.sort(key=lambda x: x["distance"])
        return results[:n_results]


class VectorStore:
    """
    Vector store using ChromaDB for semantic search.
    
    Stores:
    - Analysis results
    - Signal history
    - Outcomes
    - Pattern descriptions
    """
    
    def __init__(self, persist_directory: str = "./data/chroma",
                 collection_name: str = "lattice_memory",
                 embedding_model: str = "nomic-embed-text",
                 ollama_host: str = "http://localhost:11434"):
        """
        Initialize the vector store.
        
        Args:
            persist_directory: Where to store the ChromaDB data
            collection_name: Name of the collection
            embedding_model: Ollama model for embeddings
            ollama_host: Ollama server URL
        """
        self.persist_directory = persist_directory
        self.collection_name = collection_name
        self.embedding_model = embedding_model
        self.ollama_host = ollama_host
        
        self._client = None
        self._collection = None
        self._ollama = None
    
    def _ensure_initialized(self):
        """Lazy initialization of ChromaDB"""
        if self._client is None:
            try:
                import chromadb
                from chromadb.config import Settings
                
                os.makedirs(self.persist_directory, exist_ok=True)
                
                self._client = chromadb.PersistentClient(
                    path=self.persist_directory,
                    settings=Settings(anonymized_telemetry=False)
                )
                
                self._collection = self._client.get_or_create_collection(
                    name=self.collection_name,
                    metadata={"description": "Guilford Lattice memory store"}
                )
            except ImportError:
                print("ChromaDB not installed. Using in-memory fallback.")
                self._client = "fallback"
                self._collection = InMemoryCollection()
    
    def _get_embedding(self, text: str) -> List[float]:
        """Get embedding from Ollama"""
        try:
            import httpx
            
            response = httpx.post(
                f"{self.ollama_host}/api/embeddings",
                json={
                    "model": self.embedding_model,
                    "prompt": text
                },
                timeout=30.0
            )
            
            if response.status_code == 200:
                return response.json().get("embedding", [])
        except Exception as e:
            print(f"Embedding error: {e}")
        
        return []
    
    def add_document(self, doc_id: str, content: str, metadata: Dict[str, Any] = None):
        """Add a document to the store"""
        self._ensure_initialized()
        
        metadata = metadata or {}
        metadata["timestamp"] = datetime.now().isoformat()
        
        embedding = self._get_embedding(content)
        
        if isinstance(self._collection, InMemoryCollection):
            self._collection.add(doc_id, content, metadata, embedding)
        else:
            self._collection.add(
                ids=[doc_id],
                documents=[content],
                metadatas=[metadata],
                embeddings=[embedding] if embedding else None
            )
    
    def add_analysis(self, ticker: str, analysis_data: Dict[str, Any],
                    signal: str, cell_path: List[str]):
        """Add a stock analysis result"""
        doc_id = f"analysis_{ticker}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        content = f"""
        Stock Analysis: {ticker}
        Signal: {signal}
        Cell Path: {', '.join(cell_path)}
        
        Tepper Pass: {analysis_data.get('tepper_pass', 'N/A')}
        MaGNet Pass: {analysis_data.get('magnet_pass', 'N/A')}
        MS-HGFN Pass: {analysis_data.get('mshgfn_pass', 'N/A')}
        
        Implied Growth: {analysis_data.get('implied_growth', 'N/A')}
        Cluster Return: {analysis_data.get('cluster_return', 'N/A')}
        Timeframes Aligned: {analysis_data.get('timeframes_aligned', 'N/A')}
        ML Confidence: {analysis_data.get('ml_confidence', 'N/A')}
        """
        
        metadata = {
            "type": "analysis",
            "ticker": ticker,
            "signal": signal,
            "cell_path": json.dumps(cell_path),
            **{k: str(v) for k, v in analysis_data.items() if isinstance(v, (str, int, float, bool))}
        }
        
        self.add_document(doc_id, content, metadata)
        return doc_id
    
    def add_outcome(self, analysis_id: str, outcome: Dict[str, Any]):
        """Add the outcome of a previous analysis"""
        doc_id = f"outcome_{analysis_id}"
        
        content = f"""
        Outcome for Analysis: {analysis_id}
        Return: {outcome.get('return_pct', 'N/A')}%
        Days Held: {outcome.get('days_held', 'N/A')}
        Exit Reason: {outcome.get('exit_reason', 'N/A')}
        Success: {outcome.get('success', 'N/A')}
        """
        
        metadata = {
            "type": "outcome",
            "analysis_id": analysis_id,
            **{k: str(v) for k, v in outcome.items() if isinstance(v, (str, int, float, bool))}
        }
        
        self.add_document(doc_id, content, metadata)
    
    def search(self, query: str, n_results: int = 5,
              filter_metadata: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """Search for similar documents."""
        self._ensure_initialized()
        
        query_embedding = self._get_embedding(query)
        
        if isinstance(self._collection, InMemoryCollection):
            return self._collection.query(query, n_results, query_embedding)
        
        query_params = {
            "query_texts": [query],
            "n_results": n_results,
        }
        
        if query_embedding:
            query_params["query_embeddings"] = [query_embedding]
            del query_params["query_texts"]
        
        if filter_metadata:
            query_params["where"] = filter_metadata
        
        results = self._collection.query(**query_params)
        
        documents = []
        if results and results.get("ids"):
            for i, doc_id in enumerate(results["ids"][0]):
                documents.append({
                    "id": doc_id,
                    "content": results["documents"][0][i] if results.get("documents") else "",
                    "metadata": results["metadatas"][0][i] if results.get("metadatas") else {},
                    "distance": results["distances"][0][i] if results.get("distances") else 0,
                })
        
        return documents
    
    def search_by_ticker(self, ticker: str, n_results: int = 5) -> List[Dict[str, Any]]:
        """Search for analyses of a specific ticker"""
        return self.search(
            query=f"Analysis of {ticker}",
            n_results=n_results,
            filter_metadata={"ticker": ticker}
        )
    
    def search_by_signal(self, signal: str, n_results: int = 10) -> List[Dict[str, Any]]:
        """Search for analyses with a specific signal"""
        return self.search(
            query=f"Stock analysis with {signal} signal",
            n_results=n_results,
            filter_metadata={"signal": signal}
        )
    
    def search_similar_setups(self, analysis_data: Dict[str, Any],
                             n_results: int = 5) -> List[Dict[str, Any]]:
        """Find historically similar analysis setups"""
        query = f"""
        Stock setup with:
        Tepper: {analysis_data.get('tepper_pass', 'unknown')}
        MaGNet: {analysis_data.get('magnet_pass', 'unknown')}
        MS-HGFN: {analysis_data.get('mshgfn_pass', 'unknown')}
        Implied Growth: {analysis_data.get('implied_growth', 'unknown')}
        """
        
        return self.search(query, n_results, filter_metadata={"type": "analysis"})
    
    def get_outcome_statistics(self, filter_criteria: Dict[str, Any] = None) -> Dict[str, Any]:
        """Get aggregate statistics on outcomes"""
        outcomes = self.search(
            query="outcome success return",
            n_results=100,
            filter_metadata={"type": "outcome"} if not filter_criteria else {
                "type": "outcome",
                **filter_criteria
            }
        )
        
        if not outcomes:
            return {
                "total_outcomes": 0,
                "success_rate": None,
                "avg_return": None,
                "avg_days_held": None
            }
        
        successes = 0
        total_return = 0.0
        total_days = 0
        valid_returns = 0
        valid_days = 0
        
        for outcome in outcomes:
            meta = outcome.get("metadata", {})
            
            if meta.get("success") == "True":
                successes += 1
            
            try:
                ret = float(meta.get("return_pct", 0))
                total_return += ret
                valid_returns += 1
            except (ValueError, TypeError):
                pass
            
            try:
                days = int(meta.get("days_held", 0))
                total_days += days
                valid_days += 1
            except (ValueError, TypeError):
                pass
        
        return {
            "total_outcomes": len(outcomes),
            "success_rate": successes / len(outcomes) if outcomes else None,
            "avg_return": total_return / valid_returns if valid_returns else None,
            "avg_days_held": total_days / valid_days if valid_days else None
        }
    
    def get_cell_reliability(self, cell_id: str) -> Dict[str, Any]:
        """Get reliability statistics for a specific lattice cell"""
        # Search for analyses that used this cell
        results = self.search(
            query=f"cell path {cell_id}",
            n_results=50
        )
        
        # Find corresponding outcomes
        analysis_ids = [r["id"] for r in results if r.get("metadata", {}).get("type") == "analysis"]
        
        outcomes_found = 0
        successes = 0
        
        for analysis_id in analysis_ids:
            outcome_results = self.search(
                query=f"outcome {analysis_id}",
                n_results=1,
                filter_metadata={"analysis_id": analysis_id}
            )
            
            if outcome_results:
                outcomes_found += 1
                if outcome_results[0].get("metadata", {}).get("success") == "True":
                    successes += 1
        
        return {
            "cell_id": cell_id,
            "total_activations": len(analysis_ids),
            "outcomes_tracked": outcomes_found,
            "success_rate": successes / outcomes_found if outcomes_found else None
        }
