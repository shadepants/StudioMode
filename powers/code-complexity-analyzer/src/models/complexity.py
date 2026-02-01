"""Data models for complexity analysis results."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Dict, Any, Optional


@dataclass
class FunctionComplexity:
    """Complexity metrics for a single function.
    
    Validates: Requirements 1.3 - Required metrics presence
    """
    
    name: str
    line_number: int
    cyclomatic_complexity: int
    cognitive_complexity: int
    parameters_count: int
    lines_of_code: int
    nesting_depth: int
    file_path: str
    language: str
    exceeds_threshold: bool = False
    threshold_violations: List[str] = field(default_factory=list)
    
    def __post_init__(self) -> None:
        """Validate required fields."""
        if not self.name:
            raise ValueError("Function name is required")
        if self.line_number < 1:
            raise ValueError("Line number must be positive")
        if self.cyclomatic_complexity < 0:
            raise ValueError("Cyclomatic complexity cannot be negative")
        if self.cognitive_complexity < 0:
            raise ValueError("Cognitive complexity cannot be negative")
        if not self.file_path:
            raise ValueError("File path is required")
        if not self.language:
            raise ValueError("Language is required")
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "name": self.name,
            "line_number": self.line_number,
            "cyclomatic_complexity": self.cyclomatic_complexity,
            "cognitive_complexity": self.cognitive_complexity,
            "parameters_count": self.parameters_count,
            "lines_of_code": self.lines_of_code,
            "nesting_depth": self.nesting_depth,
            "file_path": self.file_path,
            "language": self.language,
            "exceeds_threshold": self.exceeds_threshold,
            "threshold_violations": self.threshold_violations,
        }


@dataclass
class ComplexityResults:
    """Aggregated complexity analysis results.
    
    Validates: Requirements 2.3, 5.4 - Aggregation and summary statistics
    """
    
    analysis_id: str
    timestamp: datetime
    files_analyzed: int
    functions_analyzed: int
    average_cyclomatic: float
    average_cognitive: float
    max_cyclomatic: int
    max_cognitive: int
    functions: List[FunctionComplexity]
    violations: List[FunctionComplexity]
    summary_statistics: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self) -> None:
        """Validate and compute derived fields."""
        if not self.analysis_id:
            raise ValueError("Analysis ID is required")
        if self.files_analyzed < 0:
            raise ValueError("Files analyzed cannot be negative")
        if self.functions_analyzed < 0:
            raise ValueError("Functions analyzed cannot be negative")
        
        # Ensure violations list contains only functions that exceed thresholds
        self.violations = [f for f in self.functions if f.exceeds_threshold]
        
        # Compute summary statistics if not provided
        if not self.summary_statistics and self.functions:
            self._compute_summary_statistics()
    
    def _compute_summary_statistics(self) -> None:
        """Compute summary statistics from function data."""
        if not self.functions:
            self.summary_statistics = {
                "total_functions": 0,
                "total_violations": 0,
                "violation_rate": 0.0,
            }
            return
        
        cyclomatic_values = [f.cyclomatic_complexity for f in self.functions]
        cognitive_values = [f.cognitive_complexity for f in self.functions]
        
        self.summary_statistics = {
            "total_functions": len(self.functions),
            "total_violations": len(self.violations),
            "violation_rate": len(self.violations) / len(self.functions) if self.functions else 0.0,
            "median_cyclomatic": sorted(cyclomatic_values)[len(cyclomatic_values) // 2],
            "median_cognitive": sorted(cognitive_values)[len(cognitive_values) // 2],
            "min_cyclomatic": min(cyclomatic_values),
            "min_cognitive": min(cognitive_values),
        }
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "analysis_id": self.analysis_id,
            "timestamp": self.timestamp.isoformat(),
            "files_analyzed": self.files_analyzed,
            "functions_analyzed": self.functions_analyzed,
            "average_cyclomatic": self.average_cyclomatic,
            "average_cognitive": self.average_cognitive,
            "max_cyclomatic": self.max_cyclomatic,
            "max_cognitive": self.max_cognitive,
            "functions": [f.to_dict() for f in self.functions],
            "violations": [v.to_dict() for v in self.violations],
            "summary_statistics": self.summary_statistics,
        }


@dataclass
class RefactoringSuggestion:
    """Refactoring recommendation for complex code.
    
    Validates: Requirements 4.1, 4.2, 4.3 - Refactoring suggestions
    """
    
    function_name: str
    file_path: str
    complexity_issues: List[str]
    suggestions: List[str]
    priority: str  # "high", "medium", "low"
    estimated_impact: str
    code_examples: Optional[str] = None
    
    def __post_init__(self) -> None:
        """Validate fields."""
        if not self.function_name:
            raise ValueError("Function name is required")
        if not self.file_path:
            raise ValueError("File path is required")
        if not self.complexity_issues:
            raise ValueError("At least one complexity issue is required")
        if not self.suggestions:
            raise ValueError("At least one suggestion is required")
        if self.priority not in ["high", "medium", "low"]:
            raise ValueError("Priority must be 'high', 'medium', or 'low'")
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "function_name": self.function_name,
            "file_path": self.file_path,
            "complexity_issues": self.complexity_issues,
            "suggestions": self.suggestions,
            "priority": self.priority,
            "estimated_impact": self.estimated_impact,
            "code_examples": self.code_examples,
        }


@dataclass
class TrendDataPoint:
    """Single point in complexity trend.
    
    Validates: Requirements 6.1 - Trend data structure
    """
    
    timestamp: datetime
    cyclomatic_complexity: int
    cognitive_complexity: int
    commit_hash: Optional[str] = None
    
    def __post_init__(self) -> None:
        """Validate fields."""
        if self.cyclomatic_complexity < 0:
            raise ValueError("Cyclomatic complexity cannot be negative")
        if self.cognitive_complexity < 0:
            raise ValueError("Cognitive complexity cannot be negative")
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "timestamp": self.timestamp.isoformat(),
            "cyclomatic_complexity": self.cyclomatic_complexity,
            "cognitive_complexity": self.cognitive_complexity,
            "commit_hash": self.commit_hash,
        }


@dataclass
class TrendAnalysis:
    """Historical complexity trend data.
    
    Validates: Requirements 6.2, 6.4, 6.5 - Trend analysis
    """
    
    file_path: str
    function_name: Optional[str]
    time_period_days: int
    data_points: List[TrendDataPoint]
    trend_direction: str  # "increasing", "decreasing", "stable"
    change_rate: float  # Percentage change per day
    current_complexity: int
    historical_average: float
    is_new_function: bool = False
    
    def __post_init__(self) -> None:
        """Validate fields."""
        if not self.file_path:
            raise ValueError("File path is required")
        if self.time_period_days < 1:
            raise ValueError("Time period must be at least 1 day")
        if self.trend_direction not in ["increasing", "decreasing", "stable"]:
            raise ValueError("Trend direction must be 'increasing', 'decreasing', or 'stable'")
        if self.current_complexity < 0:
            raise ValueError("Current complexity cannot be negative")
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "file_path": self.file_path,
            "function_name": self.function_name,
            "time_period_days": self.time_period_days,
            "data_points": [dp.to_dict() for dp in self.data_points],
            "trend_direction": self.trend_direction,
            "change_rate": self.change_rate,
            "current_complexity": self.current_complexity,
            "historical_average": self.historical_average,
            "is_new_function": self.is_new_function,
        }
