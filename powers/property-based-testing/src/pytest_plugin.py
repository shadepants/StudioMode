"""
Pytest Plugin for Property-Based Testing Power

Integrates property-based tests with pytest, enabling:
- Test discovery and registration
- Result reporting in pytest format
- Support for pytest markers and filters
"""

import logging
from typing import Any, Dict, List, Optional

import pytest

from .core import PropertyTestingPower
from .models import TestResult, TestStatus


logger = logging.getLogger(__name__)


class PropertyTestPlugin:
    """
    Pytest plugin for property-based testing.
    
    For MVP, provides basic integration with pytest. Advanced features
    (custom markers, parallel execution) will be added in full release.
    """
    
    def __init__(self):
        """Initialize the plugin."""
        self.power: Optional[PropertyTestingPower] = None
        self.test_results: Dict[str, TestResult] = {}
        logger.info("PropertyTestPlugin initialized")
    
    async def initialize_power(self):
        """Initialize the PropertyTestingPower instance."""
        if self.power is None:
            self.power = PropertyTestingPower()
            await self.power.initialize()
            logger.info("PropertyTestingPower initialized for pytest")
    
    def pytest_configure(self, config: pytest.Config):
        """
        Called after command line options have been parsed.
        
        Args:
            config: Pytest configuration object
        """
        logger.info("Configuring pytest plugin for property-based testing")
        
        # Register custom markers
        config.addinivalue_line(
            "markers",
            "property: mark test as a property-based test"
        )
        config.addinivalue_line(
            "markers",
            "hypothesis: mark test as using Hypothesis"
        )
    
    def pytest_collection_modifyitems(
        self,
        config: pytest.Config,
        items: List[pytest.Item]
    ):
        """
        Called after test collection has been performed.
        
        Identifies property-based tests and adds appropriate markers.
        
        Args:
            config: Pytest configuration object
            items: List of collected test items
        """
        logger.debug(f"Modifying {len(items)} collected test items")
        
        for item in items:
            # Check if test uses Hypothesis decorators
            if self._is_property_test(item):
                item.add_marker(pytest.mark.property)
                logger.debug(f"Marked {item.nodeid} as property test")
    
    def _is_property_test(self, item: pytest.Item) -> bool:
        """
        Check if a test item is a property-based test.
        
        Args:
            item: Pytest test item
        
        Returns:
            True if the test is property-based
        """
        # Check for Hypothesis @given decorator
        if hasattr(item, 'obj'):
            func = item.obj
            if hasattr(func, 'hypothesis'):
                return True
            
            # Check for hypothesis in function attributes
            if hasattr(func, '__wrapped__'):
                wrapped = func.__wrapped__
                if hasattr(wrapped, 'hypothesis'):
                    return True
        
        return False
    
    def pytest_runtest_protocol(
        self,
        item: pytest.Item,
        nextitem: Optional[pytest.Item]
    ) -> Optional[object]:
        """
        Called to execute a test item.
        
        For property tests, we can add custom execution logic here.
        For MVP, we let pytest handle execution normally.
        
        Args:
            item: Test item to execute
            nextitem: Next test item (if any)
        
        Returns:
            None to continue with default execution
        """
        # For MVP, use default pytest execution
        # In full release, we could intercept and use PropertyTestingPower
        return None
    
    def pytest_runtest_makereport(
        self,
        item: pytest.Item,
        call: pytest.CallInfo
    ) -> Optional[pytest.TestReport]:
        """
        Called to create a test report.
        
        For property tests, we can enhance the report with property-specific info.
        
        Args:
            item: Test item
            call: Call information
        
        Returns:
            None to use default report
        """
        # For MVP, use default pytest reporting
        # In full release, we could add property-specific information
        return None
    
    def pytest_terminal_summary(
        self,
        terminalreporter: Any,
        exitstatus: int,
        config: pytest.Config
    ):
        """
        Add a section to terminal summary reporting.
        
        Args:
            terminalreporter: Terminal reporter object
            exitstatus: Exit status
            config: Pytest configuration
        """
        if self.test_results:
            terminalreporter.section("Property-Based Test Summary")
            
            total = len(self.test_results)
            passed = sum(1 for r in self.test_results.values() if r.status == TestStatus.PASSED)
            failed = sum(1 for r in self.test_results.values() if r.status == TestStatus.FAILED)
            
            terminalreporter.write_line(f"Total property tests: {total}")
            terminalreporter.write_line(f"Passed: {passed}")
            terminalreporter.write_line(f"Failed: {failed}")
            
            # Show failed tests with counterexamples
            for test_id, result in self.test_results.items():
                if result.status == TestStatus.FAILED and result.counterexample:
                    terminalreporter.write_line(f"\n{test_id}:")
                    terminalreporter.write_line(f"  Counterexample: {result.counterexample.inputs}")
                    if result.shrink_result:
                        terminalreporter.write_line(
                            f"  Shrunk in {result.shrink_result.shrink_steps} steps"
                        )


# Plugin entry point for pytest
def pytest_configure(config: pytest.Config):
    """
    Register the property testing plugin with pytest.
    
    Args:
        config: Pytest configuration object
    """
    plugin = PropertyTestPlugin()
    config.pluginmanager.register(plugin, "property_testing_plugin")


def pytest_collection_modifyitems(
    config: pytest.Config,
    items: List[pytest.Item]
):
    """
    Modify collected test items.
    
    Args:
        config: Pytest configuration object
        items: List of collected test items
    """
    plugin = config.pluginmanager.get_plugin("property_testing_plugin")
    if plugin:
        plugin.pytest_collection_modifyitems(config, items)


def pytest_terminal_summary(
    terminalreporter: Any,
    exitstatus: int,
    config: pytest.Config
):
    """
    Add terminal summary.
    
    Args:
        terminalreporter: Terminal reporter object
        exitstatus: Exit status
        config: Pytest configuration
    """
    plugin = config.pluginmanager.get_plugin("property_testing_plugin")
    if plugin:
        plugin.pytest_terminal_summary(terminalreporter, exitstatus, config)
