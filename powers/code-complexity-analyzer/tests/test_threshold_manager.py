"""Unit tests for ThresholdManager class.

Tests the threshold management functionality including setting, getting,
and checking thresholds with support for global, language-specific, and
project-specific configurations.
"""

import pytest
from src.core.threshold_manager import ThresholdManager


class TestThresholdManagerBasics:
    """Test basic threshold manager functionality."""
    
    def test_initialization_with_defaults(self):
        """Test that manager initializes with default values."""
        manager = ThresholdManager()
        
        assert manager.get_threshold("cyclomatic") == 10
        assert manager.get_threshold("cognitive") == 15
    
    def test_set_global_cyclomatic_threshold(self):
        """Test setting global cyclomatic complexity threshold."""
        manager = ThresholdManager()
        manager.set_threshold("cyclomatic", 15)
        
        assert manager.get_threshold("cyclomatic") == 15
    
    def test_set_global_cognitive_threshold(self):
        """Test setting global cognitive complexity threshold."""
        manager = ThresholdManager()
        manager.set_threshold("cognitive", 20)
        
        assert manager.get_threshold("cognitive") == 20
    
    def test_invalid_metric_type_raises_error(self):
        """Test that invalid metric type raises ValueError."""
        manager = ThresholdManager()
        
        with pytest.raises(ValueError, match="Invalid metric type"):
            manager.set_threshold("invalid", 10)
    
    def test_negative_threshold_raises_error(self):
        """Test that negative threshold value raises ValueError."""
        manager = ThresholdManager()
        
        with pytest.raises(ValueError, match="must be positive"):
            manager.set_threshold("cyclomatic", -5)
    
    def test_zero_threshold_raises_error(self):
        """Test that zero threshold value raises ValueError."""
        manager = ThresholdManager()
        
        with pytest.raises(ValueError, match="must be positive"):
            manager.set_threshold("cyclomatic", 0)


class TestLanguageSpecificThresholds:
    """Test language-specific threshold functionality."""
    
    def test_set_language_specific_threshold(self):
        """Test setting language-specific threshold."""
        manager = ThresholdManager()
        manager.set_threshold("cyclomatic", 8, scope="language", language="python")
        
        assert manager.get_threshold("cyclomatic", language="python") == 8
        assert manager.get_threshold("cyclomatic") == 10  # Global unchanged
    
    def test_language_specific_overrides_global(self):
        """Test that language-specific threshold overrides global."""
        manager = ThresholdManager()
        manager.set_threshold("cyclomatic", 15, scope="global")
        manager.set_threshold("cyclomatic", 8, scope="language", language="python")
        
        assert manager.get_threshold("cyclomatic", language="python") == 8
        assert manager.get_threshold("cyclomatic", language="javascript") == 15
    
    def test_multiple_language_thresholds(self):
        """Test setting thresholds for multiple languages."""
        manager = ThresholdManager()
        manager.set_threshold("cyclomatic", 8, scope="language", language="python")
        manager.set_threshold("cyclomatic", 12, scope="language", language="javascript")
        manager.set_threshold("cognitive", 10, scope="language", language="python")
        
        assert manager.get_threshold("cyclomatic", language="python") == 8
        assert manager.get_threshold("cyclomatic", language="javascript") == 12
        assert manager.get_threshold("cognitive", language="python") == 10
        assert manager.get_threshold("cognitive", language="javascript") == 15  # Default
    
    def test_language_scope_without_language_raises_error(self):
        """Test that language scope without language parameter raises error."""
        manager = ThresholdManager()
        
        with pytest.raises(ValueError, match="Language parameter is required"):
            manager.set_threshold("cyclomatic", 8, scope="language")


