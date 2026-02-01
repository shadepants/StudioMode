"""
Trend storage for historical complexity data.

This module provides SQLite-based storage for tracking complexity metrics over time.
"""

import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional, Dict, Any
from contextlib import contextmanager

from ..models.complexity import FunctionComplexity


class TrendDataPoint:
    """Single point in complexity trend."""
    
    def __init__(
        self,
        timestamp: datetime,
        cyclomatic_complexity: int,
        cognitive_complexity: int,
        commit_hash: Optional[str] = None
    ):
        self.timestamp = timestamp
        self.cyclomatic_complexity = cyclomatic_complexity
        self.cognitive_complexity = cognitive_complexity
        self.commit_hash = commit_hash
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'timestamp': self.timestamp.isoformat(),
            'cyclomatic_complexity': self.cyclomatic_complexity,
            'cognitive_complexity': self.cognitive_complexity,
            'commit_hash': self.commit_hash
        }


class TrendStorage:
    """
    SQLite-based storage for complexity trend data.
    
    Stores historical complexity metrics for functions to enable trend analysis.
    """
    
    def __init__(self, db_path: str = ".complexity_trends.db"):
        """
        Initialize trend storage.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = Path(db_path)
        self._init_database()
    
    def _init_database(self):
        """Initialize database schema."""
        with self._get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS complexity_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    file_path TEXT NOT NULL,
                    function_name TEXT NOT NULL,
                    timestamp DATETIME NOT NULL,
                    cyclomatic_complexity INTEGER NOT NULL,
                    cognitive_complexity INTEGER NOT NULL,
                    commit_hash TEXT,
                    UNIQUE(file_path, function_name, timestamp)
                )
            """)
            
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_file_function 
                ON complexity_history(file_path, function_name)
            """)
            
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_timestamp 
                ON complexity_history(timestamp)
            """)
            
            conn.commit()
    
    @contextmanager
    def _get_connection(self):
        """Get database connection context manager."""
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()
    
    def store_analysis(
        self,
        file_path: str,
        functions: List[FunctionComplexity],
        commit_hash: Optional[str] = None,
        timestamp: Optional[datetime] = None
    ):
        """
        Store complexity analysis results.
        
        Args:
            file_path: Path to analyzed file
            functions: List of function complexity results
            commit_hash: Optional git commit hash
            timestamp: Optional timestamp (defaults to now)
        """
        if timestamp is None:
            timestamp = datetime.now()
        
        with self._get_connection() as conn:
            for func in functions:
                try:
                    conn.execute("""
                        INSERT INTO complexity_history 
                        (file_path, function_name, timestamp, cyclomatic_complexity, 
                         cognitive_complexity, commit_hash)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (
                        file_path,
                        func.name,
                        timestamp.isoformat(),
                        func.cyclomatic_complexity,
                        func.cognitive_complexity,
                        commit_hash
                    ))
                except sqlite3.IntegrityError:
                    # Duplicate entry - skip
                    pass
            
            conn.commit()
    
    def get_history(
        self,
        file_path: str,
        function_name: Optional[str] = None,
        days: int = 30
    ) -> List[TrendDataPoint]:
        """
        Retrieve historical complexity data.
        
        Args:
            file_path: Path to file
            function_name: Optional specific function name
            days: Number of days to retrieve (default 30)
        
        Returns:
            List of trend data points
        """
        cutoff_date = datetime.now() - timedelta(days=days)
        
        with self._get_connection() as conn:
            if function_name:
                cursor = conn.execute("""
                    SELECT timestamp, cyclomatic_complexity, cognitive_complexity, commit_hash
                    FROM complexity_history
                    WHERE file_path = ? AND function_name = ? AND timestamp >= ?
                    ORDER BY timestamp ASC
                """, (file_path, function_name, cutoff_date.isoformat()))
            else:
                cursor = conn.execute("""
                    SELECT timestamp, cyclomatic_complexity, cognitive_complexity, 
                           commit_hash, function_name
                    FROM complexity_history
                    WHERE file_path = ? AND timestamp >= ?
                    ORDER BY timestamp ASC
                """, (file_path, cutoff_date.isoformat()))
            
            results = []
            for row in cursor:
                results.append(TrendDataPoint(
                    timestamp=datetime.fromisoformat(row['timestamp']),
                    cyclomatic_complexity=row['cyclomatic_complexity'],
                    cognitive_complexity=row['cognitive_complexity'],
                    commit_hash=row['commit_hash']
                ))
            
            return results
    
    def get_all_functions(self, file_path: str) -> List[str]:
        """
        Get all function names tracked for a file.
        
        Args:
            file_path: Path to file
        
        Returns:
            List of function names
        """
        with self._get_connection() as conn:
            cursor = conn.execute("""
                SELECT DISTINCT function_name
                FROM complexity_history
                WHERE file_path = ?
                ORDER BY function_name
            """, (file_path,))
            
            return [row['function_name'] for row in cursor]
    
    def get_latest_analysis(
        self,
        file_path: str,
        function_name: Optional[str] = None
    ) -> Optional[TrendDataPoint]:
        """
        Get the most recent analysis for a file/function.
        
        Args:
            file_path: Path to file
            function_name: Optional specific function name
        
        Returns:
            Latest trend data point or None
        """
        with self._get_connection() as conn:
            if function_name:
                cursor = conn.execute("""
                    SELECT timestamp, cyclomatic_complexity, cognitive_complexity, commit_hash
                    FROM complexity_history
                    WHERE file_path = ? AND function_name = ?
                    ORDER BY timestamp DESC
                    LIMIT 1
                """, (file_path, function_name))
            else:
                cursor = conn.execute("""
                    SELECT timestamp, cyclomatic_complexity, cognitive_complexity, commit_hash
                    FROM complexity_history
                    WHERE file_path = ?
                    ORDER BY timestamp DESC
                    LIMIT 1
                """, (file_path,))
            
            row = cursor.fetchone()
            if row:
                return TrendDataPoint(
                    timestamp=datetime.fromisoformat(row['timestamp']),
                    cyclomatic_complexity=row['cyclomatic_complexity'],
                    cognitive_complexity=row['cognitive_complexity'],
                    commit_hash=row['commit_hash']
                )
            
            return None
    
    def clear_history(self, file_path: Optional[str] = None):
        """
        Clear historical data.
        
        Args:
            file_path: Optional file path to clear (clears all if None)
        """
        with self._get_connection() as conn:
            if file_path:
                conn.execute("""
                    DELETE FROM complexity_history
                    WHERE file_path = ?
                """, (file_path,))
            else:
                conn.execute("DELETE FROM complexity_history")
            
            conn.commit()
