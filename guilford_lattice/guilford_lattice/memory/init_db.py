"""
Database initialization script for the Guilford Lattice memory system.

Run this to set up the database:
    python -m memory.init_db
"""

import os
import sys
from pathlib import Path

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from memory.memory_system import LatticeMemory


def init_database(db_path: str = "./data/lattice_memory.db",
                  vector_db_path: str = "./data/chroma"):
    """Initialize the database with default schema"""
    
    print("Initializing Guilford Lattice memory system...")
    
    # Create data directory
    os.makedirs("./data", exist_ok=True)
    
    # Initialize memory system (this creates all tables)
    memory = LatticeMemory(
        db_path=db_path,
        vector_db_path=vector_db_path
    )
    
    print(f"[OK] SQLite database created at: {db_path}")
    print(f"[OK] Vector database created at: {vector_db_path}")

    # Verify tables
    import sqlite3
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [row[0] for row in cursor.fetchall()]

    print(f"[OK] Tables created: {', '.join(tables)}")
    
    conn.close()
    
    print("\nMemory system initialized successfully!")
    print("You can now use the LatticeMemory class to store and retrieve data.")


if __name__ == "__main__":
    init_database()
