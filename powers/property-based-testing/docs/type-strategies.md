# Type Strategies Reference

This guide explains how Python type annotations are mapped to Hypothesis strategies for test data generation.

## Overview

The Property-Based Testing Power automatically converts Python type annotations into Hypothesis strategies. This allows you to write type-annotated functions and get property tests with appropriate test data generators.

## Basic Types

### Integers

**Type:** `int`  
**Strategy:** `st.integers()`  
**Generates:** Any integer (positive, negative, or zero)

```python
def add(a: int, b: int) -> int:
    return a + b

# Generated strategy
@given(a=st.integers(), b=st.integers())
def test_add(a, b):
    ...
```

**With constraints:**

```python
from property_based_testing.models import Constraints

constraints = Constraints(min_value=0, max_value=100)
# Generates: st.integers(min_value=0, max_value=100)
```

### Floats

**Type:** `float`  
**Strategy:** `st.floats(allow_nan=False, allow_infinity=False)`  
**Generates:** Finite floating-point numbers

```python
def calculate_average(values: List[float]) -> float:
    return sum(values) / len(values)

# Generated strategy
@given(values=st.lists(st.floats(allow_nan=False, allow_infinity=False), min_size=1))
def test_calculate_average(values):
    ...
```

**With constraints:**

```python
constraints = Constraints(min_value=0.0, max_value=1.0)
# Generates: st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False)
```

### Strings

**Type:** `str`  
**Strategy:** `st.text()`  
**Generates:** Unicode strings of any length

```python
def reverse_string(s: str) -> str:
    return s[::-1]

# Generated strategy
@given(s=st.text())
def test_reverse_string(s):
    ...
```

**With constraints:**

```python
# Length constraints
constraints = Constraints(min_length=1, max_length=10)
# Generates: st.text(min_size=1, max_size=10)

# Pattern constraints
constraints = Constraints(pattern=r"^[a-z]+$")
# Generates: st.from_regex(r"^[a-z]+$", fullmatch=True)
```

### Booleans

**Type:** `bool`  
**Strategy:** `st.booleans()`  
**Generates:** `True` or `False`

```python
def logical_and(a: bool, b: bool) -> bool:
    return a and b

# Generated strategy
@given(a=st.booleans(), b=st.booleans())
def test_logical_and(a, b):
    ...
```

### Bytes

**Type:** `bytes`  
**Strategy:** `st.binary()`  
**Generates:** Byte strings

```python
def encode_base64(data: bytes) -> str:
    import base64
    return base64.b64encode(data).decode('utf-8')

# Generated strategy
@given(data=st.binary())
def test_encode_base64(data):
    ...
```

## Collection Types

### Lists

**Type:** `List[T]`  
**Strategy:** `st.lists(strategy_for_T)`  
**Generates:** Lists containing elements of type T

```python
from typing import List

def sum_list(numbers: List[int]) -> int:
    return sum(numbers)

# Generated strategy
@given(numbers=st.lists(st.integers()))
def test_sum_list(numbers):
    ...
```

**With constraints:**

```python
constraints = Constraints(min_length=1, max_length=10)
# Generates: st.lists(st.integers(), min_size=1, max_size=10)
```

### Dictionaries

**Type:** `Dict[K, V]`  
**Strategy:** `st.dictionaries(strategy_for_K, strategy_for_V)`  
**Generates:** Dictionaries with keys of type K and values of type V

```python
from typing import Dict

def count_values(data: Dict[str, int]) -> int:
    return sum(data.values())

# Generated strategy
@given(data=st.dictionaries(st.text(), st.integers()))
def test_count_values(data):
    ...
```

**With constraints:**

```python
constraints = Constraints(min_length=1, max_length=5)
# Generates: st.dictionaries(st.text(), st.integers(), min_size=1, max_size=5)
```

### Sets

**Type:** `Set[T]`  
**Strategy:** `st.sets(strategy_for_T)`  
**Generates:** Sets containing unique elements of type T

