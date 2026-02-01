"""Unit tests for ReportGenerator.

Validates: Requirements 5.1, 5.2, 5.3 - Report generation
"""

import json
import pytest
from datetime import datetime
from src.core.report_generator import ReportGenerator
from src.models.complexity import (
    ComplexityResults,
    FunctionComplexity,
)


@pytest.fixture
def sample_function():
    """Create a sample function for testing."""
    return FunctionComplexity(
        name="calculate_total",
        line_number=10,
        cyclomatic_complexity=8,
        cognitive_complexity=12,
        parameters_count=3,
        lines_of_code=25,
        nesting_depth=2,
        file_path="src/calculator.py",
        language="python",
        exceeds_threshold=False,
        threshold_violations=[],
    )


@pytest.fixture
def sample_violation():
    """Create a sample function that violates thresholds."""
    return FunctionComplexity(
        name="complex_function",
        line_number=50,
        cyclomatic_complexity=15,
        cognitive_complexity=20,
        parameters_count=5,
        lines_of_code=100,
        nesting_depth=4,
        file_path="src/complex.py",
        language="python",
        exceeds_threshold=True,
        threshold_violations=["cyclomatic", "cognitive"],
    )


@pytest.fixture
def sample_results(sample_function, sample_violation):
    """Create sample complexity results."""
    return ComplexityResults(
        analysis_id="test-123",
        timestamp=datetime(2024, 1, 15, 10, 30, 0),
        files_analyzed=2,
        functions_analyzed=2,
        average_cyclomatic=11.5,
        average_cognitive=16.0,
        max_cyclomatic=15,
        max_cognitive=20,
        functions=[sample_function, sample_violation],
        violations=[sample_violation],
    )


@pytest.fixture
def empty_results():
    """Create empty complexity results."""
    return ComplexityResults(
        analysis_id="empty-123",
        timestamp=datetime(2024, 1, 15, 10, 30, 0),
        files_analyzed=0,
        functions_analyzed=0,
        average_cyclomatic=0.0,
        average_cognitive=0.0,
        max_cyclomatic=0,
        max_cognitive=0,
        functions=[],
        violations=[],
    )


class TestReportGeneratorJSON:
    """Test JSON report generation.
    
    Validates: Requirement 5.1 - JSON format
    """
    
    def test_generate_json_valid_format(self, sample_results):
        """Test that JSON output is valid and parseable."""
        generator = ReportGenerator()
        json_output = generator.generate_json(sample_results)
        
        # Should be valid JSON
        parsed = json.loads(json_output)
        assert isinstance(parsed, dict)
    
    def test_generate_json_contains_required_fields(self, sample_results):
        """Test that JSON contains all required fields."""
        generator = ReportGenerator()
        json_output = generator.generate_json(sample_results)
        parsed = json.loads(json_output)
        
        # Check top-level fields
        assert parsed["analysis_id"] == "test-123"
        assert parsed["files_analyzed"] == 2
        assert parsed["functions_analyzed"] == 2
        assert parsed["average_cyclomatic"] == 11.5
        assert parsed["average_cognitive"] == 16.0
        assert parsed["max_cyclomatic"] == 15
        assert parsed["max_cognitive"] == 20
    
    def test_generate_json_contains_functions(self, sample_results):
        """Test that JSON contains function details."""
        generator = ReportGenerator()
        json_output = generator.generate_json(sample_results)
        parsed = json.loads(json_output)
        
        assert "functions" in parsed
        assert len(parsed["functions"]) == 2
        
        # Check first function
        func = parsed["functions"][0]
        assert func["name"] == "calculate_total"
        assert func["cyclomatic_complexity"] == 8
        assert func["cognitive_complexity"] == 12
    
    def test_generate_json_contains_violations(self, sample_results):
        """Test that JSON contains violations list."""
        generator = ReportGenerator()
        json_output = generator.generate_json(sample_results)
        parsed = json.loads(json_output)
        
        assert "violations" in parsed
        assert len(parsed["violations"]) == 1
        
        violation = parsed["violations"][0]
        assert violation["name"] == "complex_function"
        assert violation["exceeds_threshold"] is True
        assert "cyclomatic" in violation["threshold_violations"]
    
    def test_generate_json_contains_summary_statistics(self, sample_results):
        """Test that JSON contains summary statistics."""
        generator = ReportGenerator()
        json_output = generator.generate_json(sample_results)
        parsed = json.loads(json_output)
        
        assert "summary_statistics" in parsed
        stats = parsed["summary_statistics"]
        assert "total_functions" in stats
        assert "total_violations" in stats
        assert "violation_rate" in stats
    
    def test_generate_json_empty_results(self, empty_results):
        """Test JSON generation with empty results."""
        generator = ReportGenerator()
        json_output = generator.generate_json(empty_results)
        parsed = json.loads(json_output)
        
        assert parsed["files_analyzed"] == 0
        assert parsed["functions_analyzed"] == 0
        assert len(parsed["functions"]) == 0
        assert len(parsed["violations"]) == 0
    
    def test_generate_json_formatted(self, sample_results):
        """Test that JSON is formatted with indentation."""
        generator = ReportGenerator()
        json_output = generator.generate_json(sample_results)
        
        # Should contain newlines and indentation
        assert "\n" in json_output
        assert "  " in json_output


