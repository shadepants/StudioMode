"""Report generation for complexity analysis results.

Validates: Requirements 5.1, 5.2, 5.3 - Report generation in multiple formats
"""

import json
from datetime import datetime
from typing import Dict, Any
from ..models.complexity import ComplexityResults, FunctionComplexity


class ReportGenerator:
    """Generates formatted complexity reports.
    
    Supports JSON, HTML, and Markdown output formats.
    Validates: Requirements 5.1-5.3
    """
    
    def generate_json(self, results: ComplexityResults) -> str:
        """Generate machine-readable JSON report.
        
        Validates: Requirement 5.1 - JSON format
        
        Args:
            results: Complexity analysis results
            
        Returns:
            JSON-formatted string
        """
        report_data = results.to_dict()
        return json.dumps(report_data, indent=2)
    
    def generate_html(self, results: ComplexityResults) -> str:
        """Generate human-readable HTML report with visualizations.
        
        Validates: Requirement 5.2 - HTML format with visualizations
        
        Args:
            results: Complexity analysis results
            
        Returns:
            HTML-formatted string
        """
        # Build HTML structure
        html_parts = [
            self._html_header(),
            self._html_summary(results),
            self._html_violations(results),
            self._html_functions_table(results),
            self._html_visualizations(results),
            self._html_footer(),
        ]
        
        return "\n".join(html_parts)
    
    def generate_markdown(self, results: ComplexityResults) -> str:
        """Generate Markdown report suitable for documentation.
        
        Validates: Requirement 5.3 - Markdown format
        
        Args:
            results: Complexity analysis results
            
        Returns:
            Markdown-formatted string
        """
        md_parts = [
            self._md_header(results),
            self._md_summary(results),
            self._md_violations(results),
            self._md_functions_table(results),
            self._md_footer(),
        ]
        
        return "\n\n".join(md_parts)
    
    # HTML Helper Methods
    
    def _html_header(self) -> str:
        """Generate HTML header with styles."""
        return """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Code Complexity Analysis Report</title>
    <style>
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
            line-height: 1.6;
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f5f5f5;
        }
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            border-radius: 10px;
            margin-bottom: 30px;
        }
        .header h1 {
            margin: 0 0 10px 0;
        }
        .header .timestamp {
            opacity: 0.9;
            font-size: 14px;
        }
        .summary {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        .summary-card {
            background: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        .summary-card h3 {
            margin: 0 0 10px 0;
            color: #666;
            font-size: 14px;
            text-transform: uppercase;
        }
        .summary-card .value {
            font-size: 32px;
            font-weight: bold;
            color: #333;
        }
        .summary-card .label {
            font-size: 12px;
            color: #999;
            margin-top: 5px;
        }
        .section {
            background: white;
            padding: 25px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            margin-bottom: 20px;
        }
        .section h2 {
            margin-top: 0;
            color: #333;
            border-bottom: 2px solid #667eea;
            padding-bottom: 10px;
        }
        table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 15px;
        }
        th, td {
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid #ddd;
        }
        th {
            background-color: #f8f9fa;
            font-weight: 600;
            color: #333;
        }
        tr:hover {
            background-color: #f8f9fa;
        }
        .violation {
            background-color: #fff3cd;
        }
        .violation:hover {
            background-color: #ffe69c;
        }
        .complexity-high {
            color: #dc3545;
            font-weight: bold;
        }
        .complexity-medium {
            color: #fd7e14;
            font-weight: bold;
        }
        .complexity-low {
            color: #28a745;
        }
        .chart-container {
            margin: 20px 0;
            padding: 20px;
            background: #f8f9fa;
            border-radius: 8px;
        }
        .bar-chart {
            display: flex;
            align-items: flex-end;
            height: 200px;
            gap: 10px;
            margin-top: 20px;
        }
        .bar {
            flex: 1;
            background: linear-gradient(180deg, #667eea 0%, #764ba2 100%);
            border-radius: 4px 4px 0 0;
            position: relative;
            min-height: 20px;
        }
        .bar-label {
            position: absolute;
            bottom: -25px;
            left: 0;
            right: 0;
            text-align: center;
            font-size: 12px;
            color: #666;
        }
        .bar-value {
            position: absolute;
            top: -25px;
            left: 0;
            right: 0;
            text-align: center;
            font-size: 12px;
            font-weight: bold;
            color: #333;
        }
        .no-violations {
            color: #28a745;
            font-weight: bold;
            padding: 20px;
            text-align: center;
            background: #d4edda;
            border-radius: 8px;
        }
    </style>
</head>
<body>"""
    
    def _html_summary(self, results: ComplexityResults) -> str:
        """Generate HTML summary section."""
        return f"""
    <div class="header">
        <h1>Code Complexity Analysis Report</h1>
        <div class="timestamp">Generated: {results.timestamp.strftime('%Y-%m-%d %H:%M:%S')}</div>
        <div class="timestamp">Analysis ID: {results.analysis_id}</div>
    </div>
    
    <div class="summary">
        <div class="summary-card">
            <h3>Files Analyzed</h3>
            <div class="value">{results.files_analyzed}</div>
        </div>
        <div class="summary-card">
            <h3>Functions Analyzed</h3>
            <div class="value">{results.functions_analyzed}</div>
        </div>
        <div class="summary-card">
            <h3>Violations</h3>
            <div class="value" style="color: {'#dc3545' if results.violations else '#28a745'}">
                {len(results.violations)}
            </div>
            <div class="label">
                {results.summary_statistics.get('violation_rate', 0) * 100:.1f}% violation rate
            </div>
        </div>
        <div class="summary-card">
            <h3>Avg Cyclomatic</h3>
            <div class="value">{results.average_cyclomatic:.1f}</div>
            <div class="label">Max: {results.max_cyclomatic}</div>
        </div>
        <div class="summary-card">
            <h3>Avg Cognitive</h3>
            <div class="value">{results.average_cognitive:.1f}</div>
            <div class="label">Max: {results.max_cognitive}</div>
        </div>
    </div>"""
    
    def _html_violations(self, results: ComplexityResults) -> str:
        """Generate HTML violations section."""
        if not results.violations:
            return """
    <div class="section">
        <h2>Threshold Violations</h2>
        <div class="no-violations">
            ✓ No functions exceed complexity thresholds
        </div>
    </div>"""
        
        rows = []
        for func in results.violations:
            complexity_class = self._get_complexity_class(func.cyclomatic_complexity)
            rows.append(f"""
            <tr class="violation">
                <td>{func.name}</td>
                <td>{func.file_path}</td>
                <td>{func.line_number}</td>
                <td class="{complexity_class}">{func.cyclomatic_complexity}</td>
                <td class="{complexity_class}">{func.cognitive_complexity}</td>
                <td>{', '.join(func.threshold_violations)}</td>
            </tr>""")
        
        return f"""
    <div class="section">
        <h2>Threshold Violations ({len(results.violations)})</h2>
        <table>
            <thead>
                <tr>
                    <th>Function</th>
                    <th>File</th>
                    <th>Line</th>
                    <th>Cyclomatic</th>
                    <th>Cognitive</th>
                    <th>Violations</th>
                </tr>
            </thead>
            <tbody>
                {''.join(rows)}
            </tbody>
        </table>
    </div>"""
    
    def _html_functions_table(self, results: ComplexityResults) -> str:
        """Generate HTML table of all functions."""
        if not results.functions:
            return ""
        
        # Show top 20 most complex functions
        sorted_functions = sorted(
            results.functions,
            key=lambda f: f.cyclomatic_complexity + f.cognitive_complexity,
            reverse=True
        )[:20]
        
        rows = []
        for func in sorted_functions:
            complexity_class = self._get_complexity_class(func.cyclomatic_complexity)
            row_class = "violation" if func.exceeds_threshold else ""
            rows.append(f"""
            <tr class="{row_class}">
                <td>{func.name}</td>
                <td>{func.file_path}</td>
                <td>{func.line_number}</td>
                <td class="{complexity_class}">{func.cyclomatic_complexity}</td>
                <td class="{complexity_class}">{func.cognitive_complexity}</td>
                <td>{func.lines_of_code}</td>
                <td>{func.parameters_count}</td>
            </tr>""")
        
        return f"""
    <div class="section">
        <h2>Top 20 Most Complex Functions</h2>
        <table>
            <thead>
                <tr>
                    <th>Function</th>
                    <th>File</th>
                    <th>Line</th>
                    <th>Cyclomatic</th>
                    <th>Cognitive</th>
                    <th>LOC</th>
                    <th>Params</th>
                </tr>
            </thead>
            <tbody>
                {''.join(rows)}
            </tbody>
        </table>
    </div>"""
    
    def _html_visualizations(self, results: ComplexityResults) -> str:
        """Generate HTML visualizations."""
        if not results.functions:
            return ""
        
        # Create complexity distribution chart
        # Group functions by complexity ranges
        ranges = {
            "Low (0-5)": 0,
            "Medium (6-10)": 0,
            "High (11-15)": 0,
            "Very High (16+)": 0,
        }
        
        for func in results.functions:
            cc = func.cyclomatic_complexity
            if cc <= 5:
                ranges["Low (0-5)"] += 1
            elif cc <= 10:
                ranges["Medium (6-10)"] += 1
            elif cc <= 15:
                ranges["High (11-15)"] += 1
            else:
                ranges["Very High (16+)"] += 1
        
        max_count = max(ranges.values()) if ranges.values() else 1
        bars = []
        for label, count in ranges.items():
            height_percent = (count / max_count * 100) if max_count > 0 else 0
            bars.append(f"""
            <div class="bar" style="height: {height_percent}%">
                <div class="bar-value">{count}</div>
                <div class="bar-label">{label}</div>
            </div>""")
        
        return f"""
    <div class="section">
        <h2>Complexity Distribution</h2>
        <div class="chart-container">
            <div class="bar-chart">
                {''.join(bars)}
            </div>
        </div>
    </div>"""
    
    def _html_footer(self) -> str:
        """Generate HTML footer."""
        return """
</body>
</html>"""
    
    def _get_complexity_class(self, complexity: int) -> str:
        """Get CSS class for complexity value."""
        if complexity > 15:
            return "complexity-high"
        elif complexity > 10:
            return "complexity-medium"
        else:
            return "complexity-low"
    
    # Markdown Helper Methods
    
    def _md_header(self, results: ComplexityResults) -> str:
        """Generate Markdown header."""
        return f"""# Code Complexity Analysis Report

**Generated:** {results.timestamp.strftime('%Y-%m-%d %H:%M:%S')}  
**Analysis ID:** {results.analysis_id}"""
    
    def _md_summary(self, results: ComplexityResults) -> str:
        """Generate Markdown summary section."""
        violation_rate = results.summary_statistics.get('violation_rate', 0) * 100
        
        return f"""## Summary

| Metric | Value |
|--------|-------|
| Files Analyzed | {results.files_analyzed} |
| Functions Analyzed | {results.functions_analyzed} |
| Violations | {len(results.violations)} ({violation_rate:.1f}%) |
| Average Cyclomatic Complexity | {results.average_cyclomatic:.1f} |
| Maximum Cyclomatic Complexity | {results.max_cyclomatic} |
| Average Cognitive Complexity | {results.average_cognitive:.1f} |
| Maximum Cognitive Complexity | {results.max_cognitive} |"""
    
    def _md_violations(self, results: ComplexityResults) -> str:
        """Generate Markdown violations section."""
        if not results.violations:
            return """## Threshold Violations

✅ **No functions exceed complexity thresholds**"""
        
        rows = []
        for func in results.violations:
            violations_str = ", ".join(func.threshold_violations)
            rows.append(
                f"| `{func.name}` | {func.file_path} | {func.line_number} | "
                f"{func.cyclomatic_complexity} | {func.cognitive_complexity} | {violations_str} |"
            )
        
        return f"""## Threshold Violations ({len(results.violations)})

⚠️ **The following functions exceed complexity thresholds:**

| Function | File | Line | Cyclomatic | Cognitive | Violations |
|----------|------|------|------------|-----------|------------|
{chr(10).join(rows)}"""
    
    def _md_functions_table(self, results: ComplexityResults) -> str:
        """Generate Markdown table of top complex functions."""
        if not results.functions:
            return ""
        
        # Show top 20 most complex functions
        sorted_functions = sorted(
            results.functions,
            key=lambda f: f.cyclomatic_complexity + f.cognitive_complexity,
            reverse=True
        )[:20]
        
        rows = []
        for func in sorted_functions:
            marker = "⚠️" if func.exceeds_threshold else ""
            rows.append(
                f"| {marker} `{func.name}` | {func.file_path} | {func.line_number} | "
                f"{func.cyclomatic_complexity} | {func.cognitive_complexity} | "
                f"{func.lines_of_code} | {func.parameters_count} |"
            )
        
        return f"""## Top 20 Most Complex Functions

| Function | File | Line | Cyclomatic | Cognitive | LOC | Params |
|----------|------|------|------------|-----------|-----|--------|
{chr(10).join(rows)}"""
    
    def _md_footer(self) -> str:
        """Generate Markdown footer."""
        return """---

*Report generated by Code Complexity Analyzer Power*"""