```python
from typing import Set

def set_union(a: Set[int], b: Set[int]) -> Set[int]:
    return a | b

# Generated strategy
@given(a=st.sets(st.integers()), b=st.sets(st.integers()))
def test_set_union(a, b):
    ...
```

### Tuples

**Type:** `Tuple[T1, T2, ...]`  
**Strategy:** `st.tuples(strategy_for_T1, strategy_for_T2, ...)`  
**Generates:** Fixed-size tuples with specified types

```python
from typing import Tuple

def swap(pair: Tuple[int, str]) -> Tuple[str, int]:
    return (pair[1], pair[0])

# Generated strategy
@given(pair=st.tuples(st.integers(), st.text()))
def test_swap(pair):
    ...
```

## Optional Types

### Optional[T]

**Type:** `Optional[T]` or `Union[T, None]`  
**Strategy:** `st.one_of(st.none(), strategy_for_T)`  
**Generates:** Either `None` or a value of type T

```python
from typing import Optional

def get_length(s: Optional[str]) -> int:
    return len(s) if s is not None else 0

# Generated strategy
@given(s=st.one_of(st.none(), st.text()))
def test_get_length(s):
    ...
```

## Union Types

### Union[T1, T2, ...]

**Type:** `Union[T1, T2, ...]`  
**Strategy:** `st.one_of(strategy_for_T1, strategy_for_T2, ...)`  
**Generates:** A value of one of the specified types

```python
from typing import Union

def process_value(value: Union[int, str]) -> str:
    return str(value)

# Generated strategy
@given(value=st.one_of(st.integers(), st.text()))
def test_process_value(value):
    ...
```

## Nested Types

### Complex Nested Structures

The power handles arbitrarily nested type annotations:

```python
from typing import List, Dict, Optional

def process_data(
    data: List[Dict[str, Optional[int]]]
) -> int:
    total = 0
    for item in data:
        for value in item.values():
            if value is not None:
                total += value
    return total

# Generated strategy
@given(
    data=st.lists(
        st.dictionaries(
            st.text(),
            st.one_of(st.none(), st.integers())
        )
    )
)
def test_process_data(data):
    ...
```

## Type Aliases

### Using Type Aliases

Define type aliases for complex types:

```python
from typing import List, Dict, TypeAlias

UserId: TypeAlias = int
UserData: TypeAlias = Dict[str, str]
UserList: TypeAlias = List[UserData]

def get_user_count(users: UserList) -> int:
    return len(users)

# Generated strategy
@given(users=st.lists(st.dictionaries(st.text(), st.text())))
def test_get_user_count(users):
    ...
```

## Literal Types

### Literal[...]

**Type:** `Literal[value1, value2, ...]`  
**Strategy:** `st.sampled_from([value1, value2, ...])`  
**Generates:** One of the specified literal values

```python
from typing import Literal

def get_color_code(color: Literal["red", "green", "blue"]) -> str:
    colors = {"red": "#FF0000", "green": "#00FF00", "blue": "#0000FF"}
    return colors[color]

# Generated strategy
@given(color=st.sampled_from(["red", "green", "blue"]))
def test_get_color_code(color):
    ...
```

## Constraints and Customization

### Applying Constraints

Use the `Constraints` model to customize generated values:

```python
from property_based_testing.models import Constraints

# Numeric constraints
int_constraints = Constraints(
    min_value=0,
    max_value=100
)

# String constraints
str_constraints = Constraints(
    min_length=1,
    max_length=50,
    pattern=r"^[a-zA-Z0-9]+$"
)

# Collection constraints
list_constraints = Constraints(
    min_length=1,
    max_length=10
)

# Value constraints
enum_constraints = Constraints(
    allowed_values=["option1", "option2", "option3"]
)

# Exclusion constraints
filtered_constraints = Constraints(
    excluded_values=[0, -1]
)
```

### Custom Constraints

For more complex constraints, use custom constraint dictionaries:

