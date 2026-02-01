# Design Document: Code Complexity Analyzer Power

## Overview

The Code Complexity Analyzer Power provides comprehensive code complexity analysis across multiple programming languages through a unified MCP (Model Context Protocol) interface. The system integrates multiple complexity analysis engines (Radon for Python, Lizard for multi-language support) and provides a consistent API for analyzing files, directories, generating reports, and tracking complexity trends over time.

The power is designed to integrate seamlessly into developer workflows, from IDE integration to CI/CD pipelines, enabling proactive complexity management and technical debt reduction.

## Architecture

### High-Level Architecture

```mermaid
graph TB
    User[User/IDE/CI-CD] --> MCP[MCP Server Interface]
    MCP --> Analyzer[Complexity Analyzer Core]
    Analyzer --> LanguageDetector[Language Detector]
    Analyzer --> ThresholdManager[Threshold Manager]
    Analyzer --> ReportGenerator[Report Generator]
    
    Analyzer --> Radon[Radon Engine - Python]
    Analyzer --> Lizard[Lizard Engine - Multi-Language]
    Analyzer --> CustomEngine[Custom Analysis Engine]
    
    Analyzer --> Storage[Trend Storage]
    Storage --> TrendAnalyzer[Trend Analyzer]
    
    ReportGenerator --> JSONFormatter[JSON Formatter]
    ReportGenerator --> HTMLFormatter[HTML Formatter]
    ReportGenerator --> MarkdownFormatter[Markdown Formatter]
```

### Component Responsibilities

**MCP Server Interface**: Exposes complexity analysis tools through the Model Context Protocol, handling tool invocations and parameter validation.

**Complexity Analyzer Core**: Orchestrates analysis requests, delegates to appropriate language engines, aggregates results, and applies thresholds.

**Language Detector**: Automatically identifies programming language from file extensions and content analysis.

**Threshold Manager**: Manages complexity thresholds (cyclomatic, cognitive) with support for global, language-specific, and project-specific configurations.

**Analysis Engines**: Language-specific complexity calculators (Radon for Python, Lizard for C/C++/Java/JavaScript/etc., custom engines for specialized analysis).

**Report Generator**: Produces complexity reports in multiple formats (JSON, HTML, Markdown) with customizable templates.

**Trend Storage**: Persists historical complexity data for trend analysis (SQLite or JSON-based storage).

**Trend Analyzer**: Computes complexity trends over time, identifies regressions, and tracks improvement.

## Components and Interfaces

### MCP Tools Interface

The power exposes the following MCP tools:

#### analyze_file
```python
{
    "name": "analyze_file",
    "description": "Analyze complexity metrics for a single code file",
    "inputSchema": {
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "File path to analyze"},
            "language": {"type": "string", "description": "Programming language (optional, auto-detected if omitted)"},
            "include_source": {"type": "boolean", "description": "Include source code snippets in results"}
        },
        "required": ["path"]
    }
}
```

**Returns**: ComplexityResult object with per-function metrics

#### analyze_directory
```python
{
    "name": "analyze_directory",
    "description": "Analyze complexity metrics for all files in a directory",
    "inputSchema": {
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "Directory path to analyze"},
            "language": {"type": "string", "description": "Filter by language (optional)"},
            "recursive": {"type": "boolean", "description": "Analyze subdirectories", "default": true},
            "exclude_patterns": {"type": "array", "items": {"type": "string"}, "description": "Glob patterns to exclude"}
        },
        "required": ["path"]
    }
}
```

**Returns**: AggregatedComplexityResult with directory-level statistics

#### set_complexity_threshold
```python
{
    "name": "set_complexity_threshold",
    "description": "Configure complexity thresholds for analysis",
    "inputSchema": {
        "type": "object",
        "properties": {
            "metric": {"type": "string", "enum": ["cyclomatic", "cognitive"], "description": "Complexity metric type"},
            "value": {"type": "number", "description": "Threshold value"},
            "scope": {"type": "string", "enum": ["global", "language", "project"], "default": "global"},
            "language": {"type": "string", "description": "Language for language-specific thresholds"}
        },
        "required": ["metric", "value"]
    }
}
```

**Returns**: Confirmation with updated threshold configuration

