# Design Document: Property-Based Testing Power

## Overview

The Property-Based Testing Power provides a comprehensive integration layer between Kiro and property-based testing frameworks (Hypothesis for Python, fast-check for JavaScript/TypeScript). The power enables developers to generate, execute, and analyze property-based tests through MCP servers that wrap the underlying PBT engines.

The design follows a plugin architecture where language-specific adapters communicate with MCP servers, providing a unified interface for property-based testing regardless of the target language. The system handles test generation, execution, shrinking, reporting, and integration with existing test frameworks.

### Key Design Principles

1. **Language Agnostic Interface**: Provide a consistent API across Python and JavaScript/TypeScript
2. **Framework Integration**: Seamlessly integrate with pytest, jest, and vitest
3. **Intelligent Generation**: Leverage type information to automatically create appropriate test strategies
4. **Developer Experience**: Prioritize clear error messages, helpful diagnostics, and comprehensive documentation
5. **Performance**: Optimize for fast test execution and efficient resource usage

## Architecture

### High-Level Architecture

```mermaid
graph TB
    subgraph "Kiro IDE"
        UI[User Interface]
        Core[Power Core]
    end
    
    subgraph "MCP Layer"
        HypMCP[hypothesis-mcp-server]
        FCMCP[fast-check-mcp-server]
    end
    
    subgraph "PBT Engines"
        Hyp[Hypothesis Library]
        FC[fast-check Library]
    end
    
    subgraph "Test Frameworks"
        Pytest[pytest]
        Jest[jest/vitest]
    end
    
    UI --> Core
    Core --> HypMCP
    Core --> FCMCP
    HypMCP --> Hyp
    FCMCP --> FC
    Hyp --> Pytest
    FC --> Jest
```

### Component Layers

**Layer 1: Power Core**
- Orchestrates all property-based testing operations
- Routes requests to appropriate language adapters
- Manages configuration and state
- Provides unified API to Kiro IDE

**Layer 2: Language Adapters**
- Python Adapter: Interfaces with hypothesis-mcp-server
- JavaScript/TypeScript Adapter: Interfaces with fast-check-mcp-server
- Handles language-specific type analysis and code generation

**Layer 3: MCP Servers**
- hypothesis-mcp-server: Wraps Hypothesis library, provides MCP tools
- fast-check-mcp-server: Wraps fast-check library, provides MCP tools
- Executes property tests and returns results

**Layer 4: PBT Engines**
- Hypothesis: Python property-based testing library
- fast-check: JavaScript/TypeScript property-based testing library

**Layer 5: Test Framework Integration**
- pytest integration for Python
- jest/vitest integration for JavaScript/TypeScript

## Components and Interfaces

### 1. Power Core (`PropertyTestingPower`)

**Responsibilities:**
- Initialize and manage MCP server connections
- Route test generation/execution requests to appropriate adapters
- Aggregate results from multiple test runs
- Manage global configuration

**Key Methods:**
```python
class PropertyTestingPower:
    async def initialize() -> None
        """Initialize MCP server connections and verify availability."""
    
    async def generate_property_test(
        function_signature: FunctionSignature,
        language: Language
    ) -> PropertyTest
        """Generate a property test from a function signature."""
    
    async def execute_property_test(
        test: PropertyTest,
        config: TestConfig
    ) -> TestResult
        """Execute a property test with given configuration."""
    
    async def get_coverage_report(
        test_suite: str
    ) -> CoverageReport
        """Generate coverage report for a test suite."""
```

### 2. Python Adapter (`PythonPropertyAdapter`)

**Responsibilities:**
- Analyze Python type annotations
- Generate Hypothesis strategies from types
- Format test code using Hypothesis decorators
- Parse Hypothesis test results

**Key Methods:**
```python
class PythonPropertyAdapter:
    async def analyze_function(
        source_code: str
    ) -> FunctionSignature
        """Extract type information from Python function."""
    
    async def create_strategy(
        type_annotation: TypeAnnotation
    ) -> HypothesisStrategy
        """Create Hypothesis strategy from type annotation."""
    
    async def generate_test_code(
        function_name: str,
        strategies: List[HypothesisStrategy],
        property_assertion: str
    ) -> str
        """Generate complete Hypothesis test function."""
    
    async def execute_via_mcp(
        test_code: str,
        config: TestConfig
    ) -> TestResult
        """Execute test via hypothesis-mcp-server."""
```

### 3. JavaScript/TypeScript Adapter (`JSPropertyAdapter`)

