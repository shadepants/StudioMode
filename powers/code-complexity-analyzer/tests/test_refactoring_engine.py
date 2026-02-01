"""Unit tests for RefactoringEngine.

Tests the refactoring suggestion generation functionality including:
- Suggestion generation for functions exceeding thresholds
- Issue identification (cyclomatic, cognitive, nesting, parameters, length)
- Actionable recommendation generation
- Priority calculation
- Impact estimation
- No suggestions for functions below thresholds

Validates: Requirements 4.1-4.5
"""

import pytest
from src.core.refactoring_engine import RefactoringEngine
from src.core.threshold_manager import ThresholdManager
from src.models.complexity import FunctionComplexity


class TestRefactoringEngine:
    """Test suite for RefactoringEngine class."""
    
    @pytest.fixture
    def threshold_manager(self):
        """Create a ThresholdManager with default thresholds."""
        return ThresholdManager()
    
    @pytest.fixture
    def engine(self, threshold_manager):
        """Create a RefactoringEngine instance."""
        return RefactoringEngine(threshold_manager)
    
    @pytest.fixture
    def simple_function(self):
        """Create a simple function below all thresholds."""
        return FunctionComplexity(
            name="simple_func",
            line_number=10,
            cyclomatic_complexity=3,
            cognitive_complexity=5,
            parameters_count=2,
            lines_of_code=15,
            nesting_depth=1,
            file_path="test.py",
            language="python",
        )
    
    @pytest.fixture
    def complex_function(self):
        """Create a complex function exceeding multiple thresholds."""
        return FunctionComplexity(
            name="complex_func",
            line_number=50,
            cyclomatic_complexity=25,
            cognitive_complexity=30,
            parameters_count=8,
            lines_of_code=100,
            nesting_depth=5,
            file_path="test.py",
            language="python",
        )
    
    def test_no_suggestions_for_simple_function(self, engine, simple_function):
        """Test that no suggestions are generated for functions below thresholds.
        
        Validates: Requirement 4.5
        """
        suggestion = engine.suggest_refactoring(simple_function)
        assert suggestion is None
    
    def test_suggestions_for_high_cyclomatic(self, engine, threshold_manager):
        """Test suggestion generation for high cyclomatic complexity.
        
        Validates: Requirements 4.1, 4.2, 4.3
        """
        function = FunctionComplexity(
            name="high_cyclomatic",
            line_number=10,
            cyclomatic_complexity=20,  # Above default threshold of 10
            cognitive_complexity=5,
            parameters_count=2,
            lines_of_code=30,
            nesting_depth=2,
            file_path="test.py",
            language="python",
        )
        
        suggestion = engine.suggest_refactoring(function)
        
        assert suggestion is not None
        assert suggestion.function_name == "high_cyclomatic"
        assert "high_cyclomatic_complexity" in suggestion.complexity_issues
        assert len(suggestion.suggestions) > 0
        assert any("branching" in s.lower() for s in suggestion.suggestions)
    
    def test_suggestions_for_high_cognitive(self, engine):
        """Test suggestion generation for high cognitive complexity.
        
        Validates: Requirements 4.1, 4.2, 4.3
        """
        function = FunctionComplexity(
            name="high_cognitive",
            line_number=10,
            cyclomatic_complexity=5,
            cognitive_complexity=25,  # Above default threshold of 15
            parameters_count=2,
            lines_of_code=30,
            nesting_depth=2,
            file_path="test.py",
            language="python",
        )
        
        suggestion = engine.suggest_refactoring(function)
        
        assert suggestion is not None
        assert "high_cognitive_complexity" in suggestion.complexity_issues
        assert any("readability" in s.lower() or "helper" in s.lower() for s in suggestion.suggestions)
    
    def test_suggestions_for_deep_nesting(self, engine):
        """Test suggestion generation for deep nesting.
        
        Validates: Requirements 4.1, 4.2, 4.3
        """
        function = FunctionComplexity(
            name="deep_nested",
            line_number=10,
            cyclomatic_complexity=15,
            cognitive_complexity=20,
            parameters_count=2,
            lines_of_code=30,
            nesting_depth=5,  # Above threshold of 3
            file_path="test.py",
            language="python",
        )
        
        suggestion = engine.suggest_refactoring(function)
        
        assert suggestion is not None
        assert "deep_nesting" in suggestion.complexity_issues
        assert any("guard" in s.lower() or "nesting" in s.lower() for s in suggestion.suggestions)
    
    def test_suggestions_for_too_many_parameters(self, engine):
        """Test suggestion generation for too many parameters.
        
        Validates: Requirements 4.1, 4.2, 4.3
        """
        function = FunctionComplexity(
            name="many_params",
            line_number=10,
            cyclomatic_complexity=15,
            cognitive_complexity=20,
            parameters_count=8,  # Above threshold of 5
            lines_of_code=30,
            nesting_depth=2,
            file_path="test.py",
            language="python",
        )
        
        suggestion = engine.suggest_refactoring(function)
        
        assert suggestion is not None
        assert "too_many_parameters" in suggestion.complexity_issues
        assert any("parameter" in s.lower() for s in suggestion.suggestions)
    
    def test_suggestions_for_long_function(self, engine):
        """Test suggestion generation for long functions.
        
        Validates: Requirements 4.1, 4.2, 4.3
        """
        function = FunctionComplexity(
            name="long_func",
            line_number=10,
            cyclomatic_complexity=15,
            cognitive_complexity=20,
            parameters_count=3,
            lines_of_code=100,  # Above threshold of 50
            nesting_depth=2,
            file_path="test.py",
            language="python",
        )
        
        suggestion = engine.suggest_refactoring(function)
        
        assert suggestion is not None
        assert "long_function" in suggestion.complexity_issues
        assert any("split" in s.lower() or "responsibility" in s.lower() for s in suggestion.suggestions)
    
    def test_multiple_issues_identified(self, engine, complex_function):
        """Test that multiple complexity issues are identified.
        
        Validates: Requirements 4.2, 4.4
        """
        suggestion = engine.suggest_refactoring(complex_function)
        
        assert suggestion is not None
        assert len(suggestion.complexity_issues) >= 3
        assert "high_cyclomatic_complexity" in suggestion.complexity_issues
        assert "high_cognitive_complexity" in suggestion.complexity_issues
        assert "deep_nesting" in suggestion.complexity_issues
    
    def test_priority_high_for_severe_issues(self, engine, complex_function):
        """Test that high priority is assigned to severe complexity issues.
        
        Validates: Requirement 4.4
        """
        suggestion = engine.suggest_refactoring(complex_function)
        
        assert suggestion is not None
        assert suggestion.priority == "high"
    
    def test_priority_medium_for_moderate_issues(self, engine):
        """Test that medium priority is assigned to moderate issues.
        
        Validates: Requirement 4.4
        """
        function = FunctionComplexity(
            name="moderate_func",
            line_number=10,
            cyclomatic_complexity=15,  # Moderately above threshold
            cognitive_complexity=20,
            parameters_count=3,
            lines_of_code=30,
            nesting_depth=2,
            file_path="test.py",
            language="python",
        )
        
        suggestion = engine.suggest_refactoring(function)
        
        assert suggestion is not None
        assert suggestion.priority == "medium"
    
    def test_priority_low_for_minor_issues(self, engine):
        """Test that low priority is assigned to minor issues.
        
        Validates: Requirement 4.4
        """
        function = FunctionComplexity(
            name="minor_func",
            line_number=10,
            cyclomatic_complexity=11,  # Just above threshold
            cognitive_complexity=10,
            parameters_count=3,
            lines_of_code=30,
            nesting_depth=2,
            file_path="test.py",
            language="python",
        )
        
        suggestion = engine.suggest_refactoring(function)
        
        assert suggestion is not None
        assert suggestion.priority == "low"
    
    def test_estimated_impact_included(self, engine, complex_function):
        """Test that estimated impact is included in suggestions.
        
        Validates: Requirement 4.3
        """
        suggestion = engine.suggest_refactoring(complex_function)
        
        assert suggestion is not None
        assert suggestion.estimated_impact is not None
        assert "impact" in suggestion.estimated_impact.lower()
        assert "%" in suggestion.estimated_impact
    
    def test_suggestions_are_actionable(self, engine, complex_function):
        """Test that suggestions are actionable and specific.
        
        Validates: Requirement 4.3
        """
        suggestion = engine.suggest_refactoring(complex_function)
        
        assert suggestion is not None
        assert len(suggestion.suggestions) > 0
        
        # Check that suggestions contain actionable verbs or patterns
        actionable_patterns = ["extract", "reduce", "simplify", "split", "break", "use", "consider", "apply", "group", "evaluate"]
        for sug in suggestion.suggestions:
            assert any(pattern in sug.lower() for pattern in actionable_patterns), f"Suggestion '{sug}' does not contain actionable pattern"
    
    def test_batch_suggestions(self, engine, simple_function, complex_function):
        """Test batch suggestion generation for multiple functions.
        
        Validates: Requirements 4.1, 4.5
        """
        functions = [simple_function, complex_function]
        suggestions = engine.suggest_refactoring_batch(functions)
        
        # Only complex function should have suggestions
        assert len(suggestions) == 1
        assert suggestions[0].function_name == "complex_func"
    
    def test_language_specific_thresholds(self, threshold_manager):
        """Test that language-specific thresholds are respected.
        
        Validates: Requirements 4.1, 3.1
        """
        # Set stricter threshold for Python
        threshold_manager.set_threshold("cyclomatic", 5, scope="language", language="python")
        engine = RefactoringEngine(threshold_manager)
        
        function = FunctionComplexity(
            name="test_func",
            line_number=10,
            cyclomatic_complexity=8,  # Above Python threshold of 5
            cognitive_complexity=10,
            parameters_count=2,
            lines_of_code=20,
            nesting_depth=2,
            file_path="test.py",
            language="python",
        )
        
        suggestion = engine.suggest_refactoring(function)
        
        assert suggestion is not None
        assert "high_cyclomatic_complexity" in suggestion.complexity_issues
    
    def test_suggestion_data_model_valid(self, engine, complex_function):
        """Test that generated suggestions conform to RefactoringSuggestion model.
        
        Validates: Requirements 4.1, 4.2, 4.3
        """
        suggestion = engine.suggest_refactoring(complex_function)
        
        assert suggestion is not None
        assert suggestion.function_name == complex_function.name
        assert suggestion.file_path == complex_function.file_path
        assert len(suggestion.complexity_issues) > 0
        assert len(suggestion.suggestions) > 0
        assert suggestion.priority in ["high", "medium", "low"]
        assert suggestion.estimated_impact is not None
    
    def test_edge_case_exactly_at_threshold(self, engine):
        """Test behavior when complexity is exactly at threshold.
        
        Validates: Requirement 4.5
        """
        function = FunctionComplexity(
            name="at_threshold",
            line_number=10,
            cyclomatic_complexity=10,  # Exactly at default threshold
            cognitive_complexity=15,  # Exactly at default threshold
            parameters_count=2,
            lines_of_code=20,
            nesting_depth=2,
            file_path="test.py",
            language="python",
        )
        
        suggestion = engine.suggest_refactoring(function)
        
        # At threshold should not trigger suggestions (only exceeding triggers)
        assert suggestion is None
    
    def test_edge_case_one_above_threshold(self, engine):
        """Test behavior when complexity is one above threshold.
        
        Validates: Requirement 4.1
        """
        function = FunctionComplexity(
            name="one_above",
            line_number=10,
            cyclomatic_complexity=11,  # One above default threshold
            cognitive_complexity=10,
            parameters_count=2,
            lines_of_code=20,
            nesting_depth=2,
            file_path="test.py",
            language="python",
        )
        
        suggestion = engine.suggest_refactoring(function)
        
        # One above threshold should trigger suggestions
        assert suggestion is not None
        assert "high_cyclomatic_complexity" in suggestion.complexity_issues
    
    def test_empty_batch(self, engine):
        """Test batch processing with empty list."""
        suggestions = engine.suggest_refactoring_batch([])
        assert suggestions == []
    
    def test_all_simple_functions_batch(self, engine, simple_function):
        """Test batch processing with all simple functions."""
        functions = [simple_function, simple_function, simple_function]
        suggestions = engine.suggest_refactoring_batch(functions)
        assert suggestions == []