#### get_complexity_report
```python
{
    "name": "get_complexity_report",
    "description": "Generate a formatted complexity report",
    "inputSchema": {
        "type": "object",
        "properties": {
            "format": {"type": "string", "enum": ["json", "html", "markdown"], "description": "Report format"},
            "analysis_id": {"type": "string", "description": "ID of previous analysis to report on"},
            "include_suggestions": {"type": "boolean", "description": "Include refactoring suggestions", "default": true}
        },
        "required": ["format"]
    }
}
```

**Returns**: Formatted report as string

#### suggest_refactoring
```python
{
    "name": "suggest_refactoring",
    "description": "Get refactoring suggestions for a complex function",
    "inputSchema": {
        "type": "object",
        "properties": {
            "file": {"type": "string", "description": "File path"},
            "function": {"type": "string", "description": "Function name"},
            "language": {"type": "string", "description": "Programming language (optional)"}
        },
        "required": ["file", "function"]
    }
}
```

**Returns**: RefactoringSuggestion object with actionable recommendations

#### track_complexity_trend
```python
{
    "name": "track_complexity_trend",
    "description": "Analyze complexity trends over time",
    "inputSchema": {
        "type": "object",
        "properties": {
            "file": {"type": "string", "description": "File path to track"},
            "days": {"type": "number", "description": "Number of days to analyze", "default": 30},
            "function": {"type": "string", "description": "Specific function to track (optional)"}
        },
        "required": ["file"]
    }
}
```

**Returns**: TrendAnalysis object with historical data and trend direction

### Core Interfaces

#### ComplexityAnalyzer Interface
```python
class ComplexityAnalyzer(ABC):
    """Abstract base class for language-specific complexity analyzers."""
    
    @abstractmethod
    def analyze_file(self, file_path: str) -> List[FunctionComplexity]:
        """Analyze a single file and return complexity metrics for all functions."""
        pass
    
    @abstractmethod
    def supports_language(self, language: str) -> bool:
        """Check if this analyzer supports the given language."""
        pass
    
    @abstractmethod
    def get_supported_languages(self) -> List[str]:
        """Return list of supported languages."""
        pass
```

#### ThresholdManager Interface
```python
class ThresholdManager:
    """Manages complexity thresholds with hierarchical configuration."""
    
    def set_threshold(self, metric: str, value: float, scope: str = "global", language: str = None):
        """Set a complexity threshold."""
        pass
    
    def get_threshold(self, metric: str, language: str = None) -> float:
        """Get applicable threshold (language-specific overrides global)."""
        pass
    
    def check_threshold(self, metric: str, value: float, language: str = None) -> bool:
        """Check if a value exceeds the threshold."""
        pass
```

#### ReportGenerator Interface
```python
class ReportGenerator:
    """Generates formatted complexity reports."""
    
    def generate_json(self, results: ComplexityResults) -> str:
        """Generate JSON report."""
        pass
    
    def generate_html(self, results: ComplexityResults) -> str:
        """Generate HTML report with visualizations."""
        pass
    
    def generate_markdown(self, results: ComplexityResults) -> str:
        """Generate Markdown report."""
        pass
```

## Data Models

### FunctionComplexity
```python
@dataclass
class FunctionComplexity:
    """Complexity metrics for a single function."""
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
```

### ComplexityResults
```python
@dataclass
class ComplexityResults:
    """Aggregated complexity analysis results."""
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
    summary_statistics: Dict[str, Any]
```

### RefactoringSuggestion
```python
@dataclass
class RefactoringSuggestion:
    """Refactoring recommendation for complex code."""
    function_name: str
    file_path: str
    complexity_issues: List[str]  # e.g., ["high_nesting", "too_many_parameters"]
    suggestions: List[str]  # e.g., ["Extract nested logic into helper methods"]
    priority: str  # "high", "medium", "low"
    estimated_impact: str  # Expected complexity reduction
    code_examples: Optional[str] = None
```

### TrendAnalysis
```python
@dataclass
class TrendAnalysis:
    """Historical complexity trend data."""
    file_path: str
    function_name: Optional[str]
    time_period_days: int
    data_points: List[TrendDataPoint]
    trend_direction: str  # "increasing", "decreasing", "stable"
    change_rate: float  # Percentage change per day
    current_complexity: int
    historical_average: float
```

