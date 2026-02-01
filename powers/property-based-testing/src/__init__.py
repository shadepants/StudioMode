"""Property-Based Testing Power for Kiro.

This power provides comprehensive integration with property-based testing frameworks
(Hypothesis for Python, fast-check for JavaScript/TypeScript) to help developers
write, run, and analyze property-based tests.
"""

__version__ = "0.1.0"
__author__ = "Kiro Team"
__email__ = "team@kiro.dev"

# Core exports
from .core import PropertyTestingPower
from .models import (
    TestConfig,
    TestResult,
    TestStatus,
    FunctionSignature,
    Parameter,
    TypeAnnotation,
    Strategy,
    Counterexample,
    ShrinkResult,
    Language,
    TestFramework,
    ReportFormat,
)
from .adapters.python_adapter import PythonPropertyAdapter
from .strategy_builder import StrategyBuilder
from .test_executor import TestExecutor
from .shrinking_engine import ShrinkingEngine
from .error_handler import ErrorHandler

__all__ = [
    "__version__",
    "__author__",
    "__email__",
    # Core
    "PropertyTestingPower",
    # Models
    "TestConfig",
    "TestResult",
    "TestStatus",
    "FunctionSignature",
    "Parameter",
    "TypeAnnotation",
    "Strategy",
    "Counterexample",
    "ShrinkResult",
    "Language",
    "TestFramework",
    "ReportFormat",
    # Components
    "PythonPropertyAdapter",
    "StrategyBuilder",
    "TestExecutor",
    "ShrinkingEngine",
    "ErrorHandler",
]
