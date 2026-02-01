# Code Complexity Analyzer Power

A Kiro Power that provides comprehensive code complexity analysis across multiple programming languages through MCP (Model Context Protocol) tools. Identify complex code, enforce quality standards, and track technical debt over time.

## Features

- **Multi-Language Support**: Analyze Python, JavaScript, TypeScript, Java, C#, and Go
- **Comprehensive Metrics**: Cyclomatic complexity, cognitive complexity, lines of code, nesting depth
- **Threshold Management**: Configure global, language-specific, and project-specific thresholds
- **Refactoring Suggestions**: Get actionable recommendations for complex code with priority levels
- **Report Generation**: Generate reports in JSON, HTML, and Markdown formats with visualizations
- **Trend Tracking**: Track complexity changes over time with SQLite-based storage
- **CI/CD Integration**: Integrate into your build pipeline with baseline comparison
- **Performance Optimized**: Parallel processing, result caching, and graceful interruption handling

## Installation

```bash
# Navigate to the power directory
cd powers/code-complexity-analyzer

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install in development mode
pip install -e .
```

## Quick Start

### Analyze a Single File

```python
from complexity_analyzer.src.core.file_analyzer import FileAnalyzer

# Create analyzer
analyzer = FileAnalyzer()

# Analyze a file
results = analyzer.analyze_file("src/utils.py")

# Print results
for func in results:
    print(f"{func.name}: cyclomatic={func.cyclomatic_complexity}, cognitive={func.cognitive_complexity}")
    if func.exceeds_threshold:
        print(f"  ⚠️  Violations: {', '.join(func.threshold_violations)}")
```

### Analyze a Directory

```python
from complexity_analyzer.src.core.directory_analyzer import DirectoryAnalyzer

# Create analyzer
analyzer = DirectoryAnalyzer()

# Analyze directory
results = analyzer.analyze_directory(
    "src/",
    recursive=True,
    exclude_patterns=["**/test_*.py", "**/node_modules/**"]
)

print(f"Files analyzed: {results.files_analyzed}")
print(f"Average cyclomatic complexity: {results.average_cyclomatic:.2f}")
print(f"Violations: {len(results.violations)}")
```

### Generate HTML Report

```python
from complexity_analyzer.src.core.report_generator import ReportGenerator

# Generate report
report_generator = ReportGenerator()
html_report = report_generator.generate_html(results, suggestions=[])

# Save to file
with open("complexity_report.html", "w") as f:
    f.write(html_report)
```

### Track Trends Over Time

```python
from complexity_analyzer.src.trends.trend_storage import TrendStorage
from complexity_analyzer.src.trends.trend_analyzer import TrendAnalyzer

# Create storage and analyzer
storage = TrendStorage()
analyzer = TrendAnalyzer(storage)

# Store analysis results
storage.store_analysis("src/utils.py", results)

# Analyze trends
trend = analyzer.analyze_trend("src/utils.py", days=30)
print(f"Trend: {trend.trend_direction}")
print(f"Change rate: {trend.change_rate:.2%} per day")
```

## MCP Tools

This power exposes the following MCP tools for integration with Kiro and other MCP-compatible systems:

### 1. analyze_file
Analyze complexity metrics for a single code file.

**Parameters:**
- `path` (required): File path to analyze
- `language` (optional): Programming language (auto-detected if omitted)
- `include_source` (optional): Include source code snippets in results

### 2. analyze_directory
Analyze all files in a directory.

**Parameters:**
- `path` (required): Directory path to analyze
- `language` (optional): Filter by specific language
- `recursive` (optional, default: true): Analyze subdirectories
- `exclude_patterns` (optional): Glob patterns to exclude

### 3. set_complexity_threshold
Configure complexity thresholds.

**Parameters:**
- `metric` (required): "cyclomatic" or "cognitive"
- `value` (required): Threshold value
- `language` (optional): Language for language-specific thresholds