**Responsibilities:**
- Analyze TypeScript type annotations
- Generate fast-check arbitraries from types
- Format test code using fast-check API
- Parse fast-check test results

**Key Methods:**
```typescript
class JSPropertyAdapter {
    async analyzeFunction(
        sourceCode: string
    ): Promise<FunctionSignature>
        // Extract type information from TS function
    
    async createArbitrary(
        typeAnnotation: TypeAnnotation
    ): Promise<FastCheckArbitrary>
        // Create fast-check arbitrary from type
    
    async generateTestCode(
        functionName: string,
        arbitraries: FastCheckArbitrary[],
        propertyAssertion: string
    ): Promise<string>
        // Generate complete fast-check test
    
    async executeViaMCP(
        testCode: string,
        config: TestConfig
    ): Promise<TestResult>
        // Execute test via fast-check-mcp-server
}
```

### 4. Strategy Builder (`StrategyBuilder`)

**Responsibilities:**
- Map types to appropriate generators
- Handle complex types (unions, generics, custom classes)
- Manage custom strategy registry
- Validate generated strategies

**Key Methods:**
```python
class StrategyBuilder:
    def register_custom_strategy(
        type_name: str,
        strategy_factory: Callable
    ) -> None
        """Register a custom generator for a type."""
    
    def build_strategy(
        type_annotation: TypeAnnotation,
        constraints: Optional[Constraints]
    ) -> Strategy
        """Build a strategy for the given type."""
    
    def validate_strategy(
        strategy: Strategy,
        expected_type: Type
    ) -> bool
        """Verify strategy produces correct type."""
```

### 5. Test Executor (`TestExecutor`)

**Responsibilities:**
- Execute property tests via MCP servers
- Handle timeouts and retries
- Manage parallel test execution
- Collect and aggregate results

**Key Methods:**
```python
class TestExecutor:
    async def execute_single(
        test: PropertyTest,
        config: TestConfig
    ) -> TestResult
        """Execute a single property test."""
    
    async def execute_batch(
        tests: List[PropertyTest],
        config: TestConfig
    ) -> List[TestResult]
        """Execute multiple tests in parallel."""
    
    async def execute_with_retry(
        test: PropertyTest,
        max_retries: int
    ) -> TestResult
        """Execute test with retry logic for transient failures."""
```

### 6. Shrinking Engine (`ShrinkingEngine`)

**Responsibilities:**
- Coordinate shrinking process via MCP servers
- Track shrinking progress
- Validate minimal counterexamples
- Report shrinking statistics

**Key Methods:**
```python
class ShrinkingEngine:
    async def shrink_counterexample(
        original: Counterexample,
        test: PropertyTest,
        timeout: int = 60
    ) -> ShrinkResult
        """Shrink a counterexample to minimal form."""
    
    async def verify_counterexample(
        counterexample: Counterexample,
        test: PropertyTest
    ) -> bool
        """Verify counterexample still fails the test."""
```

### 7. Coverage Tracker (`CoverageTracker`)

**Responsibilities:**
- Record test execution statistics
- Track input distributions
- Identify coverage gaps
- Generate coverage reports

**Key Methods:**
```python
class CoverageTracker:
    def record_test_run(
        test_id: str,
        examples_tested: int,
        input_distribution: Dict[str, int]
    ) -> None
        """Record statistics from a test run."""
    
    def get_coverage_summary(
        test_suite: str
    ) -> CoverageSummary
        """Get coverage summary for a test suite."""
    
    def identify_gaps(
        test_suite: str
    ) -> List[CoverageGap]
        """Identify properties with low coverage."""
```

### 8. Counterexample Store (`CounterexampleStore`)

**Responsibilities:**
- Persist failing counterexamples
- Retrieve saved counterexamples for regression testing
- Clean up obsolete counterexamples
- Export counterexamples as unit tests

**Key Methods:**
```python
class CounterexampleStore:
    async def save_counterexample(
        test_id: str,
        counterexample: Counterexample
    ) -> None
        """Save a failing counterexample."""
    
    async def get_counterexamples(
        test_id: str
    ) -> List[Counterexample]
        """Retrieve saved counterexamples for a test."""
    
    async def export_as_unit_test(
        counterexample: Counterexample,
        framework: TestFramework
    ) -> str
        """Export counterexample as a unit test."""
```

### 9. Report Generator (`ReportGenerator`)

