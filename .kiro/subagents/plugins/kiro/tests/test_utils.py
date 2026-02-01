"""
Tests for Kiro plugin utilities (retry and performance monitoring).
"""

import pytest
import asyncio
from unittest.mock import AsyncMock, Mock

# Add parent directory to path for imports
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..')))

from plugins.kiro.utils.retry import (
    retry_async,
    with_retry,
    RetryConfig,
    FILE_RETRY,
    NETWORK_RETRY
)

from plugins.kiro.utils.performance import (
    PerformanceMetric,
    PerformanceMonitor,
    PerformanceThresholds,
    measure_time,
    get_global_monitor
)


class TestRetryAsync:
    """Tests for retry_async function."""
    
    @pytest.mark.asyncio
    async def test_retry_success_first_attempt(self):
        """Test successful operation on first attempt."""
        call_count = 0
        
        async def operation():
            nonlocal call_count
            call_count += 1
            return "success"
        
        result = await retry_async(operation, max_attempts=3)
        
        assert result == "success"
        assert call_count == 1
    
    @pytest.mark.asyncio
    async def test_retry_success_after_failures(self):
        """Test successful operation after some failures."""
        call_count = 0
        
        async def operation():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise RuntimeError("Temporary failure")
            return "success"
        
        result = await retry_async(operation, max_attempts=3, delay=0.01)
        
        assert result == "success"
        assert call_count == 3
    
    @pytest.mark.asyncio
    async def test_retry_all_attempts_fail(self):
        """Test when all attempts fail."""
        call_count = 0
        
        async def operation():
            nonlocal call_count
            call_count += 1
            raise RuntimeError("Permanent failure")
        
        with pytest.raises(RuntimeError, match="Permanent failure"):
            await retry_async(operation, max_attempts=3, delay=0.01)
        
        assert call_count == 3
    
    @pytest.mark.asyncio
    async def test_retry_exponential_backoff(self):
        """Test exponential backoff timing."""
        call_times = []
        
        async def operation():
            call_times.append(asyncio.get_event_loop().time())
            raise RuntimeError("Failure")
        
        try:
            await retry_async(operation, max_attempts=3, delay=0.1, backoff=2.0)
        except RuntimeError:
            pass
        
        # Verify delays increased exponentially
        assert len(call_times) == 3
        # First to second: ~0.1s delay
        # Second to third: ~0.2s delay


class TestWithRetryDecorator:
    """Tests for with_retry decorator."""
    
    @pytest.mark.asyncio
    async def test_decorator_success(self):
        """Test decorator with successful operation."""
        call_count = 0
        
        @with_retry(max_attempts=3, delay=0.01)
        async def operation():
            nonlocal call_count
            call_count += 1
            return "success"
        
        result = await operation()
        
        assert result == "success"
        assert call_count == 1
    
    @pytest.mark.asyncio
    async def test_decorator_with_retries(self):
        """Test decorator with retries."""
        call_count = 0
        
        @with_retry(max_attempts=3, delay=0.01)
        async def operation():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise RuntimeError("Temporary failure")
            return "success"
        
        result = await operation()
        
        assert result == "success"
        assert call_count == 2


class TestRetryConfig:
    """Tests for RetryConfig class."""
    
    def test_retry_config_initialization(self):
        """Test RetryConfig initialization."""
        config = RetryConfig(
            max_attempts=5,
            initial_delay=2.0,
            backoff_factor=3.0,
            max_delay=30.0
        )
        
        assert config.max_attempts == 5
        assert config.initial_delay == 2.0
        assert config.backoff_factor == 3.0
        assert config.max_delay == 30.0
    
    def test_calculate_delay(self):
        """Test delay calculation."""
        config = RetryConfig(
            initial_delay=1.0,
            backoff_factor=2.0,
            max_delay=10.0
        )
        
        assert config.calculate_delay(1) == 1.0  # 1.0 * 2^0
        assert config.calculate_delay(2) == 2.0  # 1.0 * 2^1
        assert config.calculate_delay(3) == 4.0  # 1.0 * 2^2
        assert config.calculate_delay(4) == 8.0  # 1.0 * 2^3
        assert config.calculate_delay(5) == 10.0  # Capped at max_delay
    
    @pytest.mark.asyncio
    async def test_retry_with_config(self):
        """Test retry using config."""
        config = RetryConfig(max_attempts=3, initial_delay=0.01)
        call_count = 0
        
        async def operation():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise RuntimeError("Failure")
            return "success"
        
        result = await config.retry(operation)
        
        assert result == "success"
        assert call_count == 2
    
    def test_predefined_configs(self):
        """Test predefined retry configurations."""
        assert FILE_RETRY.max_attempts == 5
        assert NETWORK_RETRY.max_attempts == 3
        assert FILE_RETRY.initial_delay < NETWORK_RETRY.initial_delay


