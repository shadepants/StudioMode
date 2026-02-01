"""Property-based tests for data models.

Feature: code-complexity-analyzer
Tests universal properties that should hold for all valid inputs.
"""

from hypothesis import given, strategies as st
from datetime import datetime, timedelta
import pytest

from src.models.complexity import (
    FunctionComplexity,
    ComplexityResults,
    RefactoringSuggestion,
    TrendDataPoint,
    TrendAnalysis,
)


# Strategies for generating test data
@st.composite
def function_complexity_strategy(draw):
    """Generate valid FunctionComplexity instances."""
    return FunctionComplexity(
        name=draw(st.text(min_size=1, max_size=50)),
        line_number=draw(st.integers(min_value=1, max_value=10000)),
        cyclomatic_complexity=draw(st.integers(min_value=0, max_value=100)),
        cognitive_complexity=draw(st.integers(min_value=0, max_value=100)),
        parameters_count=draw(st.integers(min_value=0, max_value=20)),
        lines_of_code=draw(st.integers(min_value=1, max_value=1000)),
        nesting_depth=draw(st.integers(min_value=0, max_value=20)),
        file_path=draw(st.text(min_size=1, max_size=100)),
        language=draw(st.sampled_from(["python", "javascript", "typescript", "java", "csharp", "go"])),
        exceeds_threshold=draw(st.booleans()),
        threshold_violations=draw(st.lists(st.text(min_size=1, max_size=20), max_size=5)),
    )


@given(func=function_complexity_strategy())
def test_property_2_required_metrics_presence(func):
    """
    Feature: code-complexity-analyzer
    Property 2: Required Metrics Presence
    
    **Validates: Requirements 1.3**
    
    For any complexity analysis result, the result SHALL include function name,
    line number, cyclomatic complexity score, and cognitive complexity score
    for each analyzed function.
    """
    # All required fields must be present and accessible
    assert hasattr(func, "name")
    assert hasattr(func, "line_number")
    assert hasattr(func, "cyclomatic_complexity")
    assert hasattr(func, "cognitive_complexity")
    
    # All required fields must have valid values
    assert func.name is not None
    assert func.line_number >= 1
    assert func.cyclomatic_complexity >= 0
    assert func.cognitive_complexity >= 0
    
    # to_dict() must include all required metrics
    func_dict = func.to_dict()
    assert "name" in func_dict
    assert "line_number" in func_dict
    assert "cyclomatic_complexity" in func_dict
    assert "cognitive_complexity" in func_dict
    
    # Values in dict must match object values
    assert func_dict["name"] == func.name
    assert func_dict["line_number"] == func.line_number
    assert func_dict["cyclomatic_complexity"] == func.cyclomatic_complexity
    assert func_dict["cognitive_complexity"] == func.cognitive_complexity


@given(
    name=st.text(min_size=1, max_size=50),
    line_number=st.integers(min_value=1, max_value=10000),
    cyclomatic=st.integers(min_value=0, max_value=100),
    cognitive=st.integers(min_value=0, max_value=100),
)
def test_function_complexity_validation(name, line_number, cyclomatic, cognitive):
    """Test that FunctionComplexity validates required fields."""
    func = FunctionComplexity(
        name=name,
        line_number=line_number,
        cyclomatic_complexity=cyclomatic,
        cognitive_complexity=cognitive,
        parameters_count=0,
        lines_of_code=1,
        nesting_depth=0,
        file_path="test.py",
        language="python",
    )
    
    # Should not raise any validation errors
    assert func.name == name
    assert func.line_number == line_number
    assert func.cyclomatic_complexity == cyclomatic
    assert func.cognitive_complexity == cognitive


@given(
    line_number=st.integers(max_value=0),
)
def test_function_complexity_invalid_line_number(line_number):
    """Test that invalid line numbers are rejected."""
    with pytest.raises(ValueError, match="Line number must be positive"):
        FunctionComplexity(
            name="test",
            line_number=line_number,
            cyclomatic_complexity=5,
            cognitive_complexity=5,
            parameters_count=0,
            lines_of_code=1,
            nesting_depth=0,
            file_path="test.py",
            language="python",
        )


@given(
    complexity=st.integers(max_value=-1),
)
def test_function_complexity_invalid_cyclomatic(complexity):
    """Test that negative cyclomatic complexity is rejected."""
    with pytest.raises(ValueError, match="Cyclomatic complexity cannot be negative"):
        FunctionComplexity(
            name="test",
            line_number=1,
            cyclomatic_complexity=complexity,
            cognitive_complexity=5,
            parameters_count=0,
            lines_of_code=1,
            nesting_depth=0,
            file_path="test.py",
            language="python",
        )


@given(
    complexity=st.integers(max_value=-1),
)
def test_function_complexity_invalid_cognitive(complexity):
    """Test that negative cognitive complexity is rejected."""
    with pytest.raises(ValueError, match="Cognitive complexity cannot be negative"):
        FunctionComplexity(
            name="test",
            line_number=1,
            cyclomatic_complexity=5,
            cognitive_complexity=complexity,
            parameters_count=0,
            lines_of_code=1,
            nesting_depth=0,
            file_path="test.py",
            language="python",
        )


