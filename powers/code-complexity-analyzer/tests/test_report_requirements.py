"""Validation tests for report generation requirements.

Validates: Requirements 5.1, 5.2, 5.3, 5.4, 5.5
"""

import json
import pytest
from datetime import datetime
from src.core.report_generator import ReportGenerator
from src.models.complexity import ComplexityResults, FunctionComplexity


@pytest.fixture
def comprehensive_results():
    """Create comprehensive results for requirement validation."""
    functions = [
        FunctionComplexity(
            name="simple_function",
            line_number=10,
            cyclomatic_complexity=3,
            cognitive_complexity=5,
            parameters_count=2,
            lines_of_code=15,
            nesting_depth=1,
            file_path="src/simple.py",
            language="python",
        ),
        FunctionComplexity(
            name="complex_function",
            line_number=50,
            cyclomatic_complexity=18,
            cognitive_complexity=25,
            parameters_count=6,
            lines_of_code=120,
            nesting_depth=5,
            file_path="src/complex.py",
            language="python",
            exceeds_threshold=True,
            threshold_violations=["cyclomatic", "cognitive"],
        ),
        FunctionComplexity(
            name="moderate_function",
            line_number=100,
            cyclomatic_complexity=11,
            cognitive_complexity=14,
            parameters_count=4,
            lines_of_code=45,
            nesting_depth=3,
            file_path="src/moderate.py",
            language="python",
            exceeds_threshold=True,
            threshold_violations=["cyclomatic"],
        ),
    ]
    
    return ComplexityResults(
        analysis_id="req-validation-001",
        timestamp=datetime(2024, 1, 15, 14, 30, 0),
        files_analyzed=3,
        functions_analyzed=3,
        average_cyclomatic=10.67,
        average_cognitive=14.67,
        max_cyclomatic=18,
        max_cognitive=25,
        functions=functions,
        violations=[f for f in functions if f.exceeds_threshold],
    )


class TestRequirement51_JSONReport:
    """Validate Requirement 5.1: Generate machine-readable JSON document.
    
    WHEN a user requests a JSON report, THE System SHALL generate a 
    machine-readable JSON document with all complexity metrics.
    """
    
    def test_json_is_machine_readable(self, comprehensive_results):
        """JSON output must be valid and parseable."""
        generator = ReportGenerator()
        json_output = generator.generate_json(comprehensive_results)
        
        # Must be valid JSON
        parsed = json.loads(json_output)
        assert isinstance(parsed, dict)
    
    def test_json_contains_all_complexity_metrics(self, comprehensive_results):
        """JSON must contain all complexity metrics."""
        generator = ReportGenerator()
        json_output = generator.generate_json(comprehensive_results)
        parsed = json.loads(json_output)
        
        # Must contain analysis metadata
        assert "analysis_id" in parsed
        assert "timestamp" in parsed
        assert "files_analyzed" in parsed
        assert "functions_analyzed" in parsed
        
        # Must contain complexity metrics
        assert "average_cyclomatic" in parsed
        assert "average_cognitive" in parsed
        assert "max_cyclomatic" in parsed
        assert "max_cognitive" in parsed
        
        # Must contain function details
        assert "functions" in parsed
        assert len(parsed["functions"]) > 0
        
        # Each function must have complexity metrics
        for func in parsed["functions"]:
            assert "cyclomatic_complexity" in func
            assert "cognitive_complexity" in func
            assert "name" in func
            assert "file_path" in func


class TestRequirement52_HTMLReport:
    """Validate Requirement 5.2: Generate human-readable HTML document with visualizations.
    
    WHEN a user requests an HTML report, THE System SHALL generate a 
    human-readable HTML document with visualizations.
    """
    
    def test_html_is_human_readable(self, comprehensive_results):
        """HTML output must be valid and human-readable."""
        generator = ReportGenerator()
        html_output = generator.generate_html(comprehensive_results)
        
        # Must be valid HTML
        assert "<!DOCTYPE html>" in html_output
        assert "<html" in html_output
        assert "</html>" in html_output
        
        # Must be human-readable (contains readable text, not just data)
        assert "Code Complexity Analysis Report" in html_output
        assert "Files Analyzed" in html_output
        assert "Functions Analyzed" in html_output
    
    def test_html_contains_visualizations(self, comprehensive_results):
        """HTML must include visualizations."""
        generator = ReportGenerator()
        html_output = generator.generate_html(comprehensive_results)
        
        # Must contain visualization elements
        assert "Complexity Distribution" in html_output
        assert "bar-chart" in html_output or "chart" in html_output.lower()
        
        # Must contain CSS for styling visualizations
        assert "<style>" in html_output
        assert "background" in html_output  # CSS styling
    
    def test_html_displays_all_metrics(self, comprehensive_results):
        """HTML must display all key metrics."""
        generator = ReportGenerator()
        html_output = generator.generate_html(comprehensive_results)
        
        # Must show summary metrics
        assert str(comprehensive_results.files_analyzed) in html_output
        assert str(comprehensive_results.functions_analyzed) in html_output
        
        # Must show function names
        assert "simple_function" in html_output
        assert "complex_function" in html_output