**Responsibilities:**
- Generate test result reports
- Format counterexamples for display
- Create coverage visualizations
- Export reports in multiple formats

**Key Methods:**
```python
class ReportGenerator:
    def generate_summary(
        results: List[TestResult]
    ) -> TestSummary
        """Generate summary report of test results."""
    
    def format_counterexample(
        counterexample: Counterexample,
        format: ReportFormat
    ) -> str
        """Format counterexample for display."""
    
    def export_report(
        report: TestReport,
        format: ReportFormat,
        output_path: str
    ) -> None
        """Export report to file."""
```

## Data Models

### FunctionSignature

```python
@dataclass
class FunctionSignature:
    """Represents a function's type signature."""
    name: str
    parameters: List[Parameter]
    return_type: TypeAnnotation
    source_location: SourceLocation
    language: Language
```

### Parameter

```python
@dataclass
class Parameter:
    """Represents a function parameter."""
    name: str
    type_annotation: TypeAnnotation
    default_value: Optional[Any]
    constraints: Optional[Constraints]
```

### TypeAnnotation

```python
@dataclass
class TypeAnnotation:
    """Represents a type annotation."""
    base_type: str  # e.g., "int", "str", "List"
    generic_args: List[TypeAnnotation]  # For List[int], etc.
    is_optional: bool
    is_union: bool
    union_types: List[TypeAnnotation]
    custom_type: Optional[str]  # For user-defined types
```

### PropertyTest

```python
@dataclass
class PropertyTest:
    """Represents a property-based test."""
    id: str
    name: str
    function_signature: FunctionSignature
    property_assertion: str
    strategies: List[Strategy]
    test_code: str
    language: Language
    framework: TestFramework
    metadata: Dict[str, Any]
```

### Strategy

```python
@dataclass
class Strategy:
    """Represents a test data generation strategy."""
    parameter_name: str
    type_annotation: TypeAnnotation
    generator_code: str  # Hypothesis strategy or fast-check arbitrary
    constraints: Optional[Constraints]
    custom: bool  # True if user-defined
```

### TestConfig

```python
@dataclass
class TestConfig:
    """Configuration for test execution."""
    num_examples: int = 100
    timeout_seconds: int = 60
    seed: Optional[int] = None
    enable_shrinking: bool = True
    max_shrink_time: int = 60
    parallel: bool = True
    quick_mode: bool = False  # Fewer examples for CI/CD
    verbosity: int = 1
```

### TestResult

```python
@dataclass
class TestResult:
    """Result of a property test execution."""
    test_id: str
    status: TestStatus  # PASSED, FAILED, TIMEOUT, ERROR
    examples_tested: int
    execution_time: float
    counterexample: Optional[Counterexample]
    shrink_result: Optional[ShrinkResult]
    seed: int
    error_message: Optional[str]
    input_distribution: Dict[str, int]
```

### Counterexample

```python
@dataclass
class Counterexample:
    """A failing test input."""
    test_id: str
    inputs: Dict[str, Any]  # parameter_name -> value
    expected_output: Optional[Any]
    actual_output: Optional[Any]
    exception: Optional[str]
    timestamp: datetime
    is_minimal: bool
```

### ShrinkResult

```python
@dataclass
class ShrinkResult:
    """Result of shrinking process."""
    original_counterexample: Counterexample
    minimal_counterexample: Counterexample
    shrink_steps: int
    shrink_time: float
    improvement_ratio: float  # How much simpler the minimal example is
```

### CoverageReport

```python
@dataclass
class CoverageReport:
    """Coverage report for a test suite."""
    test_suite: str
    total_properties: int
    properties_tested: int
    total_examples: int
    input_distributions: Dict[str, Dict[str, int]]  # test_id -> distribution
    coverage_gaps: List[CoverageGap]
    timestamp: datetime
```

### CoverageGap

```python
@dataclass
class CoverageGap:
    """Identified gap in property coverage."""
    test_id: str
    property_name: str
    examples_tested: int
    recommended_examples: int
    reason: str  # Why this is considered a gap
```

### TestStatus

```python
class TestStatus(Enum):
    """Status of a property test."""
    PASSED = "passed"
    FAILED = "failed"
    TIMEOUT = "timeout"
    ERROR = "error"
    SKIPPED = "skipped"
```

### Language

```python
class Language(Enum):
    """Supported programming languages."""
    PYTHON = "python"
    JAVASCRIPT = "javascript"
    TYPESCRIPT = "typescript"
```

### TestFramework