### TrendDataPoint
```python
@dataclass
class TrendDataPoint:
    """Single point in complexity trend."""
    timestamp: datetime
    cyclomatic_complexity: int
    cognitive_complexity: int
    commit_hash: Optional[str] = None
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*


### Property 1: Complete Complexity Calculation

*For any* valid code file in a supported language, analyzing the file SHALL calculate both cyclomatic and cognitive complexity for all functions and methods in the file.

**Validates: Requirements 1.1, 1.2**

### Property 2: Required Metrics Presence

*For any* complexity analysis result, the result SHALL include function name, line number, cyclomatic complexity score, and cognitive complexity score for each analyzed function.

**Validates: Requirements 1.3**

### Property 3: Graceful Error Handling

*For any* file with syntax errors, analyzing the file SHALL return a descriptive error message without crashing the system.

**Validates: Requirements 1.4**

### Property 4: Recursive Directory Traversal

*For any* directory structure, when analyzing with recursive flag enabled, the system SHALL analyze all supported files in the directory and all subdirectories.

**Validates: Requirements 2.1**

### Property 5: Non-Recursive Directory Analysis

*For any* directory structure, when analyzing with recursive flag disabled, the system SHALL analyze only files in the immediate directory and not traverse subdirectories.

**Validates: Requirements 2.2**

### Property 6: Aggregation Correctness

*For any* directory analysis, the aggregated complexity metrics (average, maximum) SHALL correctly reflect the individual file metrics.

**Validates: Requirements 2.3**

### Property 7: Multi-Language Detection

*For any* directory containing files in multiple supported languages, the system SHALL correctly detect and analyze each file with the appropriate language-specific analyzer.

**Validates: Requirements 2.4**

### Property 8: Threshold Round-Trip

*For any* complexity metric type (cyclomatic or cognitive) and threshold value, setting the threshold then retrieving it SHALL return the same value.

**Validates: Requirements 3.1, 3.2, 3.5**

### Property 9: Threshold Violation Detection

*For any* configured threshold and set of functions, all functions with complexity exceeding the threshold SHALL be flagged as violations.

**Validates: Requirements 3.3**

### Property 10: Refactoring Suggestion Generation

*For any* function exceeding complexity thresholds, the system SHALL generate refactoring suggestions that include issue types and actionable recommendations.

**Validates: Requirements 4.1, 4.2, 4.3**

### Property 11: Suggestion Prioritization

*For any* function with multiple complexity issues, the generated suggestions SHALL include priority values indicating relative importance.

**Validates: Requirements 4.4**

### Property 12: No Suggestions for Simple Code

*For any* function with complexity below all configured thresholds, the system SHALL not generate refactoring suggestions.

**Validates: Requirements 4.5**

### Property 13: Report Format Validity

*For any* analysis results and requested format (JSON, HTML, Markdown), the generated report SHALL be valid and parseable in that format.

**Validates: Requirements 5.1, 5.2, 5.3**

### Property 14: Report Completeness

*For any* generated report, the report SHALL include summary statistics (average complexity, highest complexity, files analyzed) and a list of functions exceeding thresholds.

**Validates: Requirements 5.4, 5.5**

### Property 15: Trend Data Time Filtering

*For any* trend analysis request with a specified time period, all returned data points SHALL fall within the requested time period.

**Validates: Requirements 6.1**

### Property 16: Trend Direction Calculation

*For any* trend analysis with sufficient historical data, the system SHALL calculate and return a trend direction (increasing, decreasing, or stable).

**Validates: Requirements 6.4**

### Property 17: New Function Detection

*For any* function appearing in trend analysis for the first time, the system SHALL mark it as new in the trend report.

**Validates: Requirements 6.5**

### Property 18: Multi-Language Support

*For any* valid code file in a supported language (Python, JavaScript, TypeScript, Java, C#, Go), the system SHALL successfully analyze the file and return complexity metrics.

**Validates: Requirements 7.1, 7.2, 7.3, 7.4, 7.5, 7.6**

### Property 19: Unsupported Language Error

*For any* unsupported language identifier, the system SHALL return an error message listing all supported languages.

**Validates: Requirements 7.7**

### Property 20: Language Auto-Detection

*For any* file with a recognized extension, when no language is explicitly provided, the system SHALL correctly auto-detect the language from the file extension.

**Validates: Requirements 7.8**

### Property 21: CI/CD Exit Code - Violations

*For any* analysis in CI/CD mode where at least one function exceeds thresholds, the system SHALL exit with a non-zero status code.

**Validates: Requirements 8.1**

### Property 22: CI/CD Exit Code - Success

*For any* analysis in CI/CD mode where all functions are within thresholds, the system SHALL exit with a zero status code.

**Validates: Requirements 8.2**

### Property 23: Baseline Comparison

*For any* analysis with a configured baseline file, the system SHALL compare current complexity against the baseline and report differences.

**Validates: Requirements 8.4**

### Property 24: Baseline Tolerance Enforcement

*For any* analysis where complexity increases beyond baseline tolerance, the system SHALL fail the CI/CD check with a non-zero exit code.

**Validates: Requirements 8.5**

### Property 25: Configuration File Loading

*For any* valid configuration file in the project root, the system SHALL load and apply all settings from the file.

**Validates: Requirements 9.1, 9.2, 9.3**

### Property 26: Exclude Pattern Application

*For any* exclude pattern in the configuration file, files matching the pattern SHALL be skipped during directory analysis.

**Validates: Requirements 9.4**

### Property 27: Invalid Configuration Handling

*For any* invalid or malformed configuration file, the system SHALL return a descriptive error and fall back to default settings.

**Validates: Requirements 9.5**

### Property 28: Performance Bounds

*For any* file under 1000 lines of code, single-file analysis SHALL complete within 2 seconds.

**Validates: Requirements 10.1**

### Property 29: Graceful Interruption

*For any* analysis that is interrupted (SIGINT, SIGTERM), the system SHALL clean up resources and exit gracefully without leaving orphaned processes or file locks.

**Validates: Requirements 10.5**

## Error Handling

### Error Categories

**File System Errors**:
- File not found: Return clear error with file path
- Permission denied: Return error indicating access issue
- Invalid path: Return error with path validation message

**Analysis Errors**:
- Syntax errors: Return error with line number and description
- Unsupported language: Return error listing supported languages
- Empty file: Return result with zero functions analyzed

**Configuration Errors**:
- Invalid config file: Log warning, use defaults, continue
- Invalid threshold value: Return error, require positive numbers
- Missing required fields: Return error listing required fields

**Resource Errors**:
- Out of memory: Process files in batches, log warning
- Timeout: Return partial results with timeout indication
- Disk full: Return error, clean up temporary files

### Error Response Format

All errors follow a consistent structure:

```python
{
    "success": false,
    "error": {
        "code": "FILE_NOT_FOUND",
        "message": "File not found: /path/to/file.py",
        "details": {
            "path": "/path/to/file.py",
            "suggestion": "Check that the file path is correct"
        }
    }
}
```

### Recovery Strategies

**Partial Failures**: When analyzing multiple files, continue processing remaining files if one fails. Include failed files in error summary.

**Timeout Handling**: If analysis exceeds timeout (default 30s per file), return partial results with timeout flag.

**Resource Exhaustion**: Implement circuit breaker pattern - if 3 consecutive files fail with resource errors, stop analysis and report issue.

## Testing Strategy

### Dual Testing Approach

The Code Complexity Analyzer Power requires both unit testing and property-based testing for comprehensive coverage:

**Unit Tests**: Verify specific examples, edge cases, and error conditions
- Test specific language parsers with known code samples
- Test report formatters with fixed input data
- Test configuration loading with sample config files
- Test error handling with specific error scenarios

**Property Tests**: Verify universal properties across all inputs
- Test that complexity calculation works for any valid code
- Test that threshold detection works for any threshold value
- Test that report generation works for any analysis results
- Test that language detection works for any file extension

Together, these approaches provide comprehensive coverage where unit tests catch concrete bugs and property tests verify general correctness.

### Property-Based Testing Configuration

**Testing Library**: Use `hypothesis` for Python implementation

**Test Configuration**:
- Minimum 100 iterations per property test
- Each property test references its design document property
- Tag format: **Feature: code-complexity-analyzer, Property {number}: {property_text}**

**Example Property Test**:
```python
from hypothesis import given, strategies as st
import pytest

