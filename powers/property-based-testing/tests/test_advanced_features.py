"""
Tests for advanced features: batch execution, retry logic, custom strategies.
"""

import pytest
import asyncio
from unittest.mock import AsyncMock, Mock

# Add parent directory to path for imports
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.models import (
    PropertyTest,
    TestConfig,
    TestResult,
    TestStatus,
    Language,
    TestFramework,
    FunctionSignature,
    TypeAnnotation,
    Strategy,
    Constraints,
)
from src.test_executor import TestExecutor
from src.strategy_builder import StrategyBuilder
from src.error_handler import ErrorHandler


class TestBatchExecution:
    """Test batch execution with parallel support."""
    
    @pytest.mark.asyncio
    async def test_batch_execution_parallel(self):
        """Test parallel batch execution."""
        # Create mock adapter
        mock_adapter = Mock()
        mock_adapter.execute_property_test = AsyncMock(
            return_value=TestResult(
                test_id="test1",
                status=TestStatus.PASSED,
                examples_tested=100,
                execution_time=1.0,
                seed=12345,
                error_message=None,
                input_distribution={}
            )
        )
        
        # Create executor with mock adapter
        executor = TestExecutor()
        executor.register_adapter(Language.PYTHON, mock_adapter)
        
        # Create test objects
        tests = [
            PropertyTest(
                id=f"test{i}",
                name=f"Test {i}",
                function_signature=FunctionSignature(
                    name="dummy",
                    parameters=[],
                    return_type=TypeAnnotation(base_type="None"),
                    language=Language.PYTHON
                ),
                property_assertion="True",
                strategies=[],
                test_code="",
                language=Language.PYTHON,
                framework=TestFramework.PYTEST,
                metadata={}
            )
            for i in range(5)
        ]
        
        config = TestConfig(parallel=True)
        
        # Execute batch
        results = await executor.execute_batch(tests, config)
        
        # Verify results
        assert len(results) == 5
        assert all(r.status == TestStatus.PASSED for r in results)
        assert mock_adapter.execute_property_test.call_count == 5
    
    @pytest.mark.asyncio
    async def test_batch_execution_sequential(self):
        """Test sequential batch execution."""
        mock_adapter = Mock()
        mock_adapter.execute_property_test = AsyncMock(
            return_value=TestResult(
                test_id="test1",
                status=TestStatus.PASSED,
                examples_tested=100,
                execution_time=1.0,
                seed=12345,
                error_message=None,
                input_distribution={}
            )
        )
        
        executor = TestExecutor()
        executor.register_adapter(Language.PYTHON, mock_adapter)
        
        tests = [
            PropertyTest(
                id=f"test{i}",
                name=f"Test {i}",
                function_signature=FunctionSignature(
                    name="dummy",
                    parameters=[],
                    return_type=TypeAnnotation(base_type="None"),
                    language=Language.PYTHON
                ),
                property_assertion="True",
                strategies=[],
                test_code="",
                language=Language.PYTHON,
                framework=TestFramework.PYTEST,
                metadata={}
            )
            for i in range(3)
        ]
        
        config = TestConfig(parallel=False)
        
        results = await executor.execute_batch(tests, config)
        
        assert len(results) == 3
        assert all(r.status == TestStatus.PASSED for r in results)


class TestRetryLogic:
    """Test retry logic with exponential backoff."""
    
    @pytest.mark.asyncio
    async def test_retry_on_timeout(self):
        """Test retry on timeout errors."""
        mock_adapter = Mock()
        
        # First two calls timeout, third succeeds
        mock_adapter.execute_property_test = AsyncMock(
            side_effect=[
                TestResult(
                    test_id="test1",
                    status=TestStatus.TIMEOUT,
                    examples_tested=0,
                    execution_time=60.0,
                    seed=12345,
                    error_message="Timeout",
                    input_distribution={}
                ),
                TestResult(
                    test_id="test1",
                    status=TestStatus.TIMEOUT,
                    examples_tested=0,
                    execution_time=60.0,
                    seed=12345,
                    error_message="Timeout",
                    input_distribution={}
                ),
                TestResult(
                    test_id="test1",
                    status=TestStatus.PASSED,
                    examples_tested=100,
                    execution_time=5.0,
                    seed=12345,
                    error_message=None,
                    input_distribution={}
                ),
            ]
        )
        
        executor = TestExecutor()
        executor.register_adapter(Language.PYTHON, mock_adapter)
        
        test = PropertyTest(
            id="test1",
            name="Test 1",
            function_signature=FunctionSignature(
                name="dummy",
                parameters=[],
                return_type=TypeAnnotation(base_type="None"),
                language=Language.PYTHON
            ),
            property_assertion="True",
            strategies=[],
            test_code="",
            language=Language.PYTHON,
            framework=TestFramework.PYTEST,
            metadata={}
        )
        
        config = TestConfig()
        
        # Execute with retry
        result = await executor.execute_with_retry(test, config, max_retries=2)
        
        # Should succeed on third attempt
        assert result.status == TestStatus.PASSED
        assert mock_adapter.execute_property_test.call_count == 3
    
    @pytest.mark.asyncio
    async def test_no_retry_on_failure(self):
        """Test that legitimate failures are not retried."""
        mock_adapter = Mock()
        mock_adapter.execute_property_test = AsyncMock(
            return_value=TestResult(
                test_id="test1",
                status=TestStatus.FAILED,
                examples_tested=50,
                execution_time=2.0,
                seed=12345,
                error_message="Property violated",
                input_distribution={}
            )
        )
        
        executor = TestExecutor()
        executor.register_adapter(Language.PYTHON, mock_adapter)
        
        test = PropertyTest(
            id="test1",
            name="Test 1",
            function_signature=FunctionSignature(
                name="dummy",
                parameters=[],
                return_type=TypeAnnotation(base_type="None"),
                language=Language.PYTHON
            ),
            property_assertion="True",
            strategies=[],
            test_code="",
            language=Language.PYTHON,
            framework=TestFramework.PYTEST,
            metadata={}
        )
        
        config = TestConfig()
        
        # Execute with retry
        result = await executor.execute_with_retry(test, config, max_retries=2)
        
        # Should not retry on legitimate failure
        assert result.status == TestStatus.FAILED
        assert mock_adapter.execute_property_test.call_count == 1