```python
class TestFramework(Enum):
    """Supported test frameworks."""
    PYTEST = "pytest"
    JEST = "jest"
    VITEST = "vitest"
```

### ReportFormat

```python
class ReportFormat(Enum):
    """Supported report formats."""
    JSON = "json"
    HTML = "html"
    MARKDOWN = "markdown"
    TEXT = "text"
```

## MCP Server Interfaces

### hypothesis-mcp-server Tools

**Tool: generate_hypothesis_test**
- Input: Function signature, type annotations, property assertion
- Output: Complete Hypothesis test code with strategies

**Tool: execute_hypothesis_test**
- Input: Test code, configuration (num_examples, seed, etc.)
- Output: Test result with pass/fail status, counterexamples

**Tool: shrink_counterexample**
- Input: Original counterexample, test code
- Output: Minimal counterexample after shrinking

**Tool: analyze_python_types**
- Input: Python source code
- Output: Extracted type annotations and function signatures

**Tool: create_custom_strategy**
- Input: Type name, generation logic
- Output: Registered custom Hypothesis strategy

### fast-check-mcp-server Tools

**Tool: generate_fastcheck_test**
- Input: Function signature, type annotations, property assertion
- Output: Complete fast-check test code with arbitraries

**Tool: execute_fastcheck_test**
- Input: Test code, configuration (numRuns, seed, etc.)
- Output: Test result with pass/fail status, counterexamples

**Tool: shrink_counterexample**
- Input: Original counterexample, test code
- Output: Minimal counterexample after shrinking

**Tool: analyze_typescript_types**
- Input: TypeScript source code
- Output: Extracted type annotations and function signatures

**Tool: create_custom_arbitrary**
- Input: Type name, generation logic
- Output: Registered custom fast-check arbitrary

## Workflow Examples

### Workflow 1: Generate Property Test from Function

```mermaid
sequenceDiagram
    participant User
    participant PowerCore
    participant PythonAdapter
    participant HypMCP
    participant Hypothesis
    
    User->>PowerCore: generate_property_test(function_code)
    PowerCore->>PythonAdapter: analyze_function(function_code)
    PythonAdapter->>HypMCP: analyze_python_types(function_code)
    HypMCP->>Hypothesis: parse AST, extract types
    Hypothesis-->>HypMCP: FunctionSignature
    HypMCP-->>PythonAdapter: FunctionSignature
    PythonAdapter->>PythonAdapter: create_strategies(types)
    PythonAdapter->>PythonAdapter: generate_test_code()
    PythonAdapter-->>PowerCore: PropertyTest
    PowerCore-->>User: PropertyTest with generated code
```

### Workflow 2: Execute Property Test with Shrinking

```mermaid
sequenceDiagram
    participant User
    participant PowerCore
    participant TestExecutor
    participant HypMCP
    participant ShrinkingEngine
    
    User->>PowerCore: execute_property_test(test, config)
    PowerCore->>TestExecutor: execute_single(test, config)
    TestExecutor->>HypMCP: execute_hypothesis_test(test_code, config)
    HypMCP-->>TestExecutor: TestResult (FAILED, counterexample)
    TestExecutor->>ShrinkingEngine: shrink_counterexample(counterexample)
    ShrinkingEngine->>HypMCP: shrink_counterexample(counterexample)
    HypMCP-->>ShrinkingEngine: ShrinkResult (minimal)
    ShrinkingEngine-->>TestExecutor: ShrinkResult
    TestExecutor->>CounterexampleStore: save_counterexample(minimal)
    TestExecutor-->>PowerCore: TestResult with minimal counterexample
    PowerCore-->>User: Display failure with minimal example
```

### Workflow 3: Coverage Tracking and Reporting

```mermaid
sequenceDiagram
    participant User
    participant PowerCore
    participant CoverageTracker
    participant ReportGenerator
    
    User->>PowerCore: get_coverage_report(test_suite)
    PowerCore->>CoverageTracker: get_coverage_summary(test_suite)
    CoverageTracker->>CoverageTracker: aggregate_test_runs()
    CoverageTracker->>CoverageTracker: identify_gaps()
    CoverageTracker-->>PowerCore: CoverageSummary
    PowerCore->>ReportGenerator: generate_report(summary)
    ReportGenerator->>ReportGenerator: format_coverage_data()
    ReportGenerator->>ReportGenerator: create_visualizations()
    ReportGenerator-->>PowerCore: CoverageReport
    PowerCore-->>User: Display coverage report
```