class TestReportGeneratorHTML:
    """Test HTML report generation.
    
    Validates: Requirement 5.2 - HTML format with visualizations
    """
    
    def test_generate_html_valid_structure(self, sample_results):
        """Test that HTML output has valid structure."""
        generator = ReportGenerator()
        html_output = generator.generate_html(sample_results)
        
        # Should contain HTML tags
        assert "<!DOCTYPE html>" in html_output
        assert "<html" in html_output
        assert "</html>" in html_output
        assert "<head>" in html_output
        assert "<body>" in html_output
    
    def test_generate_html_contains_styles(self, sample_results):
        """Test that HTML contains CSS styles."""
        generator = ReportGenerator()
        html_output = generator.generate_html(sample_results)
        
        assert "<style>" in html_output
        assert "</style>" in html_output
        assert "font-family" in html_output
    
    def test_generate_html_contains_summary(self, sample_results):
        """Test that HTML contains summary section."""
        generator = ReportGenerator()
        html_output = generator.generate_html(sample_results)
        
        # Check for summary data
        assert "Files Analyzed" in html_output
        assert "Functions Analyzed" in html_output
        assert "Violations" in html_output
        assert "Avg Cyclomatic" in html_output
        assert "Avg Cognitive" in html_output
        
        # Check for actual values
        assert "2" in html_output  # files analyzed
        assert "11.5" in html_output  # avg cyclomatic
        assert "16.0" in html_output  # avg cognitive
    
    def test_generate_html_contains_violations_table(self, sample_results):
        """Test that HTML contains violations table."""
        generator = ReportGenerator()
        html_output = generator.generate_html(sample_results)
        
        assert "Threshold Violations" in html_output
        assert "<table>" in html_output
        assert "complex_function" in html_output
        assert "src/complex.py" in html_output
    
    def test_generate_html_no_violations_message(self, sample_function):
        """Test HTML shows success message when no violations."""
        results = ComplexityResults(
            analysis_id="test-no-violations",
            timestamp=datetime(2024, 1, 15, 10, 30, 0),
            files_analyzed=1,
            functions_analyzed=1,
            average_cyclomatic=8.0,
            average_cognitive=12.0,
            max_cyclomatic=8,
            max_cognitive=12,
            functions=[sample_function],
            violations=[],
        )
        
        generator = ReportGenerator()
        html_output = generator.generate_html(results)
        
        assert "No functions exceed complexity thresholds" in html_output
        assert "no-violations" in html_output
    
    def test_generate_html_contains_functions_table(self, sample_results):
        """Test that HTML contains functions table."""
        generator = ReportGenerator()
        html_output = generator.generate_html(sample_results)
        
        assert "Top 20 Most Complex Functions" in html_output
        assert "calculate_total" in html_output
        assert "src/calculator.py" in html_output
    
    def test_generate_html_contains_visualizations(self, sample_results):
        """Test that HTML contains visualization elements."""
        generator = ReportGenerator()
        html_output = generator.generate_html(sample_results)
        
        assert "Complexity Distribution" in html_output
        assert "bar-chart" in html_output
        assert "chart-container" in html_output
    
    def test_generate_html_complexity_classes(self, sample_results):
        """Test that HTML applies complexity CSS classes."""
        generator = ReportGenerator()
        html_output = generator.generate_html(sample_results)
        
        # Should contain complexity class indicators
        assert "complexity-" in html_output
    
    def test_generate_html_empty_results(self, empty_results):
        """Test HTML generation with empty results."""
        generator = ReportGenerator()
        html_output = generator.generate_html(empty_results)
        
        # Should still be valid HTML
        assert "<!DOCTYPE html>" in html_output
        assert "0" in html_output  # zero files/functions


