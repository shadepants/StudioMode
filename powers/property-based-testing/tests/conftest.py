"""Pytest configuration and shared fixtures for property-based testing power tests."""

import pytest
from typing import Any, Dict
from pathlib import Path


@pytest.fixture
def test_data_dir() -> Path:
    """Return the path to the test data directory."""
    return Path(__file__).parent / "fixtures"


@pytest.fixture
def sample_python_function() -> str:
    """Return sample Python function code for testing."""
    return """
def add(x: int, y: int) -> int:
    '''Add two integers.'''
    return x + y
"""


@pytest.fixture
def sample_typescript_function() -> str:
    """Return sample TypeScript function code for testing."""
    return """
function add(x: number, y: number): number {
    return x + y;
}
"""


@pytest.fixture
def mock_test_config() -> Dict[str, Any]:
    """Return a mock test configuration."""
    return {
        "num_examples": 100,
        "timeout_seconds": 60,
        "seed": None,
        "enable_shrinking": True,
        "max_shrink_time": 60,
        "parallel": True,
        "quick_mode": False,
        "verbosity": 1,
    }


@pytest.fixture
def mock_function_signature() -> Dict[str, Any]:
    """Return a mock function signature."""
    return {
        "name": "add",
        "parameters": [
            {
                "name": "x",
                "type_annotation": {
                    "base_type": "int",
                    "generic_args": [],
                    "is_optional": False,
                    "is_union": False,
                    "union_types": [],
                    "custom_type": None,
                },
                "default_value": None,
                "constraints": None,
            },
            {
                "name": "y",
                "type_annotation": {
                    "base_type": "int",
                    "generic_args": [],
                    "is_optional": False,
                    "is_union": False,
                    "union_types": [],
                    "custom_type": None,
                },
                "default_value": None,
                "constraints": None,
            },
        ],
        "return_type": {
            "base_type": "int",
            "generic_args": [],
            "is_optional": False,
            "is_union": False,
            "union_types": [],
            "custom_type": None,
        },
        "source_location": {
            "file": "test.py",
            "line": 1,
            "column": 0,
        },
        "language": "python",
    }


# Configure Hypothesis for testing
from hypothesis import settings, Verbosity

# Register test profiles
settings.register_profile("default", max_examples=100, deadline=60000)
settings.register_profile("ci", max_examples=200, deadline=120000)
settings.register_profile("quick", max_examples=20, deadline=10000)
settings.register_profile("thorough", max_examples=1000, deadline=300000)

# Load profile from environment or use default
settings.load_profile("default")


def pytest_configure(config: Any) -> None:
    """Configure pytest with custom markers."""
    config.addinivalue_line(
        "markers", "property: Property-based tests (run with minimum 100 iterations)"
    )
    config.addinivalue_line(
        "markers", "unit: Unit tests for specific examples and edge cases"
    )
    config.addinivalue_line(
        "markers", "integration: Integration tests for end-to-end workflows"
    )
    config.addinivalue_line(
        "markers", "slow: Slow-running tests (may take > 10 seconds)"
    )
    config.addinivalue_line(
        "markers", "hypothesis: Tests using Hypothesis framework"
    )
    config.addinivalue_line(
        "markers", "fastcheck: Tests using fast-check framework"
    )
    config.addinivalue_line(
        "markers", "mcp: Tests requiring MCP server connections"
    )