@given(
    threshold=st.integers(min_value=1, max_value=100),
    complexity=st.integers(min_value=0, max_value=200)
)
def test_threshold_violation_detection(threshold, complexity):
    """
    Feature: code-complexity-analyzer
    Property 9: Threshold Violation Detection
    
    For any configured threshold and complexity value,
    functions exceeding the threshold are flagged.
    """
    manager = ThresholdManager()
    manager.set_threshold("cyclomatic", threshold)
    
    function = FunctionComplexity(
        name="test_func",
        cyclomatic_complexity=complexity,
        cognitive_complexity=0
    )
    
    result = manager.check_violations(function)
    
    if complexity > threshold:
        assert result.exceeds_threshold is True
        assert "cyclomatic" in result.threshold_violations
    else:
        assert result.exceeds_threshold is False
```

### Test Coverage Requirements

**Core Functionality**:
- All MCP tools must have integration tests
- All complexity analyzers must have language-specific tests
- All report formatters must have format validation tests

**Edge Cases**:
- Empty files
- Files with only comments
- Files with no functions
- Very large files (>10,000 lines)
- Deeply nested code structures

**Error Conditions**:
- Invalid file paths
- Syntax errors in code
- Unsupported languages
- Invalid configuration
- Resource exhaustion scenarios

### Integration Testing

**MCP Server Testing**: Test all tools through the MCP interface to ensure correct parameter handling and response formatting.

**End-to-End Workflows**:
1. Analyze file → Generate report → Verify report contents
2. Set thresholds → Analyze file → Verify violations detected
3. Analyze directory → Track trends → Verify trend calculation
4. Load config → Analyze with config → Verify config applied

**CI/CD Integration Testing**: Test the complete CI/CD workflow including exit codes, baseline comparison, and output formatting.

## Implementation Notes

### Language Analyzer Selection

**Radon** (Python-specific):
- Excellent Python support
- Calculates cyclomatic and cognitive complexity
- Provides maintainability index
- Fast and reliable

**Lizard** (Multi-language):
- Supports C/C++, Java, JavaScript, TypeScript, C#, Go, and more
- Calculates cyclomatic complexity
- Provides lines of code metrics
- Good performance on large codebases

**Custom Analyzers**:
- Implement cognitive complexity for languages not supported by Lizard
- Add domain-specific complexity metrics as needed

### Performance Optimization

**Caching**: Cache analysis results with file hash to avoid re-analyzing unchanged files.

**Parallel Processing**: Use process pool for directory analysis to leverage multiple cores.

**Incremental Analysis**: Support analyzing only changed files in CI/CD mode.

**Memory Management**: Stream large files instead of loading entirely into memory.

### Configuration File Format

Support `.complexity.json` or `.complexity.yaml` in project root:

```json
{
  "thresholds": {
    "cyclomatic": 10,
    "cognitive": 15,
    "language_specific": {
      "python": {"cyclomatic": 8},
      "javascript": {"cognitive": 12}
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
  }
}
```

### Trend Storage

Use SQLite database for trend storage:

```sql
CREATE TABLE complexity_history (
    id INTEGER PRIMARY KEY,
    file_path TEXT NOT NULL,
    function_name TEXT NOT NULL,
    timestamp DATETIME NOT NULL,
    cyclomatic_complexity INTEGER NOT NULL,
    cognitive_complexity INTEGER NOT NULL,
    commit_hash TEXT,
    UNIQUE(file_path, function_name, timestamp)
);

CREATE INDEX idx_file_function ON complexity_history(file_path, function_name);
CREATE INDEX idx_timestamp ON complexity_history(timestamp);
```

### MCP Server Implementation

The MCP server should:
- Validate all input parameters
- Provide clear error messages
- Support async operations for long-running analyses
- Implement rate limiting to prevent resource exhaustion
- Log all operations for debugging

### Refactoring Suggestion Engine

Implement pattern matching for common complexity issues:

**High Cyclomatic Complexity**:
- Detect: Many if/else branches
- Suggest: Extract methods, use polymorphism, simplify conditions

**High Cognitive Complexity**:
- Detect: Deep nesting, complex boolean logic
- Suggest: Early returns, guard clauses, extract nested logic

**Too Many Parameters**:
- Detect: Function with >5 parameters
- Suggest: Parameter objects, builder pattern

**Long Functions**:
- Detect: Functions >50 lines
- Suggest: Extract methods, single responsibility principle
