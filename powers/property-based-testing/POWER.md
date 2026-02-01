# Property-Based Testing Power

Generate and execute property-based tests automatically from your Python code.

## Overview

The Property-Based Testing Power helps you write better tests by automatically generating test cases based on the properties your code should satisfy. Instead of writing individual test cases, you define universal properties that should hold for all inputs, and the power generates hundreds of test cases to verify them.

**MVP Features (Python-only):**
- Automatic test generation from type-annotated Python functions
- Integration with Hypothesis for property-based testing
- Intelligent test data generation based on type annotations
- Counterexample shrinking to find minimal failing cases
- Pytest integration for seamless workflow

**Coming in Full Release:**
- JavaScript/TypeScript support with fast-check
- Coverage tracking and gap identification
- Custom strategy builders
- Parallel test execution
- Advanced reporting and analytics

## Key Features

### 1. Automatic Test Generation

Analyze Python functions and generate property-based tests automatically:

```python
# Your function
def add(a: int, b: int) -> int:
    return a + b

# Generated property test
@given(a=st.integers(), b=st.integers())
def test_add_commutative(a, b):
    assert add(a, b) == add(b, a)
```

### 2. Type-Based Strategy Creation

Automatically maps Python type annotations to Hypothesis strategies:

- `int` → `st.integers()`
- `str` → `st.text()`
- `List[int]` → `st.lists(st.integers())`
- `Optional[str]` → `st.one_of(st.none(), st.text())`
- And more...

### 3. Intelligent Shrinking

When a test fails, automatically finds the minimal counterexample:

```
Original failing input: [5, 3, 8, 1, 9, 2, 7, 4, 6]
Shrunk to minimal:      [1, 0]
```

### 4. Clear Error Messages

Get actionable error messages with remediation steps:

```
Configuration Error: Invalid configuration
- Check that num_examples is at least 1
- Verify timeout_seconds is positive
- Ensure seed is between 0 and 2^32-1
```

### 5. Pytest Integration

Works seamlessly with your existing pytest workflow:

```bash
# Run all tests including property tests
pytest

# Run only property tests
pytest -m property

# Run with verbose output
pytest -v
```

## Installation

### Prerequisites

- Python 3.8 or higher
- pip package manager

### Install the Power

```bash
# Install the property-based-testing power
pip install -e powers/property-based-testing

# Install Hypothesis (required)
pip install hypothesis

# Install pytest (if not already installed)
pip install pytest
```

### Configure MCP Server

The power uses an MCP server to communicate with Hypothesis. Configure it in your `.kiro/settings/mcp.json`:

```json
{
  "mcpServers": {
    "hypothesis-mcp-server": {
      "command": "node",
      "args": ["powers/property-based-testing/mcp-servers/hypothesis-mcp-server/dist/index.js"],
      "disabled": false
    }
  }
}
```

## Quick Start

### 1. Write a Function with Type Annotations

```python
# src/math_utils.py
def multiply(a: int, b: int) -> int:
    """Multiply two integers."""
    return a * b
```

### 2. Generate a Property Test

Use the power to analyze your function and generate a test:

```python
from property_based_testing import PropertyTestingPower

# Initialize the power
power = PropertyTestingPower()
await power.initialize()

# Analyze the function
signature = await power.analyze_function(
    file_path="src/math_utils.py",
    function_name="multiply"
)

# Generate a property test
test_code = await power.generate_property_test(
    signature=signature,
    property_assertion="multiply(a, b) == multiply(b, a)"  # Commutative property
)

print(test_code)
```

### 3. Run the Test

```bash
pytest tests/test_math_utils.py -v
```

### 4. Review Results

```
tests/test_math_utils.py::test_multiply_commutative PASSED [100 examples]

Property-Based Test Summary
Total property tests: 1
Passed: 1
Failed: 0
```

## Common Property Patterns

### 1. Round-Trip Properties

Data that goes through encoding/decoding should remain unchanged:

```python
@given(data=st.text())
def test_json_round_trip(data):
    encoded = json.dumps(data)
    decoded = json.loads(encoded)
    assert decoded == data
```

### 2. Invariant Properties

Certain properties should always hold:

```python
@given(lst=st.lists(st.integers()))
def test_sort_preserves_length(lst):
    sorted_lst = sorted(lst)
    assert len(sorted_lst) == len(lst)
```

### 3. Metamorphic Properties

Transforming inputs in specific ways should transform outputs predictably:

```python
@given(x=st.integers(), y=st.integers())
def test_add_commutative(x, y):
    assert add(x, y) == add(y, x)
```

### 4. Oracle Properties

Compare against a known-correct reference implementation:

```python
@given(lst=st.lists(st.integers()))
def test_custom_sort_matches_builtin(lst):
    assert custom_sort(lst) == sorted(lst)
```

## Configuration

### Test Configuration

Control test execution with `TestConfig`:

```python
from property_based_testing.models import TestConfig

config = TestConfig(
    num_examples=100,        # Number of test cases to generate
    timeout_seconds=60,      # Timeout for test execution
    seed=42,                 # Random seed for reproducibility
    enable_shrinking=True,   # Enable counterexample shrinking
    max_shrink_time=60,      # Maximum time for shrinking
    verbosity=1              # 0=quiet, 1=normal, 2=verbose
)
```

### Strategy Constraints

Add constraints to generated test data:

```python
from property_based_testing.models import Constraints

constraints = Constraints(
    min_value=0,
    max_value=100,
    min_length=1,
    max_length=10
)
```

## Troubleshooting

### Common Issues

**Issue: "No type annotations found"**
- Solution: Add type annotations to your function parameters and return type

**Issue: "Unsupported type"**
- Solution: Use basic Python types (int, str, list, dict) or provide custom strategies

**Issue: "Test timeout"**
- Solution: Increase `timeout_seconds` in TestConfig or optimize your function

**Issue: "MCP server not responding"**
- Solution: Check that the hypothesis-mcp-server is running and configured correctly

### Getting Help

- Check the [troubleshooting guide](./docs/troubleshooting.md)
- Review [common patterns](./docs/getting-started.md)
- See [type strategies reference](./docs/type-strategies.md)

## Performance Tips

1. **Start with fewer examples**: Use `num_examples=10` during development, increase for CI/CD
2. **Use constraints**: Narrow the input space with constraints to speed up generation
3. **Enable quick mode**: Use `quick_mode=True` for faster CI/CD runs
4. **Profile slow tests**: Identify bottlenecks in generation vs execution

## Next Steps

- Read the [Getting Started Guide](./docs/getting-started.md) for a detailed tutorial
- Learn about [Type Strategies](./docs/type-strategies.md) for advanced type mapping
- Explore [Framework Integration](./docs/framework-integration.md) for pytest setup

## Requirements

- Python 3.8+
- Hypothesis 6.0+
- pytest 7.0+ (for pytest integration)
- Node.js 16+ (for MCP server)

## License

MIT License - see LICENSE file for details

## Support

For issues, questions, or contributions:
- GitHub Issues: [property-based-testing-power/issues](https://github.com/kiro/powers/property-based-testing/issues)
- Documentation: [https://kiro.dev/powers/pbt](https://kiro.dev/powers/pbt)
- Community: [Kiro Discord](https://discord.gg/kiro)