```python
constraints = Constraints(
    custom_constraints={
        "divisible_by": 5,
        "prime": True,
        "even": False
    }
)
```

## Unsupported Types (MVP)

The following types are not supported in the MVP but will be added in the full release:

- Custom classes and dataclasses
- Enums
- Generic type variables (TypeVar)
- Callable types
- Protocol types
- NewType definitions

For these types, you'll need to write Hypothesis strategies manually:

```python
from hypothesis import given
import hypothesis.strategies as st
from dataclasses import dataclass

@dataclass
class User:
    name: str
    age: int

# Manual strategy for custom class
@st.composite
def user_strategy(draw):
    name = draw(st.text(min_size=1, max_size=50))
    age = draw(st.integers(min_value=0, max_value=120))
    return User(name=name, age=age)

@given(user=user_strategy())
def test_user_creation(user):
    assert isinstance(user, User)
    assert len(user.name) > 0
    assert 0 <= user.age <= 120
```

## Strategy Examples by Use Case

### Email Addresses

```python
from hypothesis import given
import hypothesis.strategies as st

@given(email=st.emails())
def test_email_validation(email):
    assert "@" in email
    assert "." in email.split("@")[1]
```

### URLs

```python
from hypothesis import given
import hypothesis.strategies as st

@given(url=st.from_regex(r"https?://[a-z]+\.[a-z]+", fullmatch=True))
def test_url_parsing(url):
    assert url.startswith("http://") or url.startswith("https://")
```

### Dates and Times

```python
from hypothesis import given
import hypothesis.strategies as st
from datetime import datetime

@given(dt=st.datetimes(
    min_value=datetime(2000, 1, 1),
    max_value=datetime(2030, 12, 31)
))
def test_date_formatting(dt):
    formatted = dt.strftime("%Y-%m-%d")
    assert len(formatted) == 10
```

### JSON-Compatible Data

```python
from hypothesis import given
import hypothesis.strategies as st

json_values = st.recursive(
    st.one_of(st.none(), st.booleans(), st.integers(), st.floats(), st.text()),
    lambda children: st.lists(children) | st.dictionaries(st.text(), children),
    max_leaves=10
)

@given(data=json_values)
def test_json_serialization(data):
    import json
    encoded = json.dumps(data)
    decoded = json.loads(encoded)
    assert decoded == data
```

## Best Practices

### 1. Use Type Annotations

Always add type annotations to enable automatic strategy generation:

```python
# Good
def add(a: int, b: int) -> int:
    return a + b

# Bad
def add(a, b):
    return a + b
```

### 2. Be Specific with Types

Use specific types rather than generic ones:

```python
# Good
def process_ids(ids: List[int]) -> int:
    return len(ids)

# Less good
def process_ids(ids: list) -> int:
    return len(ids)
```

### 3. Use Constraints for Domain Logic

Apply constraints that match your domain requirements:

```python
# Age should be between 0 and 120
age_constraints = Constraints(min_value=0, max_value=120)

# Username should be 3-20 alphanumeric characters
username_constraints = Constraints(
    min_length=3,
    max_length=20,
    pattern=r"^[a-zA-Z0-9]+$"
)
```

### 4. Start Simple, Then Refine

Begin with basic strategies and add constraints as needed:

```python
# Start with this
@given(x=st.integers())
def test_function(x):
    ...

# Refine to this
@given(x=st.integers(min_value=0, max_value=100))
def test_function(x):
    ...
```

## Next Steps

- Read the [Getting Started Guide](./getting-started.md) for a complete tutorial
- Explore [Framework Integration](./framework-integration.md) for pytest setup
- Check [Troubleshooting](./troubleshooting.md) for common issues

## Additional Resources

- [Hypothesis Strategies Documentation](https://hypothesis.readthedocs.io/en/latest/data.html)
- [Hypothesis Strategy Examples](https://hypothesis.readthedocs.io/en/latest/strategies.html)