### 4. get_complexity_report
Generate formatted reports.

**Parameters:**
- `format` (required): "json", "html", or "markdown"
- `path` (required): File or directory to analyze
- `include_suggestions` (optional, default: true): Include refactoring suggestions

### 5. suggest_refactoring
Get refactoring suggestions for complex functions.

**Parameters:**
- `file` (required): File path
- `function` (required): Function name
- `language` (optional): Programming language

### 6. track_complexity_trend
Analyze complexity trends over time.

**Parameters:**
- `file` (required): File path to track
- `days` (optional, default: 30): Number of days to analyze
- `function` (optional): Specific function to track

## Configuration

Create a `.complexity.json` or `.complexity.yaml` file in your project root:

**JSON Format:**
```json
{
  "thresholds": {
    "cyclomatic": 10,
    "cognitive": 15,
    "language_specific": {
      "python": {
        "cyclomatic": 8
      }
    }
  },
  "exclude_patterns": [
    "**/test_*.py",
    "**/node_modules/**",
    "**/*.min.js"
  ],
  "ci_mode": {
    "enabled": true,
    "baseline_file": ".complexity_baseline.json",
    "tolerance": 0.1
  },
  "performance": {
    "parallel_processing": true,
    "cache_results": true,
    "max_file_size_mb": 10
  }
}
```

**YAML Format:**
```yaml
thresholds:
  cyclomatic: 10
  cognitive: 15
  language_specific:
    python:
      cyclomatic: 8

exclude_patterns:
  - "**/test_*.py"
  - "**/node_modules/**"

ci_mode:
  enabled: true
  baseline_file: .complexity_baseline.json
  tolerance: 0.1

performance:
  parallel_processing: true
  cache_results: true
  max_file_size_mb: 10
```

## CI/CD Integration

### GitHub Actions

See `examples/github_actions.yml` for a complete GitHub Actions workflow.

### Pre-commit Hook

See `examples/pre_commit_hook.sh` for a pre-commit hook example.

### Exit Codes

When running in CI/CD mode:
- `0`: Success - all checks passed
- `1`: Threshold violations detected
- `2`: Complexity increased beyond baseline tolerance
- `3`: Error during analysis

## Examples

See the `examples/` directory for complete usage examples:
- `basic_usage.py`: Python API usage examples
- `github_actions.yml`: GitHub Actions workflow
- `pre_commit_hook.sh`: Git pre-commit hook

## Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src tests/

# Run specific test file
pytest tests/test_file_analyzer.py

# Run property-based tests
pytest tests/test_*_properties.py
```

## Architecture

The analyzer is built with a modular architecture:

- **Analyzers**: Language-specific complexity calculators (Radon for Python, Lizard for multi-language)
- **Core**: File and directory analysis, threshold management, caching
- **Models**: Data structures for complexity metrics
- **Reporting**: Multiple output formats (JSON, HTML, Markdown)
- **Trends**: SQLite-based historical tracking
- **CI/CD**: Baseline comparison and exit code management
- **MCP Server**: Model Context Protocol interface

## Performance

- **Single file**: < 2 seconds for files under 1000 lines
- **Directory analysis**: Parallel processing using multiple CPU cores
- **Caching**: File hash-based caching to avoid re-analysis
- **Memory efficient**: Streaming for large files
- **Graceful interruption**: Clean shutdown on SIGINT/SIGTERM

## Troubleshooting

### "File not found" errors
Verify the file path is correct and relative to the current working directory.

### "Unsupported language" errors
Check that the language is in the supported list (Python, JavaScript, TypeScript, Java, C#, Go).

### Slow analysis
Use exclude patterns to skip unnecessary files, or enable parallel processing in configuration.

## Contributing

Contributions are welcome! Please ensure:
- All tests pass (`pytest`)
- Property-based tests are included for new features
- Code follows existing style conventions
- Documentation is updated

## License

MIT
