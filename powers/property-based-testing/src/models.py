"""
Data models for the Property-Based Testing Power.

This module defines all core data structures used throughout the power,
including function signatures, test configurations, results, and reports.
All models use pydantic for validation and serialization.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


# ============================================================================
# Enums
# ============================================================================


class TestStatus(str, Enum):
    """Status of a property test execution."""

    PASSED = "passed"
    FAILED = "failed"
    TIMEOUT = "timeout"
    ERROR = "error"
    SKIPPED = "skipped"


class Language(str, Enum):
    """Supported programming languages."""

    PYTHON = "python"
    JAVASCRIPT = "javascript"
    TYPESCRIPT = "typescript"


class TestFramework(str, Enum):
    """Supported test frameworks."""

    PYTEST = "pytest"
    JEST = "jest"
    VITEST = "vitest"


class ReportFormat(str, Enum):
    """Supported report output formats."""

    JSON = "json"
    HTML = "html"
    MARKDOWN = "markdown"
    TEXT = "text"


# ============================================================================
# Type System Models
# ============================================================================


class TypeAnnotation(BaseModel):
    """
    Represents a type annotation from source code.

    Handles simple types, generics, unions, and custom types.
    """

    base_type: str = Field(
        ..., description="Base type name (e.g., 'int', 'str', 'List')"
    )
    generic_args: List["TypeAnnotation"] = Field(
        default_factory=list, description="Generic type arguments (e.g., for List[int])"
    )
    is_optional: bool = Field(
        default=False, description="Whether the type is Optional/nullable"
    )
    is_union: bool = Field(default=False, description="Whether this is a union type")
    union_types: List["TypeAnnotation"] = Field(
        default_factory=list, description="Types in a union"
    )
    custom_type: Optional[str] = Field(
        default=None, description="Name of user-defined custom type"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "base_type": "int",
                    "generic_args": [],
                    "is_optional": False,
                    "is_union": False,
                    "union_types": [],
                    "custom_type": None,
                },
                {
                    "base_type": "List",
                    "generic_args": [{"base_type": "str"}],
                    "is_optional": False,
                    "is_union": False,
                    "union_types": [],
                    "custom_type": None,
                },
            ]
        }
    )


class Constraints(BaseModel):
    """
    Constraints for test data generation.

    Defines bounds, patterns, and other restrictions on generated values.
    """

    min_value: Optional[float] = Field(
        default=None, description="Minimum numeric value"
    )
    max_value: Optional[float] = Field(
        default=None, description="Maximum numeric value"
    )
    min_length: Optional[int] = Field(
        default=None, description="Minimum length for sequences"
    )
    max_length: Optional[int] = Field(
        default=None, description="Maximum length for sequences"
    )
    pattern: Optional[str] = Field(
        default=None, description="Regex pattern for string generation"
    )
    allowed_values: Optional[List[Any]] = Field(
        default=None, description="Whitelist of allowed values"
    )
    excluded_values: Optional[List[Any]] = Field(
        default=None, description="Blacklist of excluded values"
    )
    custom_constraints: Dict[str, Any] = Field(
        default_factory=dict, description="Additional custom constraints"
    )

    @field_validator("min_length", "max_length")
    @classmethod
    def validate_length_bounds(cls, v, info):
        """Ensure length bounds are non-negative."""
        if v is not None and v < 0:
            raise ValueError(f"{info.field_name} must be non-negative")
        return v

    def model_post_init(self, __context):
        """Validate cross-field constraints after all fields are set."""
        # Validate numeric bounds
        if self.min_value is not None and self.max_value is not None:
            if self.min_value > self.max_value:
                raise ValueError("min_value must be <= max_value")
        
        # Validate length bounds
        if self.min_length is not None and self.max_length is not None:
            if self.min_length > self.max_length:
                raise ValueError("min_length must be <= max_length")


class Parameter(BaseModel):
    """
    Represents a function parameter.

    Includes type information, default values, and generation constraints.
    """

    name: str = Field(..., description="Parameter name")
    type_annotation: TypeAnnotation = Field(..., description="Type annotation")
    default_value: Optional[Any] = Field(
        default=None, description="Default value if parameter is optional"
    )
    constraints: Optional[Constraints] = Field(
        default=None, description="Constraints for value generation"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "name": "x",
                    "type_annotation": {"base_type": "int"},
                    "default_value": None,
                    "constraints": {"min_value": 0, "max_value": 100},
                }
            ]
        }
    )


class SourceLocation(BaseModel):
    """Location of code in source file."""

    file_path: str = Field(..., description="Path to source file")
    line_number: int = Field(..., description="Line number in file")
    column_number: Optional[int] = Field(
        default=None, description="Column number in line"
    )

    @field_validator("line_number")
    @classmethod
    def validate_line_number(cls, v):
        """Ensure line number is positive."""
        if v < 1:
            raise ValueError("line_number must be >= 1")
        return v


class FunctionSignature(BaseModel):
    """
    Represents a function's complete type signature.

    Extracted from source code for property test generation.
    """

    name: str = Field(..., description="Function name")
    parameters: List[Parameter] = Field(
        default_factory=list, description="Function parameters"
    )
    return_type: TypeAnnotation = Field(..., description="Return type annotation")
    source_location: SourceLocation = Field(..., description="Location in source code")
    language: Language = Field(..., description="Programming language")

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "name": "add",
                    "parameters": [
                        {"name": "a", "type_annotation": {"base_type": "int"}},
                        {"name": "b", "type_annotation": {"base_type": "int"}},
                    ],
                    "return_type": {"base_type": "int"},
                    "source_location": {
                        "file_path": "src/math.py",
                        "line_number": 10,
                    },
                    "language": "python",
                }
            ]
        }
    )


# ============================================================================
# Strategy and Test Models
# ============================================================================


class Strategy(BaseModel):
    """
    Represents a test data generation strategy.

    Maps to Hypothesis strategies (Python) or fast-check arbitraries (JS/TS).
    """

    parameter_name: str = Field(..., description="Name of parameter this generates")
    type_annotation: TypeAnnotation = Field(..., description="Type being generated")
    generator_code: str = Field(
        ..., description="Code for Hypothesis strategy or fast-check arbitrary"
    )
    constraints: Optional[Constraints] = Field(
        default=None, description="Constraints applied to generation"
    )
    custom: bool = Field(
        default=False, description="Whether this is a user-defined custom strategy"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "parameter_name": "x",
                    "type_annotation": {"base_type": "int"},
                    "generator_code": "st.integers(min_value=0, max_value=100)",
                    "constraints": {"min_value": 0, "max_value": 100},
                    "custom": False,
                }
            ]
        }
    )


class PropertyTest(BaseModel):
    """
    Represents a complete property-based test.

    Includes function signature, strategies, and generated test code.
    """

    id: str = Field(..., description="Unique test identifier")
    name: str = Field(..., description="Test name")
    function_signature: FunctionSignature = Field(
        ..., description="Signature of function under test"
    )
    property_assertion: str = Field(
        ..., description="Property assertion to verify"
    )
    strategies: List[Strategy] = Field(
        default_factory=list, description="Data generation strategies"
    )
    test_code: str = Field(..., description="Complete generated test code")
    language: Language = Field(..., description="Programming language")
    framework: TestFramework = Field(..., description="Test framework")
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional metadata"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "id": "test_add_commutative",
                    "name": "test_add_commutative",
                    "function_signature": {
                        "name": "add",
                        "parameters": [
                            {"name": "a", "type_annotation": {"base_type": "int"}},
                            {"name": "b", "type_annotation": {"base_type": "int"}},
                        ],
                        "return_type": {"base_type": "int"},
                        "source_location": {
                            "file_path": "src/math.py",
                            "line_number": 10,
                        },
                        "language": "python",
                    },
                    "property_assertion": "add(a, b) == add(b, a)",
                    "strategies": [],
                    "test_code": "@given(a=st.integers(), b=st.integers())\ndef test_add_commutative(a, b):\n    assert add(a, b) == add(b, a)",
                    "language": "python",
                    "framework": "pytest",
                    "metadata": {},
                }
            ]
        }
    )


# ============================================================================
# Test Configuration and Execution
# ============================================================================


class TestConfig(BaseModel):
    """
    Configuration for property test execution.

    Controls number of examples, timeouts, shrinking, and other execution parameters.
    """

    num_examples: int = Field(
        default=100, description="Number of test examples to generate", ge=1
    )
    timeout_seconds: int = Field(
        default=60, description="Timeout for test execution in seconds", ge=1
    )
    seed: Optional[int] = Field(
        default=None, description="Random seed for reproducibility"
    )
    enable_shrinking: bool = Field(
        default=True, description="Whether to shrink failing counterexamples"
    )
    max_shrink_time: int = Field(
        default=60, description="Maximum time for shrinking in seconds", ge=1
    )
    parallel: bool = Field(
        default=True, description="Whether to run tests in parallel"
    )
    quick_mode: bool = Field(
        default=False, description="Quick mode with fewer examples for CI/CD"
    )
    verbosity: int = Field(
        default=1, description="Verbosity level (0=quiet, 1=normal, 2=verbose)", ge=0, le=2
    )

    @field_validator("seed")
    @classmethod
    def validate_seed(cls, v):
        """Ensure seed is in valid range."""
        if v is not None and (v < 0 or v > 2**32 - 1):
            raise ValueError("seed must be between 0 and 2^32-1")
        return v


class Counterexample(BaseModel):
    """
    A failing test input that violates the property.

    Captured during test execution and potentially shrunk to minimal form.
    """

    test_id: str = Field(..., description="ID of the test that failed")
    inputs: Dict[str, Any] = Field(
        ..., description="Parameter names mapped to failing values"
    )
    expected_output: Optional[Any] = Field(
        default=None, description="Expected output (if applicable)"
    )
    actual_output: Optional[Any] = Field(
        default=None, description="Actual output that was produced"
    )
    exception: Optional[str] = Field(
        default=None, description="Exception message if test raised an error"
    )
    timestamp: datetime = Field(
        default_factory=datetime.now, description="When counterexample was found"
    )
    is_minimal: bool = Field(
        default=False, description="Whether this is the minimal shrunk form"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "test_id": "test_add_commutative",
                    "inputs": {"a": 5, "b": 3},
                    "expected_output": 8,
                    "actual_output": 7,
                    "exception": None,
                    "timestamp": "2024-01-15T10:30:00",
                    "is_minimal": True,
                }
            ]
        }
    )


class ShrinkResult(BaseModel):
    """
    Result of the shrinking process.

    Shows how a counterexample was simplified to minimal form.
    """

    original_counterexample: Counterexample = Field(
        ..., description="Original failing counterexample"
    )
    minimal_counterexample: Counterexample = Field(
        ..., description="Minimal shrunk counterexample"
    )
    shrink_steps: int = Field(
        ..., description="Number of shrinking steps performed", ge=0
    )
    shrink_time: float = Field(
        ..., description="Time spent shrinking in seconds", ge=0.0
    )
    improvement_ratio: float = Field(
        ...,
        description="How much simpler the minimal example is (0.0 to 1.0)",
        ge=0.0,
        le=1.0,
    )

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "original_counterexample": {
                        "test_id": "test_sort",
                        "inputs": {"lst": [5, 3, 8, 1, 9, 2]},
                        "timestamp": "2024-01-15T10:30:00",
                        "is_minimal": False,
                    },
                    "minimal_counterexample": {
                        "test_id": "test_sort",
                        "inputs": {"lst": [1, 0]},
                        "timestamp": "2024-01-15T10:30:05",
                        "is_minimal": True,
                    },
                    "shrink_steps": 12,
                    "shrink_time": 2.5,
                    "improvement_ratio": 0.67,
                }
            ]
        }
    )


class TestResult(BaseModel):
    """
    Result of a property test execution.

    Includes status, statistics, counterexamples, and shrinking details.
    """

    test_id: str = Field(..., description="ID of the executed test")
    status: TestStatus = Field(..., description="Test execution status")
    examples_tested: int = Field(
        ..., description="Number of examples tested", ge=0
    )
    execution_time: float = Field(
        ..., description="Total execution time in seconds", ge=0.0
    )
    counterexample: Optional[Counterexample] = Field(
        default=None, description="Failing counterexample if test failed"
    )
    shrink_result: Optional[ShrinkResult] = Field(
        default=None, description="Shrinking result if counterexample was shrunk"
    )
    seed: int = Field(..., description="Random seed used for this test run")
    error_message: Optional[str] = Field(
        default=None, description="Error message if test errored"
    )
    input_distribution: Dict[str, int] = Field(
        default_factory=dict,
        description="Distribution of input values across categories",
    )

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "test_id": "test_add_commutative",
                    "status": "passed",
                    "examples_tested": 100,
                    "execution_time": 1.5,
                    "counterexample": None,
                    "shrink_result": None,
                    "seed": 42,
                    "error_message": None,
                    "input_distribution": {"positive": 50, "negative": 30, "zero": 20},
                }
            ]
        }
    )


# ============================================================================
# Coverage and Reporting Models
# ============================================================================


class CoverageGap(BaseModel):
    """
    Identified gap in property test coverage.

    Indicates properties that need more testing or better input distribution.
    """

    test_id: str = Field(..., description="ID of the test with coverage gap")
    property_name: str = Field(..., description="Name of the property")
    examples_tested: int = Field(
        ..., description="Number of examples tested so far", ge=0
    )
    recommended_examples: int = Field(
        ..., description="Recommended number of examples", ge=0
    )
    reason: str = Field(..., description="Why this is considered a coverage gap")

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "test_id": "test_sort_preserves_elements",
                    "property_name": "sort_preserves_elements",
                    "examples_tested": 50,
                    "recommended_examples": 200,
                    "reason": "Complex input space requires more examples",
                }
            ]
        }
    )


class CoverageReport(BaseModel):
    """
    Coverage report for a test suite.

    Aggregates coverage data across all property tests.
    """

    test_suite: str = Field(..., description="Name of the test suite")
    total_properties: int = Field(
        ..., description="Total number of properties in suite", ge=0
    )
    properties_tested: int = Field(
        ..., description="Number of properties that were tested", ge=0
    )
    total_examples: int = Field(
        ..., description="Total examples tested across all properties", ge=0
    )
    input_distributions: Dict[str, Dict[str, int]] = Field(
        default_factory=dict,
        description="Input distributions per test (test_id -> distribution)",
    )
    coverage_gaps: List[CoverageGap] = Field(
        default_factory=list, description="Identified coverage gaps"
    )
    timestamp: datetime = Field(
        default_factory=datetime.now, description="When report was generated"
    )

    @field_validator("properties_tested")
    @classmethod
    def validate_properties_tested(cls, v, info):
        """Ensure properties_tested <= total_properties."""
        if "total_properties" in info.data and v > info.data["total_properties"]:
            raise ValueError("properties_tested cannot exceed total_properties")
        return v


# ============================================================================
# Test Conversion Models
# ============================================================================


class PropertyInvariant(BaseModel):
    """
    A property invariant extracted from test assertions.

    Represents a universal truth that should hold for all inputs.
    """

    description: str = Field(..., description="Human-readable invariant description")
    assertion_code: str = Field(..., description="Code that checks the invariant")
    variables: List[str] = Field(
        default_factory=list, description="Variables referenced in the invariant"
    )
    invariant_type: str = Field(
        ..., description="Type of invariant (equality, inequality, membership, custom)"
    )

    @field_validator("invariant_type")
    @classmethod
    def validate_invariant_type(cls, v):
        """Ensure invariant_type is valid."""
        valid_types = {"equality", "inequality", "membership", "custom"}
        if v not in valid_types:
            raise ValueError(f"invariant_type must be one of {valid_types}")
        return v


class TestAnalysis(BaseModel):
    """
    Analysis of an example-based test.

    Identifies patterns and suggests property-based alternatives.
    """

    test_name: str = Field(..., description="Name of the analyzed test")
    function_under_test: str = Field(..., description="Function being tested")
    input_examples: List[Dict[str, Any]] = Field(
        default_factory=list, description="Example inputs from the test"
    )
    assertions: List[str] = Field(
        default_factory=list, description="Assertions in the test"
    )
    test_framework: TestFramework = Field(..., description="Test framework used")
    suggested_property: Optional[str] = Field(
        default=None, description="Suggested property-based alternative"
    )
    confidence_score: float = Field(
        ...,
        description="Confidence in the suggestion (0.0 to 1.0)",
        ge=0.0,
        le=1.0,
    )


class PropertyTestSuggestion(BaseModel):
    """
    Suggested property-based test conversion.

    Proposes how to convert example tests to property tests.
    """

    original_tests: List[str] = Field(
        ..., description="Names of original example tests"
    )
    suggested_property: str = Field(
        ..., description="Suggested property to test"
    )
    suggested_generators: List[Strategy] = Field(
        default_factory=list, description="Suggested data generators"
    )
    rationale: str = Field(..., description="Explanation of the suggestion")
    requires_clarification: bool = Field(
        default=False, description="Whether user clarification is needed"
    )
    clarification_questions: List[str] = Field(
        default_factory=list, description="Questions for the user"
    )


class ConversionResult(BaseModel):
    """
    Result of converting example tests to property tests.

    Includes the generated property test and metadata about the conversion.
    """

    property_test: PropertyTest = Field(..., description="Generated property test")
    generators: List[Strategy] = Field(
        default_factory=list, description="Data generators used"
    )
    conversion_notes: List[str] = Field(
        default_factory=list, description="Notes about the conversion process"
    )
    warnings: List[str] = Field(
        default_factory=list, description="Warnings about potential issues"
    )


# ============================================================================
# Performance and Optimization Models
# ============================================================================


class OptimizationSuggestion(BaseModel):
    """
    Performance optimization suggestion for a test.

    Identifies ways to make tests run faster or more efficiently.
    """

    suggestion_type: str = Field(
        ..., description="Type of optimization (reduce_examples, constrain_strategy, enable_caching)"
    )
    description: str = Field(..., description="Description of the optimization")
    estimated_improvement: str = Field(
        ..., description="Estimated performance improvement"
    )
    implementation_code: Optional[str] = Field(
        default=None, description="Code to implement the optimization"
    )

    @field_validator("suggestion_type")
    @classmethod
    def validate_suggestion_type(cls, v):
        """Ensure suggestion_type is valid."""
        valid_types = {"reduce_examples", "constrain_strategy", "enable_caching", "parallelize"}
        if v not in valid_types:
            raise ValueError(f"suggestion_type must be one of {valid_types}")
        return v


class ProfilingResult(BaseModel):
    """
    Result of profiling a property test.

    Breaks down time spent in different phases of test execution.
    """

    test_id: str = Field(..., description="ID of the profiled test")
    total_time: float = Field(..., description="Total execution time in seconds", ge=0.0)
    generation_time: float = Field(
        ..., description="Time spent generating test data in seconds", ge=0.0
    )
    execution_time: float = Field(
        ..., description="Time spent executing test logic in seconds", ge=0.0
    )
    shrinking_time: float = Field(
        ..., description="Time spent shrinking counterexamples in seconds", ge=0.0
    )
    examples_per_second: float = Field(
        ..., description="Test throughput (examples/second)", ge=0.0
    )
    bottlenecks: List[str] = Field(
        default_factory=list, description="Identified performance bottlenecks"
    )


# ============================================================================
# Error Handling Models
# ============================================================================


class ErrorContext(BaseModel):
    """
    Context information for error handling.

    Provides details about where and why an error occurred.
    """

    error_category: str = Field(..., description="Category of error")
    test_id: Optional[str] = Field(default=None, description="ID of related test")
    function_name: Optional[str] = Field(
        default=None, description="Name of function where error occurred"
    )
    file_path: Optional[str] = Field(
        default=None, description="File path where error occurred"
    )
    line_number: Optional[int] = Field(
        default=None, description="Line number where error occurred"
    )
    configuration: Optional[TestConfig] = Field(
        default=None, description="Test configuration when error occurred"
    )
    stack_trace: Optional[str] = Field(
        default=None, description="Full stack trace"
    )


class FormattedError(BaseModel):
    """
    Formatted error message with remediation guidance.

    Provides clear, actionable error information to users.
    """

    title: str = Field(..., description="Error title")
    description: str = Field(..., description="Detailed error description")
    context: Dict[str, Any] = Field(
        default_factory=dict, description="Additional context information"
    )
    suggested_fixes: List[str] = Field(
        default_factory=list, description="Suggested ways to fix the error"
    )
    documentation_link: Optional[str] = Field(
        default=None, description="Link to relevant documentation"
    )
    severity: str = Field(..., description="Error severity (error, warning, info)")

    @field_validator("severity")
    @classmethod
    def validate_severity(cls, v):
        """Ensure severity is valid."""
        valid_severities = {"error", "warning", "info"}
        if v not in valid_severities:
            raise ValueError(f"severity must be one of {valid_severities}")
        return v


class ErrorResponse(BaseModel):
    """
    Response to an error condition.

    Includes formatted error and recovery options.
    """

    formatted_error: FormattedError = Field(..., description="Formatted error message")
    recovery_action: Optional[str] = Field(
        default=None, description="Suggested recovery action"
    )
    retry_possible: bool = Field(
        default=False, description="Whether the operation can be retried"
    )
    partial_results: Optional[Any] = Field(
        default=None, description="Partial results if available"
    )


# Update forward references for recursive models
TypeAnnotation.model_rebuild()
