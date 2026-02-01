"""Trend tracking and analysis for complexity metrics."""

from .trend_storage import TrendStorage, TrendDataPoint
from .trend_analyzer import TrendAnalyzer, TrendAnalysis

__all__ = [
    'TrendStorage',
    'TrendDataPoint',
    'TrendAnalyzer',
    'TrendAnalysis'
]
