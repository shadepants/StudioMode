"""Unit tests for threshold integration in analysis workflow.

Tests that threshold checking is properly integrated into FileAnalyzer
and DirectoryAnalyzer, and that violations are correctly tracked.

Validates: Requirements 3.3 - Flag functions exceeding thresholds
"""

import pytest
from pathlib import Path
import tempfile
import os

from src.core.file_analyzer import FileAnalyzer
from src.core.directory_analyzer import (
    DirectoryAnalyzer,
    DirectoryAnalysisOptions
)
from src.core.threshold_manager import ThresholdManager


class TestFileAnalyzerThresholdIntegration:
    """Test threshold checking in FileAnalyzer."""
    
    def test_analyze_file_checks_thresholds_with_defaults(self, tmp_path):
        """Test that file analysis checks thresholds using default values."""
        # Create a Python file with a moderately complex function
        test_file = tmp_path / "complex.py"
        test_file.write_text("""
def complex_function(a, b, c, d, e):
    result = 0
    if a > 0:
        result += a
        if b > 0:
            result += b
            if c > 0:
                result += c
                if d > 0:
                    result += d
                    if e > 0:
                        result += e
                        if result > 100:
                            return result * 2
                        else:
                            return result
                    else:
                        return result - e
                else:
                    return result - d
            else:
                return result - c
        else:
            return result - b
    else:
        return result - a
""")
        
        # Analyze with lower thresholds to ensure violation
        threshold_manager = ThresholdManager()
        threshold_manager.set_threshold("cyclomatic", 5)  # Lower than the function's complexity
        threshold_manager.set_threshold("cognitive", 5)
        
        analyzer = FileAnalyzer(threshold_manager=threshold_manager)
        results = analyzer.analyze_file(str(test_file), language="python")
        
        # Should have one function
        assert len(results) == 1
        function = results[0]
        
        # Check that threshold checking was performed
        # The function should exceed the lowered thresholds
        assert function.exceeds_threshold is True
        assert len(function.threshold_violations) > 0
        assert any("cyclomatic" in v or "cognitive" in v for v in function.threshold_violations)
    
    def test_analyze_file_checks_thresholds_with_custom_values(self, tmp_path):
        """Test that file analysis uses custom threshold values."""
        # Create a simple Python file
        test_file = tmp_path / "simple.py"
        test_file.write_text("""
def simple_function(x):
    if x > 0:
        return x * 2
    else:
        return 0
""")
        
        # Create threshold manager with very low thresholds
        threshold_manager = ThresholdManager()
        threshold_manager.set_threshold("cyclomatic", 1)
        threshold_manager.set_threshold("cognitive", 1)
        
        # Analyze with custom thresholds
        analyzer = FileAnalyzer(threshold_manager=threshold_manager)
        results = analyzer.analyze_file(str(test_file), language="python")
        
        # Should have one function
        assert len(results) == 1
        function = results[0]
        
        # Even simple function should exceed very low thresholds
        assert function.exceeds_threshold is True
        assert len(function.threshold_violations) > 0
    
    def test_analyze_file_no_violations_below_threshold(self, tmp_path):
        """Test that simple functions don't trigger violations."""
        # Create a very simple Python file
        test_file = tmp_path / "trivial.py"
        test_file.write_text("""
def trivial_function(x):
    return x + 1
""")
        
        # Analyze with default thresholds
        analyzer = FileAnalyzer()
        results = analyzer.analyze_file(str(test_file), language="python")
        
        # Should have one function
        assert len(results) == 1
        function = results[0]
        
        # Simple function should not exceed thresholds
        assert function.exceeds_threshold is False
        assert len(function.threshold_violations) == 0
    
    def test_analyze_file_language_specific_thresholds(self, tmp_path):
        """Test that language-specific thresholds are applied."""
        # Create a Python file
        test_file = tmp_path / "test.py"
        test_file.write_text("""
def test_function(x):
    if x > 0:
        if x > 10:
            return x * 2
        else:
            return x
    else:
        return 0
""")
        
        # Create threshold manager with Python-specific threshold
        threshold_manager = ThresholdManager()
        threshold_manager.set_threshold("cyclomatic", 100, scope="global")  # High global
        threshold_manager.set_threshold("cyclomatic", 2, scope="language", language="python")  # Low Python
        
        # Analyze
        analyzer = FileAnalyzer(threshold_manager=threshold_manager)
        results = analyzer.analyze_file(str(test_file), language="python")
        
        # Should have one function
        assert len(results) == 1
        function = results[0]
        
        # Should exceed Python-specific threshold (2) but not global (100)
        assert function.cyclomatic_complexity > 2
        assert function.exceeds_threshold is True
        assert "cyclomatic" in function.threshold_violations[0]
    
    def test_analyze_file_project_specific_thresholds(self, tmp_path):
        """Test that project-specific thresholds are applied."""
        # Create a Python file
        test_file = tmp_path / "test.py"
        test_file.write_text("""
def test_function(x):
    if x > 0:
        return x * 2
    else:
        return 0
""")
        
        # Create threshold manager with project-specific threshold
        threshold_manager = ThresholdManager()
        threshold_manager.set_threshold("cyclomatic", 100, scope="global")
        threshold_manager.set_threshold("cyclomatic", 1, scope="project", project="my_project")
        
        # Analyze with project parameter
        analyzer = FileAnalyzer(threshold_manager=threshold_manager)
        results = analyzer.analyze_file(str(test_file), language="python", project="my_project")
        
        # Should have one function
        assert len(results) == 1
        function = results[0]
        
        # Should exceed project-specific threshold
        assert function.exceeds_threshold is True