class TestProjectSpecificThresholds:
    """Test project-specific threshold functionality."""
    
    def test_set_project_specific_threshold(self):
        """Test setting project-specific threshold."""
        manager = ThresholdManager()
        manager.set_threshold("cyclomatic", 5, scope="project", project="my_project")
        
        assert manager.get_threshold("cyclomatic", project="my_project") == 5
        assert manager.get_threshold("cyclomatic") == 10  # Global unchanged
    
    def test_project_specific_overrides_language(self):
        """Test that project-specific threshold overrides language-specific."""
        manager = ThresholdManager()
        manager.set_threshold("cyclomatic", 15, scope="global")
        manager.set_threshold("cyclomatic", 8, scope="language", language="python")
        manager.set_threshold("cyclomatic", 5, scope="project", project="my_project")
        
        # Project-specific has highest priority
        assert manager.get_threshold("cyclomatic", language="python", project="my_project") == 5
        # Language-specific without project
        assert manager.get_threshold("cyclomatic", language="python") == 8
        # Global without language or project
        assert manager.get_threshold("cyclomatic") == 15
    
    def test_project_scope_without_project_raises_error(self):
        """Test that project scope without project parameter raises error."""
        manager = ThresholdManager()
        
        with pytest.raises(ValueError, match="Project parameter is required"):
            manager.set_threshold("cyclomatic", 5, scope="project")


class TestThresholdChecking:
    """Test threshold violation checking."""
    
    def test_check_threshold_below(self):
        """Test checking value below threshold."""
        manager = ThresholdManager()
        manager.set_threshold("cyclomatic", 10)
        
        assert manager.check_threshold("cyclomatic", 5) is False
    
    def test_check_threshold_equal(self):
        """Test checking value equal to threshold."""
        manager = ThresholdManager()
        manager.set_threshold("cyclomatic", 10)
        
        # Equal to threshold should not exceed
        assert manager.check_threshold("cyclomatic", 10) is False
    
    def test_check_threshold_above(self):
        """Test checking value above threshold."""
        manager = ThresholdManager()
        manager.set_threshold("cyclomatic", 10)
        
        assert manager.check_threshold("cyclomatic", 15) is True
    
    def test_check_threshold_with_language(self):
        """Test checking threshold with language-specific value."""
        manager = ThresholdManager()
        manager.set_threshold("cyclomatic", 10, scope="global")
        manager.set_threshold("cyclomatic", 5, scope="language", language="python")
        
        # Should use language-specific threshold
        assert manager.check_threshold("cyclomatic", 7, language="python") is True
        # Should use global threshold
        assert manager.check_threshold("cyclomatic", 7, language="javascript") is False
    
    def test_check_threshold_with_project(self):
        """Test checking threshold with project-specific value."""
        manager = ThresholdManager()
        manager.set_threshold("cyclomatic", 10, scope="global")
        manager.set_threshold("cyclomatic", 5, scope="language", language="python")
        manager.set_threshold("cyclomatic", 3, scope="project", project="strict_project")
        
        # Should use project-specific threshold (highest priority)
        assert manager.check_threshold("cyclomatic", 4, language="python", project="strict_project") is True
        # Should use language-specific threshold
        assert manager.check_threshold("cyclomatic", 4, language="python") is False
    
    def test_check_threshold_negative_value_raises_error(self):
        """Test that checking negative value raises error."""
        manager = ThresholdManager()
        
        with pytest.raises(ValueError, match="cannot be negative"):
            manager.check_threshold("cyclomatic", -5)
    
    def test_check_threshold_invalid_metric_raises_error(self):
        """Test that checking invalid metric raises error."""
        manager = ThresholdManager()
        
        with pytest.raises(ValueError, match="Invalid metric type"):
            manager.check_threshold("invalid", 10)