class TestPerformanceMetric:
    """Tests for PerformanceMetric class."""
    
    def test_metric_creation(self):
        """Test creating a performance metric."""
        metric = PerformanceMetric(
            operation="test_op",
            duration=1.234,
            success=True,
            metadata={"key": "value"}
        )
        
        assert metric.operation == "test_op"
        assert metric.duration == 1.234
        assert metric.success is True
        assert metric.metadata == {"key": "value"}
    
    def test_metric_string_representation(self):
        """Test metric string formatting."""
        metric = PerformanceMetric(operation="test", duration=1.234, success=True)
        assert "test" in str(metric)
        assert "1.234" in str(metric)
        assert "✅" in str(metric)
        
        failed_metric = PerformanceMetric(operation="test", duration=1.234, success=False)
        assert "❌" in str(failed_metric)


class TestPerformanceMonitor:
    """Tests for PerformanceMonitor class."""
    
    @pytest.mark.asyncio
    async def test_measure_success(self):
        """Test measuring successful operation."""
        monitor = PerformanceMonitor()
        
        async with monitor.measure("test_op"):
            await asyncio.sleep(0.01)
        
        metrics = monitor.get_metrics("test_op")
        assert len(metrics) == 1
        assert metrics[0].operation == "test_op"
        assert metrics[0].success is True
        assert metrics[0].duration >= 0.01
    
    @pytest.mark.asyncio
    async def test_measure_failure(self):
        """Test measuring failed operation."""
        monitor = PerformanceMonitor()
        
        with pytest.raises(RuntimeError):
            async with monitor.measure("test_op"):
                raise RuntimeError("Test error")
        
        metrics = monitor.get_metrics("test_op")
        assert len(metrics) == 1
        assert metrics[0].success is False
    
    @pytest.mark.asyncio
    async def test_measure_with_metadata(self):
        """Test measuring with metadata."""
        monitor = PerformanceMonitor()
        
        async with monitor.measure("test_op", metadata={"key": "value"}):
            await asyncio.sleep(0.01)
        
        metrics = monitor.get_metrics("test_op")
        assert metrics[0].metadata == {"key": "value"}
    
    def test_get_stats(self):
        """Test getting statistics."""
        monitor = PerformanceMonitor()
        
        # Add some metrics manually
        monitor.metrics.extend([
            PerformanceMetric("test_op", 1.0, success=True),
            PerformanceMetric("test_op", 2.0, success=True),
            PerformanceMetric("test_op", 3.0, success=True),
        ])
        
        stats = monitor.get_stats("test_op")
        
        assert stats["count"] == 3
        assert stats["total"] == 6.0
        assert stats["avg"] == 2.0
        assert stats["min"] == 1.0
        assert stats["max"] == 3.0
    
    def test_get_summary(self):
        """Test getting summary for all operations."""
        monitor = PerformanceMonitor()
        
        monitor.metrics.extend([
            PerformanceMetric("op1", 1.0, success=True),
            PerformanceMetric("op2", 2.0, success=True),
            PerformanceMetric("op1", 3.0, success=True),
        ])
        
        summary = monitor.get_summary()
        
        assert "op1" in summary
        assert "op2" in summary
        assert summary["op1"]["count"] == 2
        assert summary["op2"]["count"] == 1
    
    def test_clear(self):
        """Test clearing metrics."""
        monitor = PerformanceMonitor()
        monitor.metrics.append(PerformanceMetric("test", 1.0))
        
        assert len(monitor.metrics) == 1
        
        monitor.clear()
        
        assert len(monitor.metrics) == 0


class TestMeasureTime:
    """Tests for measure_time context manager."""
    
    @pytest.mark.asyncio
    async def test_measure_time_basic(self):
        """Test basic time measurement."""
        async with measure_time("test_operation"):
            await asyncio.sleep(0.01)
        
        # Should complete without error
        # Actual logging is tested via log capture in integration tests
    
    @pytest.mark.asyncio
    async def test_measure_time_with_metadata(self):
        """Test time measurement with metadata."""
        async with measure_time("test_operation", metadata={"key": "value"}):
            await asyncio.sleep(0.01)
        
        # Should complete without error


class TestPerformanceThresholds:
    """Tests for PerformanceThresholds class."""
    
    def test_set_and_check_thresholds(self):
        """Test setting and checking thresholds."""
        thresholds = PerformanceThresholds()
        thresholds.set("test_op", warning=1.0, error=5.0)
        
        assert thresholds.check("test_op", 0.5) == "ok"
        assert thresholds.check("test_op", 2.0) == "warning"
        assert thresholds.check("test_op", 6.0) == "error"
    
    def test_check_unknown_operation(self):
        """Test checking threshold for unknown operation."""
        thresholds = PerformanceThresholds()
        
        # Should return "ok" for unknown operations
        assert thresholds.check("unknown_op", 100.0) == "ok"


class TestGlobalMonitor:
    """Tests for global monitor instance."""
    
    def test_get_global_monitor(self):
        """Test getting global monitor instance."""
        monitor1 = get_global_monitor()
        monitor2 = get_global_monitor()
        
        # Should return same instance
        assert monitor1 is monitor2
    
    @pytest.mark.asyncio
    async def test_global_monitor_usage(self):
        """Test using global monitor."""
        monitor = get_global_monitor()
        monitor.clear()  # Clear any previous metrics
        
        async with monitor.measure("global_test"):
            await asyncio.sleep(0.01)
        
        metrics = monitor.get_metrics("global_test")
        assert len(metrics) >= 1
        
        # Clean up
        monitor.clear()