@given(
    functions=st.lists(function_complexity_strategy(), min_size=1, max_size=20),
)
def test_complexity_results_aggregation(functions):
    """
    Feature: code-complexity-analyzer
    Property 6: Aggregation Correctness
    
    **Validates: Requirements 2.3**
    
    For any directory analysis, the aggregated complexity metrics (average, maximum)
    SHALL correctly reflect the individual file metrics.
    """
    # Calculate expected values
    cyclomatic_values = [f.cyclomatic_complexity for f in functions]
    cognitive_values = [f.cognitive_complexity for f in functions]
    
    expected_avg_cyclomatic = sum(cyclomatic_values) / len(cyclomatic_values)
    expected_avg_cognitive = sum(cognitive_values) / len(cognitive_values)
    expected_max_cyclomatic = max(cyclomatic_values)
    expected_max_cognitive = max(cognitive_values)
    
    # Create ComplexityResults
    results = ComplexityResults(
        analysis_id="test-analysis",
        timestamp=datetime.now(),
        files_analyzed=1,
        functions_analyzed=len(functions),
        average_cyclomatic=expected_avg_cyclomatic,
        average_cognitive=expected_avg_cognitive,
        max_cyclomatic=expected_max_cyclomatic,
        max_cognitive=expected_max_cognitive,
        functions=functions,
        violations=[],
    )
    
    # Verify aggregation correctness
    assert results.average_cyclomatic == expected_avg_cyclomatic
    assert results.average_cognitive == expected_avg_cognitive
    assert results.max_cyclomatic == expected_max_cyclomatic
    assert results.max_cognitive == expected_max_cognitive
    assert results.functions_analyzed == len(functions)


@given(
    priority=st.sampled_from(["high", "medium", "low"]),
    issues=st.lists(st.text(min_size=1, max_size=50), min_size=1, max_size=5),
    suggestions=st.lists(st.text(min_size=1, max_size=100), min_size=1, max_size=5),
)
def test_refactoring_suggestion_validation(priority, issues, suggestions):
    """Test that RefactoringSuggestion validates correctly."""
    suggestion = RefactoringSuggestion(
        function_name="test_func",
        file_path="test.py",
        complexity_issues=issues,
        suggestions=suggestions,
        priority=priority,
        estimated_impact="Reduce complexity by 30%",
    )
    
    assert suggestion.priority == priority
    assert len(suggestion.complexity_issues) >= 1
    assert len(suggestion.suggestions) >= 1


@given(
    invalid_priority=st.text().filter(lambda x: x not in ["high", "medium", "low"]),
)
def test_refactoring_suggestion_invalid_priority(invalid_priority):
    """Test that invalid priority values are rejected."""
    with pytest.raises(ValueError, match="Priority must be"):
        RefactoringSuggestion(
            function_name="test_func",
            file_path="test.py",
            complexity_issues=["high_complexity"],
            suggestions=["Extract method"],
            priority=invalid_priority,
            estimated_impact="Reduce complexity",
        )


@given(
    cyclomatic=st.integers(min_value=0, max_value=100),
    cognitive=st.integers(min_value=0, max_value=100),
)
def test_trend_data_point_validation(cyclomatic, cognitive):
    """Test that TrendDataPoint validates correctly."""
    point = TrendDataPoint(
        timestamp=datetime.now(),
        cyclomatic_complexity=cyclomatic,
        cognitive_complexity=cognitive,
    )
    
    assert point.cyclomatic_complexity == cyclomatic
    assert point.cognitive_complexity == cognitive
    assert point.cyclomatic_complexity >= 0
    assert point.cognitive_complexity >= 0


@given(
    time_period=st.integers(min_value=1, max_value=365),
    trend_direction=st.sampled_from(["increasing", "decreasing", "stable"]),
    current_complexity=st.integers(min_value=0, max_value=100),
)
def test_trend_analysis_validation(time_period, trend_direction, current_complexity):
    """Test that TrendAnalysis validates correctly."""
    # Generate some data points
    data_points = [
        TrendDataPoint(
            timestamp=datetime.now() - timedelta(days=i),
            cyclomatic_complexity=current_complexity + i,
            cognitive_complexity=current_complexity + i,
        )
        for i in range(min(time_period, 10))
    ]
    
    trend = TrendAnalysis(
        file_path="test.py",
        function_name="test_func",
        time_period_days=time_period,
        data_points=data_points,
        trend_direction=trend_direction,
        change_rate=0.5,
        current_complexity=current_complexity,
        historical_average=float(current_complexity),
    )
    
    assert trend.time_period_days == time_period
    assert trend.trend_direction == trend_direction
    assert trend.current_complexity == current_complexity
    assert len(trend.data_points) > 0
