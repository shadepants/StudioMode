"""
Trend analyzer for complexity metrics.

This module analyzes historical complexity data to identify trends and patterns.
"""

from datetime import datetime
from typing import List, Optional, Dict, Any
from dataclasses import dataclass

from .trend_storage import TrendStorage, TrendDataPoint


@dataclass
class TrendAnalysis:
    """Historical complexity trend data."""
    file_path: str
    function_name: Optional[str]
    time_period_days: int
    data_points: List[TrendDataPoint]
    trend_direction: str  # "increasing", "decreasing", "stable", "insufficient_data"
    change_rate: float  # Percentage change per day
    current_complexity: int
    historical_average: float
    is_new_function: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'file_path': self.file_path,
            'function_name': self.function_name,
            'time_period_days': self.time_period_days,
            'data_points': [dp.to_dict() for dp in self.data_points],
            'trend_direction': self.trend_direction,
            'change_rate': self.change_rate,
            'current_complexity': self.current_complexity,
            'historical_average': self.historical_average,
            'is_new_function': self.is_new_function
        }


class TrendAnalyzer:
    """
    Analyzes complexity trends over time.
    
    Calculates trend direction, change rates, and identifies new functions.
    """
    
    def __init__(self, storage: TrendStorage):
        """
        Initialize trend analyzer.
        
        Args:
            storage: TrendStorage instance for data retrieval
        """
        self.storage = storage
    
    def analyze_trend(
        self,
        file_path: str,
        function_name: Optional[str] = None,
        days: int = 30,
        metric: str = "cyclomatic"
    ) -> TrendAnalysis:
        """
        Analyze complexity trend for a file or function.
        
        Args:
            file_path: Path to file
            function_name: Optional specific function name
            days: Number of days to analyze
            metric: Metric to analyze ("cyclomatic" or "cognitive")
        
        Returns:
            TrendAnalysis object with trend data
        """
        # Get historical data
        data_points = self.storage.get_history(file_path, function_name, days)
        
        # Check if this is a new function
        is_new = len(data_points) <= 1
        
        # Calculate trend metrics
        if len(data_points) < 2:
            return TrendAnalysis(
                file_path=file_path,
                function_name=function_name,
                time_period_days=days,
                data_points=data_points,
                trend_direction="insufficient_data",
                change_rate=0.0,
                current_complexity=self._get_complexity(data_points[-1], metric) if data_points else 0,
                historical_average=self._get_complexity(data_points[-1], metric) if data_points else 0.0,
                is_new_function=is_new
            )
        
        # Extract complexity values
        complexities = [self._get_complexity(dp, metric) for dp in data_points]
        
        # Calculate current and historical average
        current_complexity = complexities[-1]
        historical_average = sum(complexities) / len(complexities)
        
        # Calculate trend direction and change rate
        trend_direction, change_rate = self._calculate_trend(data_points, metric)
        
        return TrendAnalysis(
            file_path=file_path,
            function_name=function_name,
            time_period_days=days,
            data_points=data_points,
            trend_direction=trend_direction,
            change_rate=change_rate,
            current_complexity=current_complexity,
            historical_average=historical_average,
            is_new_function=is_new
        )
    
    def _get_complexity(self, data_point: TrendDataPoint, metric: str) -> int:
        """Get complexity value from data point based on metric."""
        if metric == "cyclomatic":
            return data_point.cyclomatic_complexity
        elif metric == "cognitive":
            return data_point.cognitive_complexity
        else:
            raise ValueError(f"Unknown metric: {metric}")
    
    def _calculate_trend(
        self,
        data_points: List[TrendDataPoint],
        metric: str
    ) -> tuple[str, float]:
        """
        Calculate trend direction and change rate.
        
        Uses linear regression to determine trend.
        
        Args:
            data_points: List of trend data points
            metric: Metric to analyze
        
        Returns:
            Tuple of (trend_direction, change_rate_per_day)
        """
        if len(data_points) < 2:
            return "insufficient_data", 0.0
        
        # Extract complexity values and timestamps
        complexities = [self._get_complexity(dp, metric) for dp in data_points]
        
        # Calculate simple linear regression
        n = len(data_points)
        
        # Convert timestamps to days from first point
        first_time = data_points[0].timestamp
        x_values = [(dp.timestamp - first_time).total_seconds() / 86400 for dp in data_points]
        y_values = complexities
        
        # Calculate slope (change per day)
        x_mean = sum(x_values) / n
        y_mean = sum(y_values) / n
        
        numerator = sum((x - x_mean) * (y - y_mean) for x, y in zip(x_values, y_values))
        denominator = sum((x - x_mean) ** 2 for x in x_values)
        
        if denominator == 0:
            slope = 0.0
        else:
            slope = numerator / denominator
        
        # Determine trend direction
        # Use threshold of 0.1 complexity units per day to avoid noise
        if abs(slope) < 0.1:
            trend_direction = "stable"
        elif slope > 0:
            trend_direction = "increasing"
        else:
            trend_direction = "decreasing"
        
        # Calculate percentage change rate
        if y_mean > 0:
            change_rate = (slope / y_mean) * 100  # Percentage per day
        else:
            change_rate = 0.0
        
        return trend_direction, change_rate
    
    def detect_new_functions(
        self,
        file_path: str,
        current_functions: List[str]
    ) -> List[str]:
        """
        Detect functions that are new (not in historical data).
        
        Args:
            file_path: Path to file
            current_functions: List of current function names
        
        Returns:
            List of new function names
        """
        historical_functions = set(self.storage.get_all_functions(file_path))
        current_functions_set = set(current_functions)
        
        new_functions = current_functions_set - historical_functions
        return list(new_functions)
    
    def get_summary_statistics(
        self,
        file_path: str,
        days: int = 30
    ) -> Dict[str, Any]:
        """
        Get summary statistics for all functions in a file.
        
        Args:
            file_path: Path to file
            days: Number of days to analyze
        
        Returns:
            Dictionary with summary statistics
        """
        functions = self.storage.get_all_functions(file_path)
        
        if not functions:
            return {
                'file_path': file_path,
                'functions_tracked': 0,
                'increasing_count': 0,
                'decreasing_count': 0,
                'stable_count': 0,
                'average_change_rate': 0.0
            }
        
        trends = [
            self.analyze_trend(file_path, func, days)
            for func in functions
        ]
        
        increasing = sum(1 for t in trends if t.trend_direction == "increasing")
        decreasing = sum(1 for t in trends if t.trend_direction == "decreasing")
        stable = sum(1 for t in trends if t.trend_direction == "stable")
        
        # Calculate average change rate (only for non-stable trends)
        non_stable_rates = [
            abs(t.change_rate) for t in trends
            if t.trend_direction in ["increasing", "decreasing"]
        ]
        avg_change_rate = sum(non_stable_rates) / len(non_stable_rates) if non_stable_rates else 0.0
        
        return {
            'file_path': file_path,
            'functions_tracked': len(functions),
            'increasing_count': increasing,
            'decreasing_count': decreasing,
            'stable_count': stable,
            'average_change_rate': avg_change_rate
        }