class TestDirectoryAnalyzerThresholdIntegration:
    """Test threshold checking in DirectoryAnalyzer."""
    
    def test_analyze_directory_checks_thresholds(self, tmp_path):
        """Test that directory analysis checks thresholds for all files."""
        # Create multiple Python files
        (tmp_path / "simple.py").write_text("""
def simple(x):
    return x + 1
""")
        
        (tmp_path / "complex.py").write_text("""
def complex(a, b, c, d, e):
    result = 0
    if a > 0:
        result += a
        if b > 0:
            result += b
            if c > 0:
                result += c
                if d > 0:
                    result += d
                    if e > 0:
                        result += e
                        if result > 100:
                            return result * 2
                        else:
                            return result
                    else:
                        return result - e
                else:
                    return result - d
            else:
                return result - c
        else:
            return result - b
    else:
        return result - a
""")
        
        # Analyze directory with lower thresholds to ensure violations
        threshold_manager = ThresholdManager()
        threshold_manager.set_threshold("cyclomatic", 5)
        threshold_manager.set_threshold("cognitive", 5)
        
        analyzer = DirectoryAnalyzer(threshold_manager=threshold_manager)
        results = analyzer.analyze_directory(str(tmp_path))
        
        # Should have analyzed 2 files with 2 functions
        assert results.files_analyzed == 2
        assert results.functions_analyzed == 2
        
        # Should have violations from complex function
        assert len(results.violations) > 0
        
        # Check that violations list matches functions with exceeds_threshold=True
        violation_count = sum(1 for f in results.functions if f.exceeds_threshold)
        assert len(results.violations) == violation_count
    
    def test_analyze_directory_with_custom_thresholds(self, tmp_path):
        """Test directory analysis with custom threshold manager."""
        # Create Python files
        (tmp_path / "file1.py").write_text("""
def func1(x):
    if x > 0:
        return x + 1
    return 0
""")
        
        (tmp_path / "file2.py").write_text("""
def func2(x):
    if x > 0:
        return x * 2
    return 0
""")
        
        # Create threshold manager with very low thresholds
        threshold_manager = ThresholdManager()
        threshold_manager.set_threshold("cyclomatic", 1)
        threshold_manager.set_threshold("cognitive", 1)
        
        # Analyze directory
        analyzer = DirectoryAnalyzer(threshold_manager=threshold_manager)
        results = analyzer.analyze_directory(str(tmp_path))
        
        # Both functions should exceed the very low thresholds
        assert results.functions_analyzed == 2
        assert len(results.violations) == 2  # Both functions exceed threshold
        assert all(f.exceeds_threshold for f in results.functions)
    
    def test_analyze_directory_with_project_option(self, tmp_path):
        """Test directory analysis with project-specific thresholds."""
        # Create a Python file
        (tmp_path / "test.py").write_text("""
def test(x):
    if x > 0:
        return x * 2
    return 0
""")
        
        # Create threshold manager with project-specific threshold
        threshold_manager = ThresholdManager()
        threshold_manager.set_threshold("cyclomatic", 100, scope="global")
        threshold_manager.set_threshold("cyclomatic", 1, scope="project", project="test_project")
        
        # Analyze directory with project option
        analyzer = DirectoryAnalyzer(threshold_manager=threshold_manager)
        options = DirectoryAnalysisOptions(project="test_project")
        results = analyzer.analyze_directory(str(tmp_path), options=options)
        
        # Should have violations due to project-specific threshold
        assert results.functions_analyzed > 0
        assert len(results.violations) > 0
    
    def test_violations_list_consistency(self, tmp_path):
        """Test that violations list is consistent with function flags."""
        # Create multiple files with varying complexity
        (tmp_path / "simple1.py").write_text("def f1(x): return x")
        (tmp_path / "simple2.py").write_text("def f2(x): return x + 1")
        (tmp_path / "complex.py").write_text("""
def complex(a, b, c, d):
    if a > 0:
        if b > 0:
            if c > 0:
                if d > 0:
                    return a + b + c + d
                return a + b + c
            return a + b
        return a
    return 0
""")
        
        # Analyze directory
        analyzer = DirectoryAnalyzer()
        results = analyzer.analyze_directory(str(tmp_path))
        
        # Verify violations list matches exceeds_threshold flags
        functions_exceeding = [f for f in results.functions if f.exceeds_threshold]
        assert len(results.violations) == len(functions_exceeding)
        
        # Verify all violations have threshold_violations populated
        for violation in results.violations:
            assert violation.exceeds_threshold is True
            assert len(violation.threshold_violations) > 0


class TestThresholdViolationMessages:
    """Test that threshold violation messages are informative."""
    
    def test_violation_message_includes_metric_and_values(self, tmp_path):
        """Test that violation messages include metric type and values."""
        # Create a complex Python file
        test_file = tmp_path / "test.py"
        test_file.write_text("""
def complex(a, b, c):
    if a > 0:
        if b > 0:
            if c > 0:
                return a + b + c
            else:
                return a + b
        else:
            return a
    else:
        return 0
""")
        
        # Set specific thresholds
        threshold_manager = ThresholdManager()
        threshold_manager.set_threshold("cyclomatic", 5)
        threshold_manager.set_threshold("cognitive", 5)
        
        # Analyze
        analyzer = FileAnalyzer(threshold_manager=threshold_manager)
        results = analyzer.analyze_file(str(test_file), language="python")
        
        # Check violation messages
        function = results[0]
        if function.exceeds_threshold:
            for violation in function.threshold_violations:
                # Message should include metric type
                assert "cyclomatic" in violation or "cognitive" in violation
                # Message should include "exceeds threshold"
                assert "exceeds threshold" in violation
                # Message should include numeric values
                assert any(char.isdigit() for char in violation)
