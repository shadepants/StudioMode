"""
Performance monitoring utilities.

Provides tools for measuring and logging operation performance.
"""

import time
import logging
from contextlib import asynccontextmanager
from typing import Optional, Dict, List
from dataclasses import dataclass, field
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class PerformanceMetric:
    """
    Performance metric for a single operation.
    
    Attributes:
        operation: Name of the operation
        duration: Duration in seconds
        timestamp: When the operation occurred
        success: Whether the operation succeeded
        metadata: Additional metadata about the operation
    """
    operation: str
    duration: float
    timestamp: datetime = field(default_factory=datetime.now)
    success: bool = True
    metadata: Dict[str, any] = field(default_factory=dict)
    
    def __str__(self) -> str:
        """Format metric as string."""
        status = "✅" if self.success else "❌"
        return f"{status} {self.operation}: {self.duration:.3f}s"


class PerformanceMonitor:
    """
    Monitor and track performance metrics.
    
    This class collects performance metrics for operations and provides
    methods to analyze and report on performance.
    
    Example:
        ```python
        monitor = PerformanceMonitor()
        
        async with monitor.measure("load_context"):
            context = await provider.load_context()
        
        # Get statistics
        stats = monitor.get_stats("load_context")
        print(f"Average: {stats['avg']:.3f}s")
        ```
    """
    
    def __init__(self):
        """Initialize performance monitor."""
        self.metrics: List[PerformanceMetric] = []
    
    @asynccontextmanager
    async def measure(
        self,
        operation: str,
        metadata: Optional[Dict[str, any]] = None
    ):
        """
        Measure operation duration.
        
        This context manager measures the duration of an async operation
        and records the metric.
        
        Args:
            operation: Name of the operation being measured
            metadata: Optional metadata about the operation
        
        Yields:
            None
        
        Example:
            ```python
            async with monitor.measure("file_write", {"path": "test.py"}):
                await adapter.write_file("test.py", content)
            ```
        """
        start = time.time()
        success = True
        
        try:
            yield
        except Exception as e:
            success = False
            logger.error(f"Operation {operation} failed: {e}")
            raise
        finally:
            duration = time.time() - start
            
            metric = PerformanceMetric(
                operation=operation,
                duration=duration,
                success=success,
                metadata=metadata or {}
            )
            
            self.metrics.append(metric)
            
            # Log metric
            if success:
                logger.info(f"{operation} took {duration:.3f}s")
            else:
                logger.warning(f"{operation} failed after {duration:.3f}s")
    
    def get_metrics(
        self,
        operation: Optional[str] = None,
        success_only: bool = False
    ) -> List[PerformanceMetric]:
        """
        Get metrics, optionally filtered.
        
        Args:
            operation: Filter by operation name (optional)
            success_only: Only return successful operations (default: False)
        
        Returns:
            List of matching metrics
        """
        metrics = self.metrics
        
        if operation:
            metrics = [m for m in metrics if m.operation == operation]
        
        if success_only:
            metrics = [m for m in metrics if m.success]
        
        return metrics
    
    def get_stats(self, operation: str) -> Dict[str, float]:
        """
        Get statistics for an operation.
        
        Args:
            operation: Operation name
        
        Returns:
            Dictionary with statistics (count, total, avg, min, max)
        """
        metrics = self.get_metrics(operation, success_only=True)
        
        if not metrics:
            return {
                "count": 0,
                "total": 0.0,
                "avg": 0.0,
                "min": 0.0,
                "max": 0.0
            }
        
        durations = [m.duration for m in metrics]
        
        return {
            "count": len(durations),
            "total": sum(durations),
            "avg": sum(durations) / len(durations),
            "min": min(durations),
            "max": max(durations)
        }
    
    def get_summary(self) -> Dict[str, Dict[str, float]]:
        """
        Get summary statistics for all operations.
        
        Returns:
            Dictionary mapping operation names to their statistics
        """
        operations = set(m.operation for m in self.metrics)
        return {op: self.get_stats(op) for op in operations}
    
    def print_summary(self):
        """Print performance summary to console."""
        summary = self.get_summary()
        
        if not summary:
            print("No metrics recorded")
            return
        
        print("\n" + "=" * 70)
        print("PERFORMANCE SUMMARY")
        print("=" * 70)
        
        for operation, stats in sorted(summary.items()):
            print(f"\n{operation}:")
            print(f"  Count:   {stats['count']}")
            print(f"  Total:   {stats['total']:.3f}s")
            print(f"  Average: {stats['avg']:.3f}s")
            print(f"  Min:     {stats['min']:.3f}s")
            print(f"  Max:     {stats['max']:.3f}s")
        
        print("\n" + "=" * 70)
    
    def clear(self):
        """Clear all recorded metrics."""
        self.metrics.clear()


