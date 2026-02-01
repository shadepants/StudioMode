"""
Basic tests for data models to verify they can be instantiated and validated.
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from datetime import datetime
from models import (
    # Enums
    TestStatus,
    Language,
    TestFramework,
    ReportFormat,
    # Type System
    TypeAnnotation,
    Constraints,
    Parameter,
    SourceLocation,
    FunctionSignature,
    # Strategy and Test
    Strategy,
    PropertyTest,
    # Configuration and Execution
    TestConfig,
    Counterexample,
    ShrinkResult,
    TestResult,
    # Coverage and Reporting
    CoverageGap,
    CoverageReport,
    # Test Conversion
    PropertyInvariant,
    TestAnalysis,
    PropertyTestSuggestion,
    ConversionResult,
    # Performance
    OptimizationSuggestion,
    ProfilingResult,
    # Error Handling
    ErrorContext,
    FormattedError,
    ErrorResponse,
)


def test_enums():
    """Test that all enums are defined correctly."""
    assert TestStatus.PASSED == "passed"
    assert TestStatus.FAILED == "failed"
    assert Language.PYTHON == "python"
    assert TestFramework.PYTEST == "pytest"
    assert ReportFormat.JSON == "json"
    print("✓ All enums work correctly")


def test_type_annotation():
    """Test TypeAnnotation model."""
    # Simple type
    simple = TypeAnnotation(base_type="int")
    assert simple.base_type == "int"
    assert not simple.is_optional
    
    # Generic type
    generic = TypeAnnotation(
        base_type="List",
        generic_args=[TypeAnnotation(base_type="str")]
    )
    assert generic.base_type == "List"
    assert len(generic.generic_args) == 1
    
    # Optional type
    optional = TypeAnnotation(base_type="str", is_optional=True)
    assert optional.is_optional
    
    print("✓ TypeAnnotation works correctly")


def test_constraints():
    """Test Constraints model."""
    constraints = Constraints(
        min_value=0,
        max_value=100,
        min_length=1,
        max_length=10
    )
    assert constraints.min_value == 0
    assert constraints.max_value == 100
    print("✓ Constraints works correctly")


def test_parameter():
    """Test Parameter model."""
    param = Parameter(
        name="x",
        type_annotation=TypeAnnotation(base_type="int"),
        constraints=Constraints(min_value=0, max_value=100)
    )
    assert param.name == "x"
    assert param.type_annotation.base_type == "int"
    print("✓ Parameter works correctly")


def test_function_signature():
    """Test FunctionSignature model."""
    sig = FunctionSignature(
        name="add",
        parameters=[
            Parameter(name="a", type_annotation=TypeAnnotation(base_type="int")),
            Parameter(name="b", type_annotation=TypeAnnotation(base_type="int")),
        ],
        return_type=TypeAnnotation(base_type="int"),
        source_location=SourceLocation(file_path="test.py", line_number=10),
        language=Language.PYTHON
    )
    assert sig.name == "add"
    assert len(sig.parameters) == 2
    assert sig.language == Language.PYTHON
    print("✓ FunctionSignature works correctly")


def test_strategy():
    """Test Strategy model."""
    strategy = Strategy(
        parameter_name="x",
        type_annotation=TypeAnnotation(base_type="int"),
        generator_code="st.integers(min_value=0, max_value=100)",
        constraints=Constraints(min_value=0, max_value=100)
    )
    assert strategy.parameter_name == "x"
    assert not strategy.custom
    print("✓ Strategy works correctly")


def test_property_test():
    """Test PropertyTest model."""
    test = PropertyTest(
        id="test_add",
        name="test_add_commutative",
        function_signature=FunctionSignature(
            name="add",
            parameters=[
                Parameter(name="a", type_annotation=TypeAnnotation(base_type="int")),
                Parameter(name="b", type_annotation=TypeAnnotation(base_type="int")),
            ],
            return_type=TypeAnnotation(base_type="int"),
            source_location=SourceLocation(file_path="test.py", line_number=10),
            language=Language.PYTHON
        ),
        property_assertion="add(a, b) == add(b, a)",
        test_code="@given(a=st.integers(), b=st.integers())\ndef test_add(a, b): assert add(a, b) == add(b, a)",
        language=Language.PYTHON,
        framework=TestFramework.PYTEST
    )
    assert test.id == "test_add"
    assert test.framework == TestFramework.PYTEST
    print("✓ PropertyTest works correctly")


def test_test_config():
    """Test TestConfig model."""
    config = TestConfig(
        num_examples=100,
        timeout_seconds=60,
        seed=42,
        enable_shrinking=True
    )
    assert config.num_examples == 100
    assert config.seed == 42
    print("✓ TestConfig works correctly")


def test_counterexample():
    """Test Counterexample model."""
    ce = Counterexample(
        test_id="test_add",
        inputs={"a": 5, "b": 3},
        expected_output=8,
        actual_output=7,
        is_minimal=True
    )
    assert ce.test_id == "test_add"
    assert ce.inputs["a"] == 5
    assert ce.is_minimal
    print("✓ Counterexample works correctly")


def test_test_result():
    """Test TestResult model."""
    result = TestResult(
        test_id="test_add",
        status=TestStatus.PASSED,
        examples_tested=100,
        execution_time=1.5,
        seed=42
    )
    assert result.status == TestStatus.PASSED
    assert result.examples_tested == 100
    print("✓ TestResult works correctly")


def test_coverage_report():
    """Test CoverageReport model."""
    report = CoverageReport(
        test_suite="math_tests",
        total_properties=10,
        properties_tested=8,
        total_examples=800
    )
    assert report.test_suite == "math_tests"
    assert report.properties_tested == 8
    print("✓ CoverageReport works correctly")


def test_property_invariant():
    """Test PropertyInvariant model."""
    invariant = PropertyInvariant(
        description="Addition is commutative",
        assertion_code="add(a, b) == add(b, a)",
        variables=["a", "b"],
        invariant_type="equality"
    )
    assert invariant.invariant_type == "equality"
    assert len(invariant.variables) == 2
    print("✓ PropertyInvariant works correctly")


def test_optimization_suggestion():
    """Test OptimizationSuggestion model."""
    suggestion = OptimizationSuggestion(
        suggestion_type="reduce_examples",
        description="Reduce number of examples for faster execution",
        estimated_improvement="50% faster"
    )
    assert suggestion.suggestion_type == "reduce_examples"
    print("✓ OptimizationSuggestion works correctly")


def test_profiling_result():
    """Test ProfilingResult model."""
    profile = ProfilingResult(
        test_id="test_add",
        total_time=10.0,
        generation_time=2.0,
        execution_time=7.0,
        shrinking_time=1.0,
        examples_per_second=10.0
    )
    assert profile.total_time == 10.0
    assert profile.examples_per_second == 10.0
    print("✓ ProfilingResult works correctly")


def test_error_handling():
    """Test error handling models."""
    context = ErrorContext(
        error_category="configuration",
        test_id="test_add",
        function_name="execute_test"
    )
    
    formatted = FormattedError(
        title="Configuration Error",
        description="Invalid timeout value",
        severity="error",
        suggested_fixes=["Use a positive timeout value"]
    )
    
    response = ErrorResponse(
        formatted_error=formatted,
        retry_possible=True
    )
    
    assert context.error_category == "configuration"
    assert formatted.severity == "error"
    assert response.retry_possible
    print("✓ Error handling models work correctly")


def test_json_serialization():
    """Test that models can be serialized to JSON."""
    config = TestConfig(num_examples=50, seed=123)
    json_data = config.model_dump()
    assert json_data["num_examples"] == 50
    assert json_data["seed"] == 123
    
    # Test round-trip
    config2 = TestConfig(**json_data)
    assert config2.num_examples == 50
    assert config2.seed == 123
    print("✓ JSON serialization works correctly")


if __name__ == "__main__":
    print("Testing data models...\n")
    
    test_enums()
    test_type_annotation()
    test_constraints()
    test_parameter()
    test_function_signature()
    test_strategy()
    test_property_test()
    test_test_config()
    test_counterexample()
    test_test_result()
    test_coverage_report()
    test_property_invariant()
    test_optimization_suggestion()
    test_profiling_result()
    test_error_handling()
    test_json_serialization()
    
    print("\n✅ All model tests passed!")