class TestGetAllThresholds:
    """Test retrieving all configured thresholds."""
    
    def test_get_all_thresholds_defaults(self):
        """Test getting all thresholds with only defaults."""
        manager = ThresholdManager()
        all_thresholds = manager.get_all_thresholds()
        
        assert all_thresholds["global"]["cyclomatic"] == 10
        assert all_thresholds["global"]["cognitive"] == 15
        assert all_thresholds["language"] == {}
        assert all_thresholds["project"] == {}
    
    def test_get_all_thresholds_with_language(self):
        """Test getting all thresholds with language-specific values."""
        manager = ThresholdManager()
        manager.set_threshold("cyclomatic", 8, scope="language", language="python")
        manager.set_threshold("cognitive", 12, scope="language", language="javascript")
        
        all_thresholds = manager.get_all_thresholds()
        
        assert all_thresholds["language"]["python"]["cyclomatic"] == 8
        assert all_thresholds["language"]["javascript"]["cognitive"] == 12
    
    def test_get_all_thresholds_with_project(self):
        """Test getting all thresholds with project-specific values."""
        manager = ThresholdManager()
        manager.set_threshold("cyclomatic", 5, scope="project", project="strict")
        
        all_thresholds = manager.get_all_thresholds()
        
        assert all_thresholds["project"]["strict"]["cyclomatic"] == 5
    
    def test_get_all_thresholds_complete(self):
        """Test getting all thresholds with all scope types."""
        manager = ThresholdManager()
        manager.set_threshold("cyclomatic", 12, scope="global")
        manager.set_threshold("cognitive", 18, scope="global")
        manager.set_threshold("cyclomatic", 8, scope="language", language="python")
        manager.set_threshold("cyclomatic", 5, scope="project", project="strict")
        
        all_thresholds = manager.get_all_thresholds()
        
        assert all_thresholds["global"]["cyclomatic"] == 12
        assert all_thresholds["global"]["cognitive"] == 18
        assert all_thresholds["language"]["python"]["cyclomatic"] == 8
        assert all_thresholds["project"]["strict"]["cyclomatic"] == 5


class TestResetToDefaults:
    """Test resetting thresholds to default values."""
    
    def test_reset_clears_all_custom_thresholds(self):
        """Test that reset clears all custom thresholds."""
        manager = ThresholdManager()
        manager.set_threshold("cyclomatic", 20, scope="global")
        manager.set_threshold("cyclomatic", 8, scope="language", language="python")
        manager.set_threshold("cognitive", 5, scope="project", project="strict")
        
        manager.reset_to_defaults()
        
        assert manager.get_threshold("cyclomatic") == 10
        assert manager.get_threshold("cognitive") == 15
        assert manager.get_threshold("cyclomatic", language="python") == 10
        assert manager.get_threshold("cognitive", project="strict") == 15
    
    def test_reset_restores_default_values(self):
        """Test that reset restores default values."""
        manager = ThresholdManager()
        manager.set_threshold("cyclomatic", 100)
        manager.set_threshold("cognitive", 200)
        
        manager.reset_to_defaults()
        
        all_thresholds = manager.get_all_thresholds()
        assert all_thresholds["global"]["cyclomatic"] == 10
        assert all_thresholds["global"]["cognitive"] == 15
        assert all_thresholds["language"] == {}
        assert all_thresholds["project"] == {}


class TestEdgeCases:
    """Test edge cases and boundary conditions."""
    
    def test_very_large_threshold_value(self):
        """Test setting very large threshold value."""
        manager = ThresholdManager()
        manager.set_threshold("cyclomatic", 1000000)
        
        assert manager.get_threshold("cyclomatic") == 1000000
        assert manager.check_threshold("cyclomatic", 999999) is False
        assert manager.check_threshold("cyclomatic", 1000001) is True
    
    def test_fractional_threshold_value(self):
        """Test setting fractional threshold value."""
        manager = ThresholdManager()
        manager.set_threshold("cyclomatic", 10.5)
        
        assert manager.get_threshold("cyclomatic") == 10.5
        assert manager.check_threshold("cyclomatic", 10.4) is False
        assert manager.check_threshold("cyclomatic", 10.6) is True
    
    def test_invalid_scope_raises_error(self):
        """Test that invalid scope raises error."""
        manager = ThresholdManager()
        
        with pytest.raises(ValueError, match="Invalid scope"):
            manager.set_threshold("cyclomatic", 10, scope="invalid")
    
    def test_get_threshold_invalid_metric_raises_error(self):
        """Test that getting invalid metric raises error."""
        manager = ThresholdManager()
        
        with pytest.raises(ValueError, match="Invalid metric type"):
            manager.get_threshold("invalid")
    
    def test_multiple_updates_to_same_threshold(self):
        """Test updating the same threshold multiple times."""
        manager = ThresholdManager()
        
        manager.set_threshold("cyclomatic", 10)
        assert manager.get_threshold("cyclomatic") == 10
        
        manager.set_threshold("cyclomatic", 15)
        assert manager.get_threshold("cyclomatic") == 15
        
        manager.set_threshold("cyclomatic", 5)
        assert manager.get_threshold("cyclomatic") == 5
