# Getting Started with Property-Based Testing

This guide will walk you through your first property-based tests using the Property-Based Testing Power.

## What is Property-Based Testing?

Property-based testing is a testing approach where you define **properties** (universal truths) that should hold for all inputs, rather than writing individual test cases.

**Example-based testing:**
```python
def test_add():
    assert add(2, 3) == 5
    assert add(0, 0) == 0
    assert add(-1, 1) == 0
```

**Property-based testing:**
```python
@given(a=st.integers(), b=st.integers())
def test_add_commutative(a, b):
    assert add(a, b) == add(b, a)  # Works for ALL integers
```

The property-based test automatically generates hundreds of test cases, including edge cases you might not think of.

## Prerequisites

Before starting, ensure you have:

1. Python 3.8 or higher installed
2. The Property-Based Testing Power installed
3. Hypothesis installed (`pip install hypothesis`)
4. pytest installed (`pip install pytest`)

## Tutorial: Your First Property Test

### Step 1: Write a Function

Let's start with a simple function that reverses a string:

```python
# src/string_utils.py
def reverse_string(s: str) -> str:
    """Reverse a string."""
    return s[::-1]
```

**Important:** Notice the type annotations (`s: str` and `-> str`). These are required for automatic test generation.

### Step 2: Identify a Property

What property should `reverse_string` satisfy? Here are some ideas:

1. **Double reversal returns original**: `reverse(reverse(s)) == s`
2. **Length preservation**: `len(reverse(s)) == len(s)`
3. **Character preservation**: `set(reverse(s)) == set(s)`

Let's use the double reversal property.

### Step 3: Generate the Test

Use the power to generate a property test:

```python
from property_based_testing import PropertyTestingPower
from property_based_testing.models import TestConfig
import asyncio

async def generate_test():
    # Initialize the power
    power = PropertyTestingPower()
    await power.initialize()
    
    # Analyze the function
    signature = await power.python_adapter.analyze_function(
        file_path="src/string_utils.py",
        function_name="reverse_string"
    )
    
    # Generate test code
    test_code = await power.python_adapter.generate_test_code(
        signature=signature,
        property_assertion="reverse_string(reverse_string(s)) == s"
    )
    
    print(test_code)

# Run the generator
asyncio.run(generate_test())
```

This will output:

```python
from hypothesis import given
import hypothesis.strategies as st
from src.string_utils import reverse_string

@given(s=st.text())
def test_reverse_string_double_reversal(s):
    """Property: Double reversal returns original."""
    assert reverse_string(reverse_string(s)) == s
```

### Step 4: Save and Run the Test

Save the generated test to `tests/test_string_utils.py` and run it:

```bash
pytest tests/test_string_utils.py -v
```

Output:

```
tests/test_string_utils.py::test_reverse_string_double_reversal PASSED [100 examples]

Property-Based Test Summary
Total property tests: 1
Passed: 1
Failed: 0
```

Congratulations! You've written your first property test. Hypothesis automatically generated 100 different strings and verified the property holds for all of them.

## Common Property Patterns

### 1. Round-Trip Properties

**Pattern:** Data that goes through a transformation and its inverse should remain unchanged.

**Example: JSON serialization**

```python
import json
from hypothesis import given
import hypothesis.strategies as st

@given(data=st.dictionaries(st.text(), st.integers()))
def test_json_round_trip(data):
    """JSON encode/decode should preserve data."""
    encoded = json.dumps(data)
    decoded = json.loads(encoded)
    assert decoded == data
```

**Example: Base64 encoding**

```python
import base64
from hypothesis import given
import hypothesis.strategies as st

@given(data=st.binary())
def test_base64_round_trip(data):
    """Base64 encode/decode should preserve data."""
    encoded = base64.b64encode(data)
    decoded = base64.b64decode(encoded)
    assert decoded == data
```

### 2. Invariant Properties

**Pattern:** Certain properties should always hold, regardless of input.

**Example: Sorting preserves elements**

```python
from hypothesis import given
import hypothesis.strategies as st

@given(lst=st.lists(st.integers()))
def test_sort_preserves_elements(lst):
    """Sorting should not add or remove elements."""
    sorted_lst = sorted(lst)
    assert len(sorted_lst) == len(lst)
    assert set(sorted_lst) == set(lst)
```

**Example: Set operations**

```python
from hypothesis import given
import hypothesis.strategies as st

@given(
    set1=st.sets(st.integers()),
    set2=st.sets(st.integers())
)
def test_set_union_commutative(set1, set2):
    """Set union should be commutative."""
    assert set1 | set2 == set2 | set1
```

### 3. Metamorphic Properties

**Pattern:** Transforming inputs in specific ways should transform outputs predictably.

**Example: Addition is commutative**

```python
from hypothesis import given
import hypothesis.strategies as st

@given(a=st.integers(), b=st.integers())
def test_add_commutative(a, b):
    """Addition should be commutative."""
    assert add(a, b) == add(b, a)
```

**Example: Multiplication by zero**

