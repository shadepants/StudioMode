# Code Complexity Analyzer Power

## Overview

The Code Complexity Analyzer Power provides comprehensive code complexity analysis across multiple programming languages through MCP (Model Context Protocol) tools. It helps developers identify complex code, enforce quality standards, and track technical debt over time.

## Supported Languages

- Python
- JavaScript
- TypeScript
- Java
- C#
- Go

## MCP Tools

### analyze_file

Analyze complexity metrics for a single code file.

**Input Schema:**
```json
{
  "path": "string (required) - File path to analyze",
  "language": "string (optional) - Programming language (auto-detected if omitted)",
  "include_source": "boolean (optional) - Include source code snippets in results"
}
```

**Example:**
```json
{
  "path": "src/utils/helpers.py",
  "language": "python",
  "include_source": false
}
```

**Returns:**
- List of functions with complexity metrics
- Cyclomatic complexity scores
- Cognitive complexity scores
- Threshold violations

### analyze_directory

Analyze complexity metrics for all files in a directory.

**Input Schema:**
```json
{
  "path": "string (required) - Directory path to analyze",
  "language": "string (optional) - Filter by language",
  "recursive": "boolean (optional, default: true) - Analyze subdirectories",
  "exclude_patterns": "array of strings (optional) - Glob patterns to exclude"
}
```

**Example:**
```json
{
  "path": "src/",
  "recursive": true,
  "exclude_patterns": ["**/test_*.py", "**/node_modules/**"]
}
```

**Returns:**
- Aggregated complexity statistics
- Per-file analysis results
- Summary of violations

### set_complexity_threshold

Configure complexity thresholds for analysis.

**Input Schema:**
```json
{
  "metric": "string (required) - 'cyclomatic' or 'cognitive'",
  "value": "number (required) - Threshold value",
  "scope": "string (optional, default: 'global') - 'global', 'language', or 'project'",
  "language": "string (optional) - Language for language-specific thresholds"
}
```

**Example:**
```json
{
  "metric": "cyclomatic",
  "value": 8,
  "scope": "language",
  "language": "python"
}
```

**Returns:**
- Confirmation with updated threshold configuration

### get_complexity_report

Generate a formatted complexity report.

**Input Schema:**
```json
{
  "format": "string (required) - 'json', 'html', or 'markdown'",
  "analysis_id": "string (optional) - ID of previous analysis to report on",
  "include_suggestions": "boolean (optional, default: true) - Include refactoring suggestions"
}
```

**Example:**
```json
{
  "format": "html",
  "include_suggestions": true
}
```

**Returns:**
- Formatted report as string
- Summary statistics
- Violations list
- Refactoring suggestions (if enabled)

### suggest_refactoring

Get refactoring suggestions for a complex function.

**Input Schema:**
```json
{
  "file": "string (required) - File path",
  "function": "string (required) - Function name",
  "language": "string (optional) - Programming language"
}
```

**Example:**
```json
{
  "file": "src/utils/helpers.py",
  "function": "process_data",
  "language": "python"
}
```

**Returns:**
- Complexity issues identified
- Actionable refactoring suggestions
- Priority level
- Estimated impact

### track_complexity_trend

Analyze complexity trends over time.

**Input Schema:**
```json
{
  "file": "string (required) - File path to track",
  "days": "number (optional, default: 30) - Number of days to analyze",
  "function": "string (optional) - Specific function to track"
}
```

**Example:**
```json
{
  "file": "src/core/engine.py",
  "days": 90,
  "function": "main_loop"
}
```

