"""
Property Testing Power Core

Main orchestrator class that coordinates all property-based testing operations.
Manages MCP server connections, routes requests to language adapters, and
aggregates results.
"""

import asyncio
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime

from .models import (
    FunctionSignature,
    Language,
    PropertyTest,
    TestConfig,
    TestResult,
    CoverageReport,
    TestStatus,
)


# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PropertyTestingPower:
    """
    Main power class for property-based testing.
    
    Orchestrates test generation, execution, and reporting across multiple
    languages and test frameworks. Manages MCP server connections and routes
    requests to appropriate language adapters.
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the Property Testing Power.
        
        Args:
            config: Optional configuration dictionary with keys:
                - mcp_servers: Dict mapping language to MCP server connection info
                - default_num_examples: Default number of test examples (default: 100)
                - default_timeout: Default timeout in seconds (default: 60)
                - enable_shrinking: Whether to enable shrinking by default (default: True)
                - parallel_execution: Whether to enable parallel execution (default: True)
        """
        self.config = config or {}
        
        # MCP server connections (will be initialized on first use)
        self._mcp_connections: Dict[Language, Any] = {}
        self._initialized = False
        
        # Language adapters (will be created on demand)
        self._adapters: Dict[Language, Any] = {}
        
        # Configuration defaults
        self.default_num_examples = self.config.get('default_num_examples', 100)
        self.default_timeout = self.config.get('default_timeout', 60)
        self.enable_shrinking = self.config.get('enable_shrinking', True)
        self.parallel_execution = self.config.get('parallel_execution', True)
        
        logger.info("PropertyTestingPower initialized")
    
    async def initialize(self) -> None:
        """
        Initialize MCP server connections and verify availability.
        
        This method should be called before using the power. It establishes
        connections to the MCP servers and verifies they are responsive.
        
        Raises:
            ConnectionError: If unable to connect to required MCP servers
        """
        if self._initialized:
            logger.debug("PropertyTestingPower already initialized")
            return
        
        logger.info("Initializing PropertyTestingPower...")
        
        # Get MCP server configuration
        mcp_servers = self.config.get('mcp_servers', {})
        
        # Initialize Python/Hypothesis MCP server connection
        if 'python' in mcp_servers or Language.PYTHON in mcp_servers:
            try:
                await self._initialize_python_mcp()
                logger.info("Python MCP server connection established")
            except Exception as e:
                logger.error(f"Failed to initialize Python MCP server: {e}")
                raise ConnectionError(f"Failed to connect to Python MCP server: {e}")
        
        # Initialize JavaScript/TypeScript MCP server connection (if configured)
        if 'javascript' in mcp_servers or Language.JAVASCRIPT in mcp_servers:
            try:
                await self._initialize_javascript_mcp()
                logger.info("JavaScript MCP server connection established")
            except Exception as e:
                logger.warning(f"Failed to initialize JavaScript MCP server: {e}")
                # JavaScript support is optional for MVP
        
        self._initialized = True
        logger.info("PropertyTestingPower initialization complete")
    
    async def _initialize_python_mcp(self) -> None:
        """Initialize connection to hypothesis-mcp-server."""
        # For MVP, we'll use subprocess-based communication
        # In production, this would use proper MCP client connection
        from .adapters.python_adapter import PythonPropertyAdapter
        
        adapter = PythonPropertyAdapter(self.config)
        await adapter.initialize()
        
        self._adapters[Language.PYTHON] = adapter
        self._mcp_connections[Language.PYTHON] = adapter.mcp_connection
        
        logger.debug("Python adapter initialized")
    
    async def _initialize_javascript_mcp(self) -> None:
        """Initialize connection to fast-check-mcp-server."""
        # Deferred to full feature release
        logger.debug("JavaScript adapter initialization deferred to full feature")
        pass
    
    async def generate_property_test(
        self,
        function_signature: FunctionSignature,
        property_assertion: Optional[str] = None,
        language: Optional[Language] = None
    ) -> PropertyTest:
        """
        Generate a property test from a function signature.
        
        Analyzes the function's type signature and generates appropriate
        test strategies and complete test code.
        
        Args:
            function_signature: Function signature with type annotations
            property_assertion: Optional custom property assertion
                If not provided, a default assertion will be generated
            language: Target language (defaults to function_signature.language)
        
        Returns:
            PropertyTest with generated strategies and test code
        
        Raises:
            ValueError: If language is not supported or adapter not available
            RuntimeError: If power is not initialized
        """
        if not self._initialized:
            raise RuntimeError("PropertyTestingPower not initialized. Call initialize() first.")
        
        # Determine target language
        target_language = language or function_signature.language
        
        # Get appropriate adapter
        adapter = self._get_adapter(target_language)
        if not adapter:
            raise ValueError(f"No adapter available for language: {target_language}")
        
        logger.info(f"Generating property test for {function_signature.name} ({target_language})")
        
        try:
            # Route to language adapter
            property_test = await adapter.generate_property_test(
                function_signature,
                property_assertion
            )
            
            logger.info(f"Successfully generated property test: {property_test.id}")
            return property_test
            
        except Exception as e:
            logger.error(f"Failed to generate property test: {e}")
            raise
    
    async def execute_property_test(
        self,
        test: PropertyTest,
        config: Optional[TestConfig] = None
    ) -> TestResult:
        """
        Execute a property test with given configuration.
        
        Runs the test through the appropriate MCP server, captures results,
        and performs shrinking if a counterexample is found.
        
        Args:
            test: Property test to execute
            config: Optional test configuration
                If not provided, uses default configuration
        
        Returns:
            TestResult with execution status, statistics, and counterexamples
        
        Raises:
            ValueError: If test language is not supported
            RuntimeError: If power is not initialized
        """
        if not self._initialized:
            raise RuntimeError("PropertyTestingPower not initialized. Call initialize() first.")
        
        # Use provided config or create default
        if config is None:
            config = TestConfig(
                num_examples=self.default_num_examples,
                timeout_seconds=self.default_timeout,
                enable_shrinking=self.enable_shrinking
            )
        
        # Get appropriate adapter
        adapter = self._get_adapter(test.language)
        if not adapter:
            raise ValueError(f"No adapter available for language: {test.language}")
        
        logger.info(f"Executing property test: {test.id}")
        
        try:
            # Route to language adapter
            result = await adapter.execute_property_test(test, config)
            
            logger.info(
                f"Test {test.id} completed: {result.status} "
                f"({result.examples_tested} examples in {result.execution_time:.2f}s)"
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to execute property test: {e}")
            
            # Return error result
            return TestResult(
                test_id=test.id,
                status=TestStatus.ERROR,
                examples_tested=0,
                execution_time=0.0,
                seed=config.seed or 0,
                error_message=str(e),
                input_distribution={}
            )
    
    async def get_coverage_report(
        self,
        test_suite: str
    ) -> CoverageReport:
        """
        Generate coverage report for a test suite.
        
        Aggregates coverage data across all property tests in the suite
        and identifies coverage gaps.
        
        Args:
            test_suite: Name of the test suite
        
        Returns:
            CoverageReport with aggregated coverage data
        
        Note:
            Coverage tracking is deferred to full feature release.
            This method returns a placeholder report for MVP.
        """
        logger.info(f"Generating coverage report for test suite: {test_suite}")
        
        # For MVP, return a placeholder report
        # Full implementation will be added in full feature release
        return CoverageReport(
            test_suite=test_suite,
            total_properties=0,
            properties_tested=0,
            total_examples=0,
            input_distributions={},
            coverage_gaps=[],
            timestamp=datetime.now()
        )
    
    def _get_adapter(self, language: Language) -> Optional[Any]:
        """
        Get the adapter for a specific language.
        
        Args:
            language: Target language
        
        Returns:
            Language adapter or None if not available
        """
        return self._adapters.get(language)
    
    async def health_check(self) -> Dict[str, Any]:
        """
        Check health of all MCP server connections.
        
        Returns:
            Dictionary with health status for each connection:
            {
                "status": "healthy" | "degraded" | "unhealthy",
                "connections": {
                    "python": {"status": "healthy", "latency_ms": 10},
                    "javascript": {"status": "unavailable"}
                },
                "timestamp": "2024-01-15T10:30:00"
            }
        """
        logger.debug("Performing health check")
        
        health_status = {
            "status": "healthy",
            "connections": {},
            "timestamp": datetime.now().isoformat()
        }
        
        # Check each adapter
        for language, adapter in self._adapters.items():
            try:
                adapter_health = await adapter.health_check()
                health_status["connections"][language.value] = adapter_health
                
                if adapter_health.get("status") != "healthy":
                    health_status["status"] = "degraded"
                    
            except Exception as e:
                health_status["connections"][language.value] = {
                    "status": "unhealthy",
                    "error": str(e)
                }
                health_status["status"] = "degraded"
        
        return health_status
    
    async def cleanup(self) -> None:
        """
        Clean up resources and close connections.
        
        Should be called when the power is no longer needed.
        """
        logger.info("Cleaning up PropertyTestingPower resources")
        
        # Clean up each adapter
        for language, adapter in self._adapters.items():
            try:
                await adapter.cleanup()
                logger.debug(f"Cleaned up {language.value} adapter")
            except Exception as e:
                logger.warning(f"Error cleaning up {language.value} adapter: {e}")
        
        self._adapters.clear()
        self._mcp_connections.clear()
        self._initialized = False
        
        logger.info("PropertyTestingPower cleanup complete")
    
    def __repr__(self) -> str:
        """String representation of the power."""
        return (
            f"PropertyTestingPower("
            f"initialized={self._initialized}, "
            f"adapters={list(self._adapters.keys())}"
            f")"
        )


# Convenience function for creating and initializing the power
async def create_property_testing_power(
    config: Optional[Dict[str, Any]] = None
) -> PropertyTestingPower:
    """
    Create and initialize a PropertyTestingPower instance.
    
    Args:
        config: Optional configuration dictionary
    
    Returns:
        Initialized PropertyTestingPower instance
    
    Example:
        >>> power = await create_property_testing_power()
        >>> test = await power.generate_property_test(function_signature)
        >>> result = await power.execute_property_test(test)
        >>> await power.cleanup()
    """
    power = PropertyTestingPower(config)
    await power.initialize()
    return power