```python
from hypothesis import given
import hypothesis.strategies as st

@given(x=st.integers())
def test_multiply_by_zero(x):
    """Multiplying by zero should always give zero."""
    assert multiply(x, 0) == 0
```

### 4. Oracle Properties

**Pattern:** Compare against a known-correct reference implementation.

**Example: Custom sort vs built-in sort**

```python
from hypothesis import given
import hypothesis.strategies as st

@given(lst=st.lists(st.integers()))
def test_custom_sort_matches_builtin(lst):
    """Custom sort should match Python's built-in sort."""
    assert custom_sort(lst) == sorted(lst)
```

## Working with Constraints

Sometimes you need to constrain the generated test data. Use the `Constraints` model:

```python
from property_based_testing.models import Constraints

# Generate positive integers only
constraints = Constraints(
    min_value=1,
    max_value=1000
)

# Generate short strings only
constraints = Constraints(
    min_length=1,
    max_length=10
)

# Generate strings matching a pattern
constraints = Constraints(
    pattern=r"^[a-z]+$"  # Lowercase letters only
)
```

## Handling Failing Tests

When a property test fails, Hypothesis automatically shrinks the counterexample to find the minimal failing case.

**Example: Buggy implementation**

```python
def buggy_abs(x: int) -> int:
    """Absolute value (with a bug)."""
    if x < 0:
        return -x
    return x  # Bug: doesn't handle x == 0 correctly

@given(x=st.integers())
def test_abs_always_positive(x):
    """Absolute value should always be positive."""
    assert buggy_abs(x) >= 0
```

**Output:**

```
Falsifying example: test_abs_always_positive(x=0)

Counterexample: {'x': 0}
Expected: >= 0
Actual: 0

Shrunk in 3 steps from original: {'x': -42}
```

Hypothesis found that `x=0` fails the test and shrunk it from the original failing value of `-42`.

## Configuration Options

Control test execution with `TestConfig`:

```python
from property_based_testing.models import TestConfig

# Development: Fast feedback
dev_config = TestConfig(
    num_examples=10,
    timeout_seconds=30,
    verbosity=2
)

# CI/CD: Thorough testing
ci_config = TestConfig(
    num_examples=1000,
    timeout_seconds=300,
    seed=42,  # Reproducible
    enable_shrinking=True
)

# Quick mode: Minimal testing
quick_config = TestConfig(
    num_examples=5,
    quick_mode=True
)
```

## Best Practices

### 1. Start Simple

Begin with simple properties and gradually add more complex ones:

```python
# Start with this
@given(x=st.integers())
def test_abs_non_negative(x):
    assert abs(x) >= 0

# Then add this
@given(x=st.integers())
def test_abs_idempotent(x):
    assert abs(abs(x)) == abs(x)

# Then add this
@given(x=st.integers())
def test_abs_preserves_magnitude(x):
    assert abs(x) == abs(-x)
```

### 2. Use Descriptive Names

Make property names clear and descriptive:

```python
# Good
def test_sort_preserves_elements(lst):
    ...

# Bad
def test_sort(lst):
    ...
```

### 3. Test One Property at a Time

Each test should verify a single property:

```python
# Good: One property per test
@given(lst=st.lists(st.integers()))
def test_sort_preserves_length(lst):
    assert len(sorted(lst)) == len(lst)

@given(lst=st.lists(st.integers()))
def test_sort_is_ordered(lst):
    sorted_lst = sorted(lst)
    assert all(sorted_lst[i] <= sorted_lst[i+1] for i in range(len(sorted_lst)-1))

# Bad: Multiple properties in one test
@given(lst=st.lists(st.integers()))
def test_sort(lst):
    sorted_lst = sorted(lst)
    assert len(sorted_lst) == len(lst)  # Property 1
    assert all(sorted_lst[i] <= sorted_lst[i+1] for i in range(len(sorted_lst)-1))  # Property 2
```

### 4. Add Type Annotations

Always add type annotations to enable automatic test generation:

```python
# Good
def add(a: int, b: int) -> int:
    return a + b

# Bad: No type annotations
def add(a, b):
    return a + b
```

### 5. Use Hypothesis Strategies Directly

For more control, use Hypothesis strategies directly:

```python
from hypothesis import given
import hypothesis.strategies as st

@given(
    age=st.integers(min_value=0, max_value=120),
    name=st.text(min_size=1, max_size=50),
    email=st.emails()
)
def test_user_creation(age, name, email):
    user = User(age=age, name=name, email=email)
    assert user.age == age
    assert user.name == name
    assert user.email == email
```

## Next Steps

- Learn about [Type Strategies](./type-strategies.md) for advanced type mapping
- Explore [Framework Integration](./framework-integration.md) for pytest setup
- Read [Troubleshooting](./troubleshooting.md) for common issues

## Additional Resources

- [Hypothesis Documentation](https://hypothesis.readthedocs.io/)
- [Property-Based Testing Patterns](https://fsharpforfunandprofit.com/posts/property-based-testing/)
- [Choosing Properties for Property-Based Testing](https://fsharpforfunandprofit.com/posts/property-based-testing-2/)
