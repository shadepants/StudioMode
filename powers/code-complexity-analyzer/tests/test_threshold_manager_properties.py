"""Property-based tests for ThresholdManager class.

Feature: code-complexity-analyzer
Tests universal properties that should hold for all valid inputs.

These tests validate:
- Property 8: Threshold Round-Trip (Requirements 3.1, 3.2, 3.5)
- Property 9: Threshold Violation Detection (Requirements 3.3)
"""

from hypothesis import given, strategies as st, assume
import pytest

from src.core.threshold_manager import ThresholdManager


# Strategies for generating test data

@st.composite
def metric_type(draw):
    """Generate valid metric types."""
    return draw(st.sampled_from(["cyclomatic", "cognitive"]))


@st.composite
def threshold_value(draw):
    """Generate valid threshold values (positive numbers)."""
    return draw(st.floats(min_value=0.1, max_value=1000.0, allow_nan=False, allow_infinity=False))


@st.composite
def complexity_value(draw):
    """Generate valid complexity values (non-negative)."""
    return draw(st.floats(min_value=0.0, max_value=2000.0, allow_nan=False, allow_infinity=False))


@st.composite
def language_name(draw):
    """Generate language names."""
    return draw(st.sampled_from(["python", "javascript", "typescript", "java", "csharp", "go", "ruby", "php"]))


