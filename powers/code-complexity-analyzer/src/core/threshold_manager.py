"""Threshold management for complexity analysis.

This module provides the ThresholdManager class for managing complexity thresholds
with support for global, language-specific, and project-specific configurations.

Validates: Requirements 3.1-3.5 - Complexity threshold management
"""

from typing import Dict, Optional, Literal


ThresholdScope = Literal["global", "language", "project"]
MetricType = Literal["cyclomatic", "cognitive"]


class ThresholdManager:
    """Manages complexity thresholds with hierarchical configuration.
    
    Supports three levels of threshold configuration:
    1. Global thresholds (apply to all languages)
    2. Language-specific thresholds (override global for specific languages)
    3. Project-specific thresholds (override all others for specific projects)
    
    Default values:
    - Cyclomatic complexity: 10
    - Cognitive complexity: 15
    
    Validates: Requirements 3.1-3.5
    """
    
    # Default threshold values
    DEFAULT_CYCLOMATIC = 10
    DEFAULT_COGNITIVE = 15
    
    def __init__(self) -> None:
        """Initialize threshold manager with default values."""
        # Global thresholds
        self._global_thresholds: Dict[str, float] = {
            "cyclomatic": self.DEFAULT_CYCLOMATIC,
            "cognitive": self.DEFAULT_COGNITIVE,
        }
        
        # Language-specific thresholds: {language: {metric: value}}
        self._language_thresholds: Dict[str, Dict[str, float]] = {}
        
        # Project-specific thresholds: {project: {metric: value}}
        self._project_thresholds: Dict[str, Dict[str, float]] = {}
    
    def set_threshold(
        self,
        metric: MetricType,
        value: float,
        scope: ThresholdScope = "global",
        language: Optional[str] = None,
        project: Optional[str] = None,
    ) -> None:
        """Set a complexity threshold.
        
        Args:
            metric: The complexity metric type ("cyclomatic" or "cognitive")
            value: The threshold value (must be positive)
            scope: The scope of the threshold ("global", "language", or "project")
            language: The language for language-specific thresholds (required if scope="language")
            project: The project for project-specific thresholds (required if scope="project")
        
        Raises:
            ValueError: If metric is invalid, value is non-positive, or required parameters are missing
        
        Validates: Requirements 3.1, 3.2
        """
        # Validate metric type
        if metric not in ["cyclomatic", "cognitive"]:
            raise ValueError(f"Invalid metric type: {metric}. Must be 'cyclomatic' or 'cognitive'")
        
        # Validate threshold value
        if value <= 0:
            raise ValueError(f"Threshold value must be positive, got: {value}")
        
        # Validate scope
        if scope not in ["global", "language", "project"]:
            raise ValueError(f"Invalid scope: {scope}. Must be 'global', 'language', or 'project'")
        
        # Set threshold based on scope
        if scope == "global":
            self._global_thresholds[metric] = value
        
        elif scope == "language":
            if not language:
                raise ValueError("Language parameter is required for language-specific thresholds")
            
            if language not in self._language_thresholds:
                self._language_thresholds[language] = {}
            
            self._language_thresholds[language][metric] = value
        
        elif scope == "project":
            if not project:
                raise ValueError("Project parameter is required for project-specific thresholds")
            
            if project not in self._project_thresholds:
                self._project_thresholds[project] = {}
            
            self._project_thresholds[project][metric] = value
    
    def get_threshold(
        self,
        metric: MetricType,
        language: Optional[str] = None,
        project: Optional[str] = None,
    ) -> float:
        """Get applicable threshold with hierarchical lookup.
        
        Lookup order (highest to lowest priority):
        1. Project-specific threshold (if project provided)
        2. Language-specific threshold (if language provided)
        3. Global threshold
        4. Default value
        
        Args:
            metric: The complexity metric type ("cyclomatic" or "cognitive")
            language: Optional language for language-specific lookup
            project: Optional project for project-specific lookup
        
        Returns:
            The applicable threshold value
        
        Raises:
            ValueError: If metric is invalid
        
        Validates: Requirements 3.4, 3.5
        """
        # Validate metric type
        if metric not in ["cyclomatic", "cognitive"]:
            raise ValueError(f"Invalid metric type: {metric}. Must be 'cyclomatic' or 'cognitive'")
        
        # Check project-specific threshold (highest priority)
        if project and project in self._project_thresholds:
            if metric in self._project_thresholds[project]:
                return self._project_thresholds[project][metric]
        
        # Check language-specific threshold
        if language and language in self._language_thresholds:
            if metric in self._language_thresholds[language]:
                return self._language_thresholds[language][metric]
        
        # Return global threshold (includes defaults)
        return self._global_thresholds[metric]
    
    def check_threshold(
        self,
        metric: MetricType,
        value: float,
        language: Optional[str] = None,
        project: Optional[str] = None,
    ) -> bool:
        """Check if a value exceeds the applicable threshold.
        
        Args:
            metric: The complexity metric type ("cyclomatic" or "cognitive")
            value: The complexity value to check
            language: Optional language for language-specific threshold lookup
            project: Optional project for project-specific threshold lookup
        
        Returns:
            True if the value exceeds the threshold, False otherwise
        
        Raises:
            ValueError: If metric is invalid or value is negative
        
        Validates: Requirements 3.3
        """
        # Validate metric type
        if metric not in ["cyclomatic", "cognitive"]:
            raise ValueError(f"Invalid metric type: {metric}. Must be 'cyclomatic' or 'cognitive'")
        
        # Validate value
        if value < 0:
            raise ValueError(f"Complexity value cannot be negative, got: {value}")
        
        # Get applicable threshold
        threshold = self.get_threshold(metric, language=language, project=project)
        
        # Check if value exceeds threshold
        return value > threshold
    
    def get_all_thresholds(self) -> Dict[str, Dict[str, float]]:
        """Get all configured threshold values.
        
        Returns:
            Dictionary containing all thresholds organized by scope:
            {
                "global": {"cyclomatic": 10, "cognitive": 15},
                "language": {"python": {"cyclomatic": 8}, ...},
                "project": {"my_project": {"cognitive": 12}, ...}
            }
        
        Validates: Requirements 3.5
        """
        return {
            "global": self._global_thresholds.copy(),
            "language": {
                lang: thresholds.copy()
                for lang, thresholds in self._language_thresholds.items()
            },
            "project": {
                proj: thresholds.copy()
                for proj, thresholds in self._project_thresholds.items()
            },
        }
    
    def reset_to_defaults(self) -> None:
        """Reset all thresholds to default values.
        
        This clears all language-specific and project-specific thresholds
        and resets global thresholds to their default values.
        """
        self._global_thresholds = {
            "cyclomatic": self.DEFAULT_CYCLOMATIC,
            "cognitive": self.DEFAULT_COGNITIVE,
        }
        self._language_thresholds.clear()
        self._project_thresholds.clear()
