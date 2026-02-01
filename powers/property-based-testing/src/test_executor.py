"""
Test Executor

Executes property tests via language adapters and MCP servers.
Handles timeouts, retries, and result collection.
"""

import asyncio
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime

from .models import (
    PropertyTest,
    TestConfig,
    TestResult,
    TestStatus,
    Language,
)


logger = logging.getLogger(__name__)


class TestExecutor:
    """
    Executes property tests via language adapters.
    
    For MVP, supports single test execution only. Batch execution
    and parallel execution will be added in full feature release.
    """
    
    def __init__(self, adapters: Optional[Dict[Language, Any]] = None):
        """
        Initialize the test executor.
        
        Args:
            adapters: Dictionary mapping languages to their adapters
        """
        self.adapters = adapters or {}
        logger.info("TestExecutor initialized")
    
    def register_adapter(self, language: Language, adapter: Any) -> None:
        """
        Register a language adapter.
        
        Args:
            language: Programming language
            adapter: Language adapter instance
        """
        self.adapters[language] = adapter
        logger.info(f"Registered adapter for {language.value}")
    
    async def execute_single(
        self,
        test: PropertyTest,
        config: TestConfig
    ) -> TestResult:
        """
        Execute a single property test.
        
        Routes the test to the appropriate language adapter and
        collects the result.
        
        Args:
            test: Property test to execute
            config: Test configuration
        
        Returns:
            TestResult with execution status and statistics
        
        Raises:
            ValueError: If no adapter available for test language
        """
        logger.info(f"Executing test: {test.id}")
        
        # Get the appropriate adapter
        adapter = self.adapters.get(test.language)
        if not adapter:
            error_msg = f"No adapter available for language: {test.language}"
            logger.error(error_msg)
            return TestResult(
                test_id=test.id,
                status=TestStatus.ERROR,
                examples_tested=0,
                execution_time=0.0,
                seed=config.seed or 0,
                error_message=error_msg,
                input_distribution={}
            )
        
        # Execute the test via the adapter
        try:
            start_time = datetime.now()
            result = await adapter.execute_property_test(test, config)
            execution_time = (datetime.now() - start_time).total_seconds()
            
            # Update execution time if not set by adapter
            if result.execution_time == 0.0:
                result.execution_time = execution_time
            
            logger.info(
                f"Test {test.id} completed: {result.status} "
                f"({result.examples_tested} examples in {result.execution_time:.2f}s)"
            )
            
            return result
            
        except asyncio.TimeoutError:
            logger.error(f"Test {test.id} timed out")
            return TestResult(
                test_id=test.id,
                status=TestStatus.TIMEOUT,
                examples_tested=0,
                execution_time=config.timeout_seconds,
                seed=config.seed or 0,
                error_message=f"Test execution timed out after {config.timeout_seconds} seconds",
                input_distribution={}
            )
        except Exception as e:
            logger.error(f"Test {test.id} failed with error: {e}")
            return TestResult(
                test_id=test.id,
                status=TestStatus.ERROR,
                examples_tested=0,
                execution_time=0.0,
                seed=config.seed or 0,
                error_message=str(e),
                input_distribution={}
            )
    
    async def execute_batch(
        self,
        tests: List[PropertyTest],
        config: TestConfig
    ) -> List[TestResult]:
        """
        Execute multiple tests in parallel.
        
        Uses asyncio.gather to run tests concurrently when config.parallel is True.
        Falls back to sequential execution if parallel is False or if there's only one test.
        
        Args:
            tests: List of property tests to execute
            config: Test configuration
        
        Returns:
            List of test results in the same order as input tests
        """
        if not tests:
            logger.warning("execute_batch called with empty test list")
            return []
        
        if len(tests) == 1 or not config.parallel:
            logger.info(f"Executing batch of {len(tests)} tests sequentially")
            results = []
            for test in tests:
                result = await self.execute_single(test, config)
                results.append(result)
            return results
        
        logger.info(f"Executing batch of {len(tests)} tests in parallel")
        
        # Execute all tests concurrently
        # Use return_exceptions=True to ensure one failure doesn't stop others
        tasks = [self.execute_single(test, config) for test in tests]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Convert any exceptions to error results
        final_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"Test {tests[i].id} raised exception: {result}")
                final_results.append(TestResult(
                    test_id=tests[i].id,
                    status=TestStatus.ERROR,
                    examples_tested=0,
                    execution_time=0.0,
                    seed=config.seed or 0,
                    error_message=f"Exception during execution: {str(result)}",
                    input_distribution={}
                ))
            else:
                final_results.append(result)
        
        # Log summary
        passed = sum(1 for r in final_results if r.status == TestStatus.PASSED)
        failed = sum(1 for r in final_results if r.status == TestStatus.FAILED)
        errors = sum(1 for r in final_results if r.status == TestStatus.ERROR)
        logger.info(
            f"Batch execution complete: {passed} passed, {failed} failed, {errors} errors"
        )
        
        return final_results
    
    async def execute_with_retry(
        self,
        test: PropertyTest,
        config: TestConfig,
        max_retries: int = 3,
        initial_backoff: float = 1.0
    ) -> TestResult:
        """
        Execute test with retry logic for transient failures.
        
        Retries on TIMEOUT and ERROR status with exponential backoff.
        Does not retry on FAILED status (legitimate test failure).
        
        Args:
            test: Property test to execute
            config: Test configuration
            max_retries: Maximum number of retry attempts (default: 3)
            initial_backoff: Initial backoff delay in seconds (default: 1.0)
        
        Returns:
            TestResult from the first successful execution or final attempt
        """
        logger.info(f"Executing test {test.id} with retry (max_retries={max_retries})")
        
        last_result = None
        backoff = initial_backoff
        
        for attempt in range(max_retries + 1):  # +1 for initial attempt
            if attempt > 0:
                logger.info(
                    f"Retry attempt {attempt}/{max_retries} for test {test.id} "
                    f"after {backoff:.1f}s backoff"
                )
                await asyncio.sleep(backoff)
                backoff *= 2  # Exponential backoff
            
            result = await self.execute_single(test, config)
            last_result = result
            
            # Success or legitimate failure - don't retry
            if result.status in [TestStatus.PASSED, TestStatus.FAILED]:
                if attempt > 0:
                    logger.info(
                        f"Test {test.id} succeeded on attempt {attempt + 1}"
                    )
                return result
            
            # Transient error - retry if attempts remain
            if result.status in [TestStatus.TIMEOUT, TestStatus.ERROR]:
                if attempt < max_retries:
                    logger.warning(
                        f"Test {test.id} had transient failure ({result.status}), "
                        f"will retry ({max_retries - attempt} attempts remaining)"
                    )
                else:
                    logger.error(
                        f"Test {test.id} failed after {max_retries + 1} attempts"
                    )
        
        return last_result
    
    def get_adapter(self, language: Language) -> Optional[Any]:
        """
        Get the adapter for a specific language.
        
        Args:
            language: Programming language
        
        Returns:
            Language adapter or None if not registered
        """
        return self.adapters.get(language)
    
    def __repr__(self) -> str:
        """String representation."""
        return f"TestExecutor(adapters={list(self.adapters.keys())})"