@st.composite
def project_name(draw):
    """Generate project names."""
    return draw(st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd"), whitelist_characters="_-")))


# Property Tests

class TestThresholdRoundTrip:
    """Property 8: Threshold Round-Trip
    
    For any complexity metric type (cyclomatic or cognitive) and threshold value,
    setting the threshold then retrieving it SHALL return the same value.
    
    Validates: Requirements 3.1, 3.2, 3.5
    """
    
    @given(
        metric=metric_type(),
        value=threshold_value()
    )
    def test_global_threshold_round_trip(self, metric, value):
        """
        Feature: code-complexity-analyzer
        Property 8: Threshold Round-Trip
        
        Setting a global threshold and retrieving it returns the same value.
        """
        manager = ThresholdManager()
        
        # Set threshold
        manager.set_threshold(metric, value, scope="global")
        
        # Get threshold
        retrieved = manager.get_threshold(metric)
        
        # Should match (within floating point precision)
        assert abs(retrieved - value) < 1e-9, f"Expected {value}, got {retrieved}"
    
    @given(
        metric=metric_type(),
        value=threshold_value(),
        language=language_name()
    )
    def test_language_threshold_round_trip(self, metric, value, language):
        """
        Feature: code-complexity-analyzer
        Property 8: Threshold Round-Trip
        
        Setting a language-specific threshold and retrieving it returns the same value.
        """
        manager = ThresholdManager()
        
        # Set language-specific threshold
        manager.set_threshold(metric, value, scope="language", language=language)
        
        # Get threshold for that language
        retrieved = manager.get_threshold(metric, language=language)
        
        # Should match
        assert abs(retrieved - value) < 1e-9, f"Expected {value}, got {retrieved}"
    
    @given(
        metric=metric_type(),
        value=threshold_value(),
        project=project_name()
    )
    def test_project_threshold_round_trip(self, metric, value, project):
        """
        Feature: code-complexity-analyzer
        Property 8: Threshold Round-Trip
        
        Setting a project-specific threshold and retrieving it returns the same value.
        """
        assume(len(project) > 0)  # Ensure non-empty project name
        
        manager = ThresholdManager()
        
        # Set project-specific threshold
        manager.set_threshold(metric, value, scope="project", project=project)
        
        # Get threshold for that project
        retrieved = manager.get_threshold(metric, project=project)
        
        # Should match
        assert abs(retrieved - value) < 1e-9, f"Expected {value}, got {retrieved}"
    
    @given(
        metric=metric_type(),
        global_value=threshold_value(),
        language_value=threshold_value(),
        language=language_name()
    )
    def test_language_overrides_global(self, metric, global_value, language_value, language):
        """
        Feature: code-complexity-analyzer
        Property 8: Threshold Round-Trip
        
        Language-specific thresholds override global thresholds.
        """
        assume(abs(global_value - language_value) > 0.1)  # Ensure they're different
        
        manager = ThresholdManager()
        
        # Set global threshold
        manager.set_threshold(metric, global_value, scope="global")
        
        # Set language-specific threshold
        manager.set_threshold(metric, language_value, scope="language", language=language)
        
        # Get threshold with language should return language-specific value
        retrieved_with_lang = manager.get_threshold(metric, language=language)
        assert abs(retrieved_with_lang - language_value) < 1e-9
        
        # Get threshold without language should return global value
        retrieved_global = manager.get_threshold(metric)
        assert abs(retrieved_global - global_value) < 1e-9
    
    @given(
        metric=metric_type(),
        global_value=threshold_value(),
        language_value=threshold_value(),
        project_value=threshold_value(),
        language=language_name(),
        project=project_name()
    )
    def test_project_overrides_all(self, metric, global_value, language_value, project_value, language, project):
        """
        Feature: code-complexity-analyzer
        Property 8: Threshold Round-Trip
        
        Project-specific thresholds override both language-specific and global thresholds.
        """
        assume(len(project) > 0)
        assume(abs(global_value - project_value) > 0.1)
        assume(abs(language_value - project_value) > 0.1)
        
        manager = ThresholdManager()
        
        # Set all three levels
        manager.set_threshold(metric, global_value, scope="global")
        manager.set_threshold(metric, language_value, scope="language", language=language)
        manager.set_threshold(metric, project_value, scope="project", project=project)
        
        # Get threshold with project should return project-specific value
        retrieved = manager.get_threshold(metric, language=language, project=project)
        assert abs(retrieved - project_value) < 1e-9


class TestThresholdViolationDetection:
    """Property 9: Threshold Violation Detection
    
    For any configured threshold and set of complexity values,
    all values exceeding the threshold SHALL be flagged as violations.
    
    Validates: Requirements 3.3
    """
    
    @given(
        metric=metric_type(),
        threshold=threshold_value(),
        value=complexity_value()
    )
    def test_violation_detection_correctness(self, metric, threshold, value):
        """
        Feature: code-complexity-analyzer
        Property 9: Threshold Violation Detection
        
        Values exceeding threshold are correctly identified as violations.
        """
        manager = ThresholdManager()
        manager.set_threshold(metric, threshold)
        
        exceeds = manager.check_threshold(metric, value)
        
        # Should exceed if and only if value > threshold
        if value > threshold:
            assert exceeds is True, f"Value {value} should exceed threshold {threshold}"
        else:
            assert exceeds is False, f"Value {value} should not exceed threshold {threshold}"
    
    @given(
        metric=metric_type(),
        threshold=threshold_value(),
        values=st.lists(complexity_value(), min_size=1, max_size=50)
    )
    def test_multiple_values_violation_detection(self, metric, threshold, values):
        """
        Feature: code-complexity-analyzer
        Property 9: Threshold Violation Detection
        
        All values in a list are correctly classified as violations or not.
        """
        manager = ThresholdManager()
        manager.set_threshold(metric, threshold)
        
        for value in values:
            exceeds = manager.check_threshold(metric, value)
            expected = value > threshold
            assert exceeds == expected, f"Value {value} vs threshold {threshold}: expected {expected}, got {exceeds}"
    
    @given(
        metric=metric_type(),
        global_threshold=threshold_value(),
        language_threshold=threshold_value(),
        value=complexity_value(),
        language=language_name()
    )
    def test_violation_detection_with_language_override(self, metric, global_threshold, language_threshold, value, language):
        """
        Feature: code-complexity-analyzer
        Property 9: Threshold Violation Detection
        
        Violation detection uses language-specific threshold when available.
        """
        assume(abs(global_threshold - language_threshold) > 0.1)  # Ensure they're different
        
        manager = ThresholdManager()
        manager.set_threshold(metric, global_threshold, scope="global")
        manager.set_threshold(metric, language_threshold, scope="language", language=language)
        
        # Check with language should use language-specific threshold
        exceeds_with_lang = manager.check_threshold(metric, value, language=language)
        expected_with_lang = value > language_threshold
        assert exceeds_with_lang == expected_with_lang
        
        # Check without language should use global threshold
        exceeds_global = manager.check_threshold(metric, value)
        expected_global = value > global_threshold
        assert exceeds_global == expected_global
    
    @given(
        metric=metric_type(),
        threshold=threshold_value()
    )
    def test_boundary_value_not_violation(self, metric, threshold):
        """
        Feature: code-complexity-analyzer
        Property 9: Threshold Violation Detection
        
        A value exactly equal to the threshold is NOT a violation.
        """
        manager = ThresholdManager()
        manager.set_threshold(metric, threshold)
        
        # Value equal to threshold should not exceed
        exceeds = manager.check_threshold(metric, threshold)
        assert exceeds is False, f"Value equal to threshold {threshold} should not be a violation"
    
    @given(
        metric=metric_type(),
        threshold=threshold_value(),
        epsilon=st.floats(min_value=0.001, max_value=1.0)
    )
    def test_just_above_threshold_is_violation(self, metric, threshold, epsilon):
        """
        Feature: code-complexity-analyzer
        Property 9: Threshold Violation Detection
        
        A value just above the threshold IS a violation.
        """
        manager = ThresholdManager()
        manager.set_threshold(metric, threshold)
        
        # Value slightly above threshold should exceed
        value = threshold + epsilon
        exceeds = manager.check_threshold(metric, value)
        assert exceeds is True, f"Value {value} just above threshold {threshold} should be a violation"
    
    @given(
        metric=metric_type(),
        threshold=threshold_value(),
        epsilon=st.floats(min_value=0.001, max_value=1.0)
    )
    def test_just_below_threshold_not_violation(self, metric, threshold, epsilon):
        """
        Feature: code-complexity-analyzer
        Property 9: Threshold Violation Detection
        
        A value just below the threshold is NOT a violation.
        """
        assume(threshold > epsilon)  # Ensure we don't go negative
        
        manager = ThresholdManager()
        manager.set_threshold(metric, threshold)
        
        # Value slightly below threshold should not exceed
        value = threshold - epsilon
        exceeds = manager.check_threshold(metric, value)
        assert exceeds is False, f"Value {value} just below threshold {threshold} should not be a violation"


class TestThresholdConsistency:
    """Additional property tests for threshold consistency."""
    
    @given(
        metric=metric_type(),
        value1=threshold_value(),
        value2=threshold_value()
    )
    def test_last_set_wins(self, metric, value1, value2):
        """
        Feature: code-complexity-analyzer
        Property: Last Set Wins
        
        Setting a threshold multiple times, the last value should be used.
        """
        assume(abs(value1 - value2) > 0.1)  # Ensure they're different
        
        manager = ThresholdManager()
        
        # Set first value
        manager.set_threshold(metric, value1)
        assert abs(manager.get_threshold(metric) - value1) < 1e-9
        
        # Set second value
        manager.set_threshold(metric, value2)
        assert abs(manager.get_threshold(metric) - value2) < 1e-9
    
    @given(
        cyclomatic_threshold=threshold_value(),
        cognitive_threshold=threshold_value()
    )
    def test_metrics_independent(self, cyclomatic_threshold, cognitive_threshold):
        """
        Feature: code-complexity-analyzer
        Property: Metrics Independence
        
        Setting cyclomatic threshold does not affect cognitive threshold and vice versa.
        """
        manager = ThresholdManager()
        
        # Set both thresholds
        manager.set_threshold("cyclomatic", cyclomatic_threshold)
        manager.set_threshold("cognitive", cognitive_threshold)
        
        # Both should be retrievable independently
        assert abs(manager.get_threshold("cyclomatic") - cyclomatic_threshold) < 1e-9
        assert abs(manager.get_threshold("cognitive") - cognitive_threshold) < 1e-9
    
    @given(
        metric=metric_type(),
        value=threshold_value(),
        language1=language_name(),
        language2=language_name()
    )
    def test_languages_independent(self, metric, value, language1, language2):
        """
        Feature: code-complexity-analyzer
        Property: Languages Independence
        
        Setting threshold for one language does not affect other languages.
        """
        assume(language1 != language2)
        
        manager = ThresholdManager()
        
        # Set threshold for language1
        manager.set_threshold(metric, value, scope="language", language=language1)
        
        # language1 should have the custom threshold
        assert abs(manager.get_threshold(metric, language=language1) - value) < 1e-9
        
        # language2 should still use default
        default = manager.DEFAULT_CYCLOMATIC if metric == "cyclomatic" else manager.DEFAULT_COGNITIVE
        assert abs(manager.get_threshold(metric, language=language2) - default) < 1e-9
