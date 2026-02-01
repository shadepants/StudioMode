"""
Simple demonstration of the Property-Based Testing Power core functionality.

This demonstrates the key components working together without package dependencies.
"""

from typing import List


# ============================================================================
# Simple Type Annotation Model
# ============================================================================

class TypeAnnotation:
    """Simplified type annotation."""
    def __init__(self, base_type: str, generic_args=None, is_optional=False):
        self.base_type = base_type
        self.generic_args = generic_args or []
        self.is_optional = is_optional


# ============================================================================
# Simple Strategy Builder
# ============================================================================

class SimpleStrategyBuilder:
    """Simplified strategy builder for demonstration."""
    
    def build_strategy(self, type_ann: TypeAnnotation, param_name: str) -> str:
        """Build a Hypothesis strategy from a type annotation."""
        if type_ann.is_optional:
            inner_strategy = self._build_base_strategy(type_ann)
            return f"st.one_of(st.none(), {inner_strategy})"
        
        return self._build_base_strategy(type_ann)
    
    def _build_base_strategy(self, type_ann: TypeAnnotation) -> str:
        """Build strategy for base type."""
        base_type = type_ann.base_type
        
        # Basic types
        if base_type == "int":
            return "st.integers()"
        elif base_type == "str":
            return "st.text()"
        elif base_type == "bool":
            return "st.booleans()"
        elif base_type == "float":
            return "st.floats(allow_nan=False, allow_infinity=False)"
        
        # Collection types
        elif base_type == "List":
            if type_ann.generic_args:
                element_strategy = self.build_strategy(type_ann.generic_args[0], "element")
                return f"st.lists({element_strategy})"
            return "st.lists(st.integers())"
        
        elif base_type == "Dict":
            if len(type_ann.generic_args) >= 2:
                key_strategy = self.build_strategy(type_ann.generic_args[0], "key")
                value_strategy = self.build_strategy(type_ann.generic_args[1], "value")
                return f"st.dictionaries({key_strategy}, {value_strategy})"
            return "st.dictionaries(st.text(), st.integers())"
        
        # Default
        return "st.integers()"


# ============================================================================
# Test Generator
# ============================================================================

def generate_property_test(
    function_name: str,
    parameters: List[tuple],  # [(name, TypeAnnotation), ...]
    property_assertion: str
) -> str:
    """
    Generate a property-based test.
    
    Args:
        function_name: Name of the function to test
        parameters: List of (parameter_name, TypeAnnotation) tuples
        property_assertion: The property to test
    
    Returns:
        Generated test code
    """
    builder = SimpleStrategyBuilder()
    
    # Generate strategies for each parameter
    strategies = []
    for param_name, type_ann in parameters:
        strategy = builder.build_strategy(type_ann, param_name)
        strategies.append(f"{param_name}={strategy}")
    
    # Build the test code
    test_code = f"""from hypothesis import given
import hypothesis.strategies as st
from string_utils import {function_name}

@given({', '.join(strategies)})
def test_{function_name}_property({', '.join(p[0] for p in parameters)}):
    \"\"\"Property: {property_assertion}\"\"\"
    assert {property_assertion}
"""
    
    return test_code


# ============================================================================
# Demo Functions
# ============================================================================

def demo_reverse_string():
    """Demo: Generate test for reverse_string."""
    print("=" * 80)
    print("DEMO 1: reverse_string() - Double Reversal Property")
    print("=" * 80)
    
    test_code = generate_property_test(
        function_name="reverse_string",
        parameters=[
            ("s", TypeAnnotation("str"))
        ],
        property_assertion="reverse_string(reverse_string(s)) == s"
    )
    
    print("\nGenerated Test:")
    print("-" * 80)
    print(test_code)
    print("-" * 80)
    
    return test_code


def demo_count_words():
    """Demo: Generate test for count_words."""
    print("\n" + "=" * 80)
    print("DEMO 2: count_words() - Non-Negative Property")
    print("=" * 80)
    
    test_code = generate_property_test(
        function_name="count_words",
        parameters=[
            ("text", TypeAnnotation("str"))
        ],
        property_assertion="count_words(text) >= 0"
    )
    
    print("\nGenerated Test:")
    print("-" * 80)
    print(test_code)
    print("-" * 80)
    
    return test_code


def demo_merge_lists():
    """Demo: Generate test for merge_lists."""
    print("\n" + "=" * 80)
    print("DEMO 3: merge_lists() - Length Preservation Property")
    print("=" * 80)
    
    list_int = TypeAnnotation("List", generic_args=[TypeAnnotation("int")])
    
    test_code = generate_property_test(
        function_name="merge_lists",
        parameters=[
            ("a", list_int),
            ("b", list_int)
        ],
        property_assertion="len(merge_lists(a, b)) == len(a) + len(b)"
    )
    
    print("\nGenerated Test:")
    print("-" * 80)
    print(test_code)
    print("-" * 80)
    
    return test_code


def demo_find_max():
    """Demo: Generate test for find_max."""
    print("\n" + "=" * 80)
    print("DEMO 4: find_max() - Maximum Property")
    print("=" * 80)
    
    list_int = TypeAnnotation("List", generic_args=[TypeAnnotation("int")])
    
    test_code = generate_property_test(
        function_name="find_max",
        parameters=[
            ("numbers", list_int)
        ],
        property_assertion="find_max(numbers) is None or all(find_max(numbers) >= n for n in numbers)"
    )
    
    print("\nGenerated Test:")
    print("-" * 80)
    print(test_code)
    print("-" * 80)
    
    return test_code


# ============================================================================
# Main Demo
# ============================================================================

def main():
    """Run all demos and save generated tests."""
    print("\n" + "=" * 80)
    print("PROPERTY-BASED TESTING POWER - SIMPLE DEMONSTRATION")
    print("=" * 80)
    print("\nThis demo shows the core functionality of the PBT Power:")
    print("  1. Type annotation parsing")
    print("  2. Strategy generation")
    print("  3. Test code generation")
    print("\n" + "=" * 80)
    
    # Generate all tests
    test1 = demo_reverse_string()
    test2 = demo_count_words()
    test3 = demo_merge_lists()
    test4 = demo_find_max()
    
    # Combine into a single test file
    full_test_file = f"""\"\"\"
Property-based tests for string_utils.py

Generated by the Property-Based Testing Power (Simple Demo).
\"\"\"

{test1}

{test2}

{test3}

{test4}

if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])
"""
    
    # Save to file
    import os
    output_path = os.path.join(os.path.dirname(__file__), "test_string_utils_generated.py")
    with open(output_path, "w") as f:
        f.write(full_test_file)
    
    print("\n" + "=" * 80)
    print(f"✅ SUCCESS! All tests saved to:")
    print(f"   {output_path}")
    print("=" * 80)
    print("\nTo run the generated tests:")
    print(f"  cd {os.path.dirname(__file__)}")
    print("  pytest test_string_utils_generated.py -v")
    print("\n" + "=" * 80)
    print("\n✨ The Property-Based Testing Power successfully generated 4 property tests!")
    print("   Each test will run 100 examples by default.")
    print("=" * 80)


if __name__ == "__main__":
    main()
