"""
Tests for MetricsCollector
==========================
Tests metrics collection, aggregation, and thread safety.
"""

import pytest
import time
from unittest.mock import Mock, patch
from .core.lib.metrics_collector import MetricsCollector, get_metrics_collector


class TestMetricsCollector:
    """Test suite for MetricsCollector class."""
    
    def test_initialization(self):
        """Test MetricsCollector initializes with empty metrics."""
        collector = MetricsCollector()
        metrics = collector.get_metrics()
        assert metrics == {}
    
    def test_record_single_operation(self):
        """Test recording a single operation."""
        collector = MetricsCollector()
        collector.record_operation("test_op", 100.0, success=True)
        
        metrics = collector.get_metrics()
        assert "test_op" in metrics
        assert metrics["test_op"]["count"] == 1
        assert metrics["test_op"]["avg_time_ms"] == 100.0
        assert metrics["test_op"]["success_count"] == 1
        assert metrics["test_op"]["failure_count"] == 0
        assert metrics["test_op"]["success_rate"] == 1.0
    
    def test_record_multiple_operations(self):
        """Test recording multiple operations of the same type."""
        collector = MetricsCollector()
        collector.record_operation("test_op", 100.0, success=True)
        collector.record_operation("test_op", 200.0, success=True)
        collector.record_operation("test_op", 300.0, success=False)
        
        metrics = collector.get_metrics()
        assert metrics["test_op"]["count"] == 3
        assert metrics["test_op"]["avg_time_ms"] == 200.0  # (100 + 200 + 300) / 3
        assert metrics["test_op"]["success_count"] == 2
        assert metrics["test_op"]["failure_count"] == 1
        assert metrics["test_op"]["success_rate"] == pytest.approx(0.667, rel=0.01)
    
    def test_record_different_operations(self):
        """Test recording different operation types."""
        collector = MetricsCollector()
        collector.record_operation("context_gathering", 1000.0, success=True)
        collector.record_operation("code_generation", 2000.0, success=True)
        collector.record_operation("refinement", 3000.0, success=False)
        
        metrics = collector.get_metrics()
        assert len(metrics) == 3
        assert "context_gathering" in metrics
        assert "code_generation" in metrics
        assert "refinement" in metrics
    
    def test_record_refinement_iterations(self):
        """Test recording refinement iterations."""
        collector = MetricsCollector()
        collector.record_refinement_iterations(2)
        collector.record_refinement_iterations(3)
        collector.record_refinement_iterations(1)
        
        metrics = collector.get_metrics()
        assert "refinement_iterations" in metrics
        assert metrics["refinement_iterations"]["total_tasks"] == 3
        assert metrics["refinement_iterations"]["total_iterations"] == 6  # 2 + 3 + 1
        assert metrics["refinement_iterations"]["avg_iterations"] == 2.0
    
    def test_success_rate_calculation(self):
        """Test success rate calculation with various scenarios."""
        collector = MetricsCollector()
        
        # All success
        collector.record_operation("all_success", 100.0, success=True)
        collector.record_operation("all_success", 100.0, success=True)
        metrics = collector.get_metrics()
        assert metrics["all_success"]["success_rate"] == 1.0
        
        # All failure
        collector.record_operation("all_failure", 100.0, success=False)
        collector.record_operation("all_failure", 100.0, success=False)
        metrics = collector.get_metrics()
        assert metrics["all_failure"]["success_rate"] == 0.0
        
        # Mixed
        collector.record_operation("mixed", 100.0, success=True)
        collector.record_operation("mixed", 100.0, success=False)
        metrics = collector.get_metrics()
        assert metrics["mixed"]["success_rate"] == 0.5
    
    def test_reset_metrics(self):
        """Test resetting all metrics."""
        collector = MetricsCollector()
        collector.record_operation("test_op", 100.0, success=True)
        collector.record_refinement_iterations(2)
        
        assert len(collector.get_metrics()) > 0
        
        collector.reset()
        assert collector.get_metrics() == {}
    
    def test_get_metrics_returns_copy(self):
        """Test that get_metrics returns independent data."""
        collector = MetricsCollector()
        collector.record_operation("test_op", 100.0, success=True)
        
        metrics1 = collector.get_metrics()
        metrics2 = collector.get_metrics()
        
        # Modify one copy
        metrics1["test_op"]["count"] = 999
        
        # Other copy should be unchanged
        assert metrics2["test_op"]["count"] == 1
    
    def test_global_metrics_collector(self):
        """Test global metrics collector singleton."""
        collector1 = get_metrics_collector()
        collector2 = get_metrics_collector()
        
        # Should be the same instance
        assert collector1 is collector2
        
        # Recording on one should affect the other
        collector1.record_operation("test_op", 100.0, success=True)
        metrics = collector2.get_metrics()
        assert metrics["test_op"]["count"] == 1


class TestMetricsCollectorThreadSafety:
    """Test thread safety of MetricsCollector."""
    
    def test_concurrent_recording(self):
        """Test concurrent operation recording from multiple threads."""
        import threading
        
        collector = MetricsCollector()
        num_threads = 10
        operations_per_thread = 100
        
        def record_operations():
            for _ in range(operations_per_thread):
                collector.record_operation("concurrent_op", 100.0, success=True)
        
        threads = [threading.Thread(target=record_operations) for _ in range(num_threads)]
        
        for thread in threads:
            thread.start()
        
        for thread in threads:
            thread.join()
        
        metrics = collector.get_metrics()
        expected_count = num_threads * operations_per_thread
        assert metrics["concurrent_op"]["count"] == expected_count
        assert metrics["concurrent_op"]["success_count"] == expected_count