class TestRequirement53_MarkdownReport:
    """Validate Requirement 5.3: Generate Markdown document suitable for documentation.
    
    WHEN a user requests a Markdown report, THE System SHALL generate a 
    Markdown document suitable for documentation.
    """
    
    def test_markdown_is_valid_format(self, comprehensive_results):
        """Markdown output must use valid Markdown syntax."""
        generator = ReportGenerator()
        md_output = generator.generate_markdown(comprehensive_results)
        
        # Must contain Markdown headers
        assert "# " in md_output  # H1 header
        assert "## " in md_output  # H2 headers
        
        # Must contain Markdown tables
        assert "|" in md_output
        assert "---" in md_output  # Table separator
    
    def test_markdown_suitable_for_documentation(self, comprehensive_results):
        """Markdown must be suitable for documentation (readable, structured)."""
        generator = ReportGenerator()
        md_output = generator.generate_markdown(comprehensive_results)
        
        # Must have clear structure
        assert "Code Complexity Analysis Report" in md_output
        assert "Summary" in md_output
        assert "Threshold Violations" in md_output
        
        # Must be readable (not just raw data)
        assert "**" in md_output  # Bold text for emphasis
        
        # Must contain actual data
        assert "simple_function" in md_output
        assert "complex_function" in md_output


class TestRequirement54_SummaryStatistics:
    """Validate Requirement 5.4: Include summary statistics in reports.
    
    WHEN generating reports, THE System SHALL include summary statistics 
    (average complexity, highest complexity, files analyzed).
    """
    
    def test_json_includes_summary_statistics(self, comprehensive_results):
        """JSON report must include summary statistics."""
        generator = ReportGenerator()
        json_output = generator.generate_json(comprehensive_results)
        parsed = json.loads(json_output)
        
        # Must include required summary statistics
        assert parsed["average_cyclomatic"] == comprehensive_results.average_cyclomatic
        assert parsed["max_cyclomatic"] == comprehensive_results.max_cyclomatic
        assert parsed["files_analyzed"] == comprehensive_results.files_analyzed
        
        # Must include additional summary statistics
        assert "summary_statistics" in parsed
    
    def test_html_includes_summary_statistics(self, comprehensive_results):
        """HTML report must include summary statistics."""
        generator = ReportGenerator()
        html_output = generator.generate_html(comprehensive_results)
        
        # Must display average complexity
        assert "Avg Cyclomatic" in html_output
        assert "Avg Cognitive" in html_output
        
        # Must display highest complexity
        assert str(comprehensive_results.max_cyclomatic) in html_output
        assert str(comprehensive_results.max_cognitive) in html_output
        
        # Must display files analyzed
        assert str(comprehensive_results.files_analyzed) in html_output
    
    def test_markdown_includes_summary_statistics(self, comprehensive_results):
        """Markdown report must include summary statistics."""
        generator = ReportGenerator()
        md_output = generator.generate_markdown(comprehensive_results)
        
        # Must include summary section
        assert "Summary" in md_output
        
        # Must include required statistics
        assert "Average Cyclomatic Complexity" in md_output
        assert "Maximum Cyclomatic Complexity" in md_output
        assert "Files Analyzed" in md_output


class TestRequirement55_ViolationsList:
    """Validate Requirement 5.5: Include list of functions exceeding thresholds.
    
    WHEN generating reports, THE System SHALL include a list of functions 
    exceeding thresholds.
    """
    
    def test_json_includes_violations_list(self, comprehensive_results):
        """JSON report must include violations list."""
        generator = ReportGenerator()
        json_output = generator.generate_json(comprehensive_results)
        parsed = json.loads(json_output)
        
        # Must have violations list
        assert "violations" in parsed
        assert len(parsed["violations"]) == 2  # Two functions exceed thresholds
        
        # Violations must be the correct functions
        violation_names = [v["name"] for v in parsed["violations"]]
        assert "complex_function" in violation_names
        assert "moderate_function" in violation_names
        assert "simple_function" not in violation_names
    
    def test_html_includes_violations_list(self, comprehensive_results):
        """HTML report must include violations list."""
        generator = ReportGenerator()
        html_output = generator.generate_html(comprehensive_results)
        
        # Must have violations section
        assert "Threshold Violations" in html_output
        
        # Must list violating functions
        assert "complex_function" in html_output
        assert "moderate_function" in html_output
        
        # Must show violation count
        assert "(2)" in html_output or "2" in html_output
    
    def test_markdown_includes_violations_list(self, comprehensive_results):
        """Markdown report must include violations list."""
        generator = ReportGenerator()
        md_output = generator.generate_markdown(comprehensive_results)
        
        # Must have violations section
        assert "Threshold Violations" in md_output
        
        # Must list violating functions
        assert "complex_function" in md_output
        assert "moderate_function" in md_output
        
        # Must indicate violations with warning
        assert "⚠️" in md_output or "warning" in md_output.lower()
    
    def test_reports_handle_no_violations(self):
        """Reports must handle case with no violations gracefully."""
        results = ComplexityResults(
            analysis_id="no-violations",
            timestamp=datetime(2024, 1, 15, 14, 30, 0),
            files_analyzed=1,
            functions_analyzed=1,
            average_cyclomatic=5.0,
            average_cognitive=8.0,
            max_cyclomatic=5,
            max_cognitive=8,
            functions=[
                FunctionComplexity(
                    name="simple_function",
                    line_number=10,
                    cyclomatic_complexity=5,
                    cognitive_complexity=8,
                    parameters_count=2,
                    lines_of_code=15,
                    nesting_depth=1,
                    file_path="src/simple.py",
                    language="python",
                )
            ],
            violations=[],
        )
        
        generator = ReportGenerator()
        
        # JSON should have empty violations list
        json_output = generator.generate_json(results)
        parsed = json.loads(json_output)
        assert len(parsed["violations"]) == 0
        
        # HTML should show success message
        html_output = generator.generate_html(results)
        assert "No functions exceed" in html_output or "no violations" in html_output.lower()
        
        # Markdown should show success message
        md_output = generator.generate_markdown(results)
        assert "✅" in md_output or "No functions exceed" in md_output