class TestCustomStrategies:
    """Test custom strategy registration and management."""
    
    def test_register_custom_strategy(self):
        """Test registering a custom strategy."""
        builder = StrategyBuilder()
        
        # Register custom strategy
        builder.register_custom_strategy(
            "Email",
            lambda: "st.emails()",
            strategy_name="valid_email"
        )
        
        # Verify registration
        strategies = builder.get_custom_strategies("Email")
        assert "valid_email" in strategies
    
    def test_multiple_strategies_per_type(self):
        """Test registering multiple strategies for one type."""
        builder = StrategyBuilder()
        
        # Register multiple strategies
        builder.register_custom_strategy(
            "Email",
            lambda: "st.emails()",
            strategy_name="valid_email",
            set_as_default=True
        )
        builder.register_custom_strategy(
            "Email",
            lambda: "st.text()",
            strategy_name="any_string",
            set_as_default=False
        )
        
        # Verify both registered
        strategies = builder.get_custom_strategies("Email")
        assert len(strategies) == 2
        assert "valid_email" in strategies
        assert "any_string" in strategies
    
    def test_set_default_strategy(self):
        """Test setting default strategy."""
        builder = StrategyBuilder()
        
        builder.register_custom_strategy(
            "Email",
            lambda: "st.emails()",
            strategy_name="valid_email"
        )
        builder.register_custom_strategy(
            "Email",
            lambda: "st.text()",
            strategy_name="any_string",
            set_as_default=False
        )
        
        # Change default
        builder.set_default_strategy("Email", "any_string")
        
        # Build strategy should use new default
        type_ann = TypeAnnotation(base_type="Email")
        strategy = builder.build_strategy(type_ann, "email", Language.PYTHON)
        
        assert strategy.custom is True
        assert "st.text()" in strategy.generator_code


class TestStrategyValidation:
    """Test strategy validation."""
    
    def test_validate_integer_strategy(self):
        """Test validating an integer strategy."""
        builder = StrategyBuilder()
        
        strategy = Strategy(
            parameter_name="x",
            type_annotation=TypeAnnotation(base_type="int"),
            generator_code="st.integers()",
            constraints=None,
            custom=False
        )
        
        is_valid, error = builder.validate_strategy(strategy, int)
        
        # Should be valid (or skip if hypothesis not available)
        assert is_valid or error is None
    
    def test_validate_string_strategy(self):
        """Test validating a string strategy."""
        builder = StrategyBuilder()
        
        strategy = Strategy(
            parameter_name="s",
            type_annotation=TypeAnnotation(base_type="str"),
            generator_code="st.text()",
            constraints=None,
            custom=False
        )
        
        is_valid, error = builder.validate_strategy(strategy, str)
        
        assert is_valid or error is None


class TestErrorHandlerRetry:
    """Test error handler retry logic."""
    
    @pytest.mark.asyncio
    async def test_retry_with_backoff_success(self):
        """Test successful retry after failures."""
        handler = ErrorHandler()
        
        call_count = 0
        
        async def flaky_operation():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise ValueError("Transient error")
            return "success"
        
        result = await handler.retry_with_backoff(flaky_operation, max_retries=3)
        
        assert result == "success"
        assert call_count == 3
    
    @pytest.mark.asyncio
    async def test_retry_with_backoff_failure(self):
        """Test retry exhaustion."""
        handler = ErrorHandler()
        
        async def always_fails():
            raise ValueError("Permanent error")
        
        with pytest.raises(ValueError, match="Permanent error"):
            await handler.retry_with_backoff(always_fails, max_retries=2)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