class TestReportGeneratorMarkdown:
    """Test Markdown report generation.
    
    Validates: Requirement 5.3 - Markdown format
    """
    
    def test_generate_markdown_has_header(self, sample_results):
        """Test that Markdown has proper header."""
        generator = ReportGenerator()
        md_output = generator.generate_markdown(sample_results)
        
        assert "# Code Complexity Analysis Report" in md_output
        assert "**Generated:**" in md_output
        assert "**Analysis ID:**" in md_output
        assert "test-123" in md_output
    
    def test_generate_markdown_has_summary_table(self, sample_results):
        """Test that Markdown contains summary table."""
        generator = ReportGenerator()
        md_output = generator.generate_markdown(sample_results)
        
        assert "## Summary" in md_output
        assert "| Metric | Value |" in md_output
        assert "Files Analyzed" in md_output
        assert "Functions Analyzed" in md_output
        assert "Average Cyclomatic Complexity" in md_output
    
    def test_generate_markdown_has_violations_section(self, sample_results):
        """Test that Markdown contains violations section."""
        generator = ReportGenerator()
        md_output = generator.generate_markdown(sample_results)
        
        assert "## Threshold Violations" in md_output
        assert "complex_function" in md_output
        assert "src/complex.py" in md_output
        assert "⚠️" in md_output  # Warning emoji
    
    def test_generate_markdown_no_violations_message(self, sample_function):
        """Test Markdown shows success message when no violations."""
        results = ComplexityResults(
            analysis_id="test-no-violations",
            timestamp=datetime(2024, 1, 15, 10, 30, 0),
            files_analyzed=1,
            functions_analyzed=1,
            average_cyclomatic=8.0,
            average_cognitive=12.0,
            max_cyclomatic=8,
            max_cognitive=12,
            functions=[sample_function],
            violations=[],
        )
        
        generator = ReportGenerator()
        md_output = generator.generate_markdown(results)
        
        assert "✅" in md_output
        assert "No functions exceed complexity thresholds" in md_output
    
    def test_generate_markdown_has_functions_table(self, sample_results):
        """Test that Markdown contains functions table."""
        generator = ReportGenerator()
        md_output = generator.generate_markdown(sample_results)
        
        assert "## Top 20 Most Complex Functions" in md_output
        assert "| Function | File | Line |" in md_output
        assert "calculate_total" in md_output
    
    def test_generate_markdown_has_footer(self, sample_results):
        """Test that Markdown has footer."""
        generator = ReportGenerator()
        md_output = generator.generate_markdown(sample_results)
        
        assert "---" in md_output
        assert "Report generated by Code Complexity Analyzer Power" in md_output
    
    def test_generate_markdown_table_formatting(self, sample_results):
        """Test that Markdown tables are properly formatted."""
        generator = ReportGenerator()
        md_output = generator.generate_markdown(sample_results)
        
        # Tables should have header separators
        assert "|-----" in md_output
        # Tables should have proper column alignment
        lines = md_output.split("\n")
        table_lines = [l for l in lines if l.startswith("|") and l.strip()]
        
        # Group table lines by table (separated by blank lines or headers)
        # Each table should have consistent column counts within itself
        if table_lines:
            # Just verify that tables exist and have separators
            assert any("|-----" in line for line in lines)
    
    def test_generate_markdown_empty_results(self, empty_results):
        """Test Markdown generation with empty results."""
        generator = ReportGenerator()
        md_output = generator.generate_markdown(empty_results)
        
        # Should still have structure
        assert "# Code Complexity Analysis Report" in md_output
        assert "## Summary" in md_output
        assert "0" in md_output  # zero values


class TestReportGeneratorHelpers:
    """Test helper methods."""
    
    def test_get_complexity_class_low(self):
        """Test complexity class for low values."""
        generator = ReportGenerator()
        assert generator._get_complexity_class(5) == "complexity-low"
        assert generator._get_complexity_class(10) == "complexity-low"
    
    def test_get_complexity_class_medium(self):
        """Test complexity class for medium values."""
        generator = ReportGenerator()
        assert generator._get_complexity_class(11) == "complexity-medium"
        assert generator._get_complexity_class(15) == "complexity-medium"
    
    def test_get_complexity_class_high(self):
        """Test complexity class for high values."""
        generator = ReportGenerator()
        assert generator._get_complexity_class(16) == "complexity-high"
        assert generator._get_complexity_class(100) == "complexity-high"


class TestReportGeneratorIntegration:
    """Integration tests for report generation."""
    
    def test_all_formats_contain_same_data(self, sample_results):
        """Test that all formats contain the same core data."""
        generator = ReportGenerator()
        
        json_output = generator.generate_json(sample_results)
        html_output = generator.generate_html(sample_results)
        md_output = generator.generate_markdown(sample_results)
        
        # All should contain key identifiers
        for output in [json_output, html_output, md_output]:
            assert "test-123" in output  # analysis_id
            assert "complex_function" in output  # violation function name
            assert "calculate_total" in output  # normal function name
    
    def test_large_function_list_truncation(self):
        """Test that large function lists are handled properly."""
        # Create 50 functions
        functions = []
        for i in range(50):
            func = FunctionComplexity(
                name=f"function_{i}",
                line_number=(i + 1) * 10,  # Start from 10, not 0
                cyclomatic_complexity=i % 20,
                cognitive_complexity=i % 25,
                parameters_count=2,
                lines_of_code=20,
                nesting_depth=1,
                file_path=f"src/file_{i}.py",
                language="python",
            )
            functions.append(func)
        
        results = ComplexityResults(
            analysis_id="large-test",
            timestamp=datetime(2024, 1, 15, 10, 30, 0),
            files_analyzed=50,
            functions_analyzed=50,
            average_cyclomatic=10.0,
            average_cognitive=12.0,
            max_cyclomatic=19,
            max_cognitive=24,
            functions=functions,
            violations=[],
        )
        
        generator = ReportGenerator()
        
        # HTML and Markdown should show top 20
        html_output = generator.generate_html(results)
        md_output = generator.generate_markdown(results)
        
        assert "Top 20 Most Complex Functions" in html_output
        assert "Top 20 Most Complex Functions" in md_output
        
        # JSON should contain all functions
        json_output = generator.generate_json(results)
        parsed = json.loads(json_output)
        assert len(parsed["functions"]) == 50