# Global performance monitor instance
_global_monitor = PerformanceMonitor()


@asynccontextmanager
async def measure_time(
    operation: str,
    metadata: Optional[Dict[str, any]] = None,
    log_level: int = logging.INFO
):
    """
    Simple context manager to measure and log operation time.
    
    This is a simpler alternative to PerformanceMonitor for one-off
    measurements that don't need to be tracked.
    
    Args:
        operation: Name of the operation
        metadata: Optional metadata
        log_level: Logging level (default: INFO)
    
    Yields:
        None
    
    Example:
        ```python
        async with measure_time("load_context"):
            context = await provider.load_context()
        # Logs: "load_context took 0.123s"
        ```
    """
    start = time.time()
    
    try:
        yield
    finally:
        duration = time.time() - start
        
        message = f"{operation} took {duration:.3f}s"
        if metadata:
            message += f" ({metadata})"
        
        logger.log(log_level, message)


def get_global_monitor() -> PerformanceMonitor:
    """
    Get the global performance monitor instance.
    
    Returns:
        Global PerformanceMonitor instance
    
    Example:
        ```python
        monitor = get_global_monitor()
        
        async with monitor.measure("operation"):
            await do_work()
        
        monitor.print_summary()
        ```
    """
    return _global_monitor


class PerformanceThresholds:
    """
    Define performance thresholds for operations.
    
    This class allows defining expected performance thresholds and
    checking if operations meet those thresholds.
    
    Example:
        ```python
        thresholds = PerformanceThresholds()
        thresholds.set("load_context", warning=1.0, error=5.0)
        
        # Check if operation met threshold
        duration = 2.5
        status = thresholds.check("load_context", duration)
        # Returns: "warning" (exceeded warning threshold)
        ```
    """
    
    def __init__(self):
        """Initialize performance thresholds."""
        self.thresholds: Dict[str, Dict[str, float]] = {}
    
    def set(
        self,
        operation: str,
        warning: float,
        error: float
    ):
        """
        Set thresholds for an operation.
        
        Args:
            operation: Operation name
            warning: Warning threshold in seconds
            error: Error threshold in seconds
        """
        self.thresholds[operation] = {
            "warning": warning,
            "error": error
        }
    
    def check(self, operation: str, duration: float) -> str:
        """
        Check if duration meets thresholds.
        
        Args:
            operation: Operation name
            duration: Duration in seconds
        
        Returns:
            Status: "ok", "warning", or "error"
        """
        if operation not in self.thresholds:
            return "ok"
        
        thresholds = self.thresholds[operation]
        
        if duration >= thresholds["error"]:
            return "error"
        elif duration >= thresholds["warning"]:
            return "warning"
        else:
            return "ok"
    
    def log_if_exceeded(
        self,
        operation: str,
        duration: float
    ):
        """
        Log if duration exceeds thresholds.
        
        Args:
            operation: Operation name
            duration: Duration in seconds
        """
        status = self.check(operation, duration)
        
        if status == "error":
            logger.error(
                f"{operation} took {duration:.3f}s "
                f"(exceeds error threshold of {self.thresholds[operation]['error']}s)"
            )
        elif status == "warning":
            logger.warning(
                f"{operation} took {duration:.3f}s "
                f"(exceeds warning threshold of {self.thresholds[operation]['warning']}s)"
            )


# Default thresholds for common operations
DEFAULT_THRESHOLDS = PerformanceThresholds()
DEFAULT_THRESHOLDS.set("load_context", warning=1.0, error=5.0)
DEFAULT_THRESHOLDS.set("write_file", warning=0.5, error=2.0)
DEFAULT_THRESHOLDS.set("read_file", warning=0.5, error=2.0)
DEFAULT_THRESHOLDS.set("execute_command", warning=5.0, error=30.0)
DEFAULT_THRESHOLDS.set("generate_code", warning=30.0, error=120.0)
