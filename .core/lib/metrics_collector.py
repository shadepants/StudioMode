"""
Metrics Collector for Engineer Service Phase 3
==============================================
Tracks performance metrics for context gathering, generation, and refinement operations.
"""

import time
from typing import Dict, Any, Optional
from dataclasses import dataclass, field
from collections import defaultdict
import threading


@dataclass
class OperationMetrics:
    """Metrics for a single operation."""
    count: int = 0
    total_time_ms: float = 0.0
    success_count: int = 0
    failure_count: int = 0
    
    @property
    def avg_time_ms(self) -> float:
        """Calculate average operation time."""
        return self.total_time_ms / self.count if self.count > 0 else 0.0
    
    @property
    def success_rate(self) -> float:
        """Calculate success rate."""
        return self.success_count / self.count if self.count > 0 else 0.0


class MetricsCollector:
    """
    Thread-safe metrics collector for Engineer Service operations.
    
    Tracks:
    - Context gathering time and success rate
    - Code generation time and success rate
    - Refinement iterations and success rate
    - Overall task completion metrics
    """
    
    def __init__(self):
        self._metrics: Dict[str, OperationMetrics] = defaultdict(OperationMetrics)
        self._lock = threading.Lock()
    
    def record_operation(
        self,
        operation: str,
        duration_ms: float,
        success: bool = True
    ) -> None:
        """
        Record an operation with its duration and success status.
        
        Args:
            operation: Operation name (e.g., "context_gathering", "code_generation")
            duration_ms: Operation duration in milliseconds
            success: Whether the operation succeeded
        """
        with self._lock:
            metrics = self._metrics[operation]
            metrics.count += 1
            metrics.total_time_ms += duration_ms
            if success:
                metrics.success_count += 1
            else:
                metrics.failure_count += 1
    
    def record_refinement_iterations(self, iterations: int) -> None:
        """
        Record the number of refinement iterations for a task.
        
        Args:
            iterations: Number of refinement iterations
        """
        with self._lock:
            metrics = self._metrics["refinement_iterations"]
            metrics.count += 1
            metrics.total_time_ms += iterations  # Reuse total_time_ms to store iteration count
    
    def get_metrics(self) -> Dict[str, Any]:
        """
        Get all collected metrics as a dictionary.
        
        Returns:
            Dictionary with metrics for all operations
        """
        with self._lock:
            result = {}
            for operation, metrics in self._metrics.items():
                if operation == "refinement_iterations":
                    # Special handling for iteration count
                    result[operation] = {
                        "total_tasks": metrics.count,
                        "total_iterations": int(metrics.total_time_ms),
                        "avg_iterations": metrics.avg_time_ms
                    }
                else:
                    result[operation] = {
                        "count": metrics.count,
                        "avg_time_ms": round(metrics.avg_time_ms, 2),
                        "success_count": metrics.success_count,
                        "failure_count": metrics.failure_count,
                        "success_rate": round(metrics.success_rate, 3)
                    }
            return result
    
    def reset(self) -> None:
        """Reset all metrics."""
        with self._lock:
            self._metrics.clear()


# Global metrics collector instance
_metrics_collector = MetricsCollector()


def get_metrics_collector() -> MetricsCollector:
    """Get the global metrics collector instance."""
    return _metrics_collector