**Returns:**
- Historical complexity data
- Trend direction (increasing, decreasing, stable)
- Change rate
- Visualization data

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
      },
      "javascript": {
        "cognitive": 12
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
    javascript:
      cognitive: 12

exclude_patterns:
  - "**/test_*.py"
  - "**/node_modules/**"
  - "**/*.min.js"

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

### GitHub Actions Example

```yaml
name: Complexity Check

on: [pull_request]

jobs:
  complexity:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.10'
      - name: Install analyzer
        run: |
          pip install code-complexity-analyzer
      - name: Run complexity analysis
        run: |
          complexity-analyzer analyze --ci-mode --baseline .complexity_baseline.json
```

### Pre-commit Hook Example

```bash
#!/bin/bash
# .git/hooks/pre-commit

# Get list of staged Python files
FILES=$(git diff --cached --name-only --diff-filter=ACM | grep '\.py$')

if [ -n "$FILES" ]; then
    echo "Checking complexity of staged files..."
    for file in $FILES; do
        complexity-analyzer analyze-file "$file" --fail-on-violation
        if [ $? -ne 0 ]; then
            echo "Complexity check failed for $file"
            exit 1
        fi
    done
fi
```

## Usage Examples

### Basic Analysis

```python
from complexity_analyzer import analyze_file

# Analyze a single file
result = analyze_file("src/utils.py")
print(f"Average cyclomatic complexity: {result.average_cyclomatic}")
print(f"Functions exceeding thresholds: {len(result.violations)}")
```

### Directory Analysis with Filtering

```python
from complexity_analyzer import analyze_directory

# Analyze entire project
result = analyze_directory(
    path="src/",
    recursive=True,
    exclude_patterns=["**/test_*.py", "**/migrations/**"]
)

print(f"Files analyzed: {result.files_analyzed}")
print(f"Total violations: {len(result.violations)}")
```

### Generate HTML Report

```python
from complexity_analyzer import get_complexity_report

# Generate report
report = get_complexity_report(
    format="html",
    include_suggestions=True
)

# Save to file
with open("complexity_report.html", "w") as f:
    f.write(report)
```

### Track Trends

```python
from complexity_analyzer import track_complexity_trend

# Track complexity over 90 days
trend = track_complexity_trend(
    file="src/core/engine.py",
    days=90
)

print(f"Trend direction: {trend.trend_direction}")
print(f"Change rate: {trend.change_rate:.2%} per day")
```

## Best Practices

1. **Set Appropriate Thresholds**: Start with defaults (cyclomatic: 10, cognitive: 15) and adjust based on your team's needs

2. **Use Language-Specific Thresholds**: Different languages have different complexity characteristics

3. **Exclude Test Files**: Test files often have higher complexity and should be excluded from analysis

4. **Track Trends**: Regular trend analysis helps identify areas of increasing technical debt

5. **Integrate into CI/CD**: Prevent complex code from being merged by failing builds on threshold violations

6. **Review Refactoring Suggestions**: Use automated suggestions as a starting point, but apply judgment

7. **Baseline Comparison**: Use baseline files in CI/CD to prevent complexity regressions

## Troubleshooting

### "File not found" errors
- Verify the file path is correct and relative to the current working directory
- Check file permissions

### "Unsupported language" errors
- Verify the language is in the supported list
- Check file extension matches the language

### Slow analysis on large projects
- Use exclude patterns to skip unnecessary files
- Consider analyzing only changed files in CI/CD

### Inaccurate complexity scores
- Ensure the correct language is detected or specified
- Check for syntax errors in the code being analyzed

## Performance

- **Single file analysis**: < 2 seconds for files under 1000 lines
- **Directory analysis**: Parallel processing using multiple CPU cores for optimal performance
- **Caching**: Results are cached based on file hash to avoid re-analyzing unchanged files
- **Memory efficient**: Large files are processed in chunks to minimize memory usage
- **Graceful interruption**: SIGINT/SIGTERM signals are handled cleanly with proper resource cleanup

### Performance Optimization Tips

1. **Enable caching**: Set `cache_results: true` in configuration (enabled by default)
2. **Use parallel processing**: Set `parallel_processing: true` for directory analysis (enabled by default)
3. **Exclude unnecessary files**: Use exclude patterns to skip test files, dependencies, and generated code
4. **Set file size limits**: Configure `max_file_size_mb` to skip very large files
5. **Analyze only changed files**: In CI/CD, analyze only files modified in the current PR/commit

## Advanced Features

### Trend Tracking

The analyzer maintains a SQLite database (`.complexity_trends.db`) to track complexity over time:

```python
from complexity_analyzer import TrendAnalyzer, TrendStorage

storage = TrendStorage()
analyzer = TrendAnalyzer(storage)

# Analyze trend for a specific function
trend = analyzer.analyze_trend(
    file_path="src/core/engine.py",
    function_name="process_data",
    days=90
)

print(f"Trend: {trend.trend_direction}")
print(f"Current: {trend.current_complexity}")
print(f"Historical average: {trend.historical_average:.2f}")
print(f"Change rate: {trend.change_rate:.2%} per day")
```

### Baseline Comparison for CI/CD

Create a baseline file to prevent complexity regressions:

```bash
# Generate baseline from current codebase
complexity-analyzer analyze src/ --save-baseline .complexity_baseline.json

# In CI/CD, compare against baseline
complexity-analyzer analyze src/ --baseline .complexity_baseline.json --tolerance 0.1
```

Exit codes:
- `0`: Success - all checks passed
- `1`: Threshold violations detected
- `2`: Complexity increased beyond baseline tolerance
- `3`: Error during analysis

### Custom Refactoring Suggestions

The refactoring engine detects common complexity patterns:

- **High cyclomatic complexity**: Too many branches (if/else, switch)
- **High cognitive complexity**: Deep nesting, complex boolean logic
- **Too many parameters**: Functions with >5 parameters
- **Long functions**: Functions >50 lines
- **Deep nesting**: Nesting depth >4 levels

Each suggestion includes:
- Issue type and description
- Actionable recommendations
- Priority level (high/medium/low)
- Estimated complexity reduction

## License

MIT
