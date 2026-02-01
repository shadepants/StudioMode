"""
Example script demonstrating the Property-Based Testing Power.

This script analyzes functions from string_utils.py and generates
property-based tests for them.
"""

import sys
import os

# Add the src directory to the path
src_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src'))
sys.path.insert(0, src_path)

# Import directly from files to avoid package issues
import importlib.util

# Load models
models_path = os.path.join(src_path, 'models.py')
spec = importlib.util.spec_from_file_location("models", models_path)
models = importlib.util.module_from_spec(spec)
spec.loader.exec_module(models)

# Load strategy_builder
strategy_builder_path = os.path.join(src_path, 'strategy_builder.py')
spec = importlib.util.spec_from_file_location("strategy_builder", strategy_builder_path)
strategy_builder_module = importlib.util.module_from_spec(spec)
sys.modules['strategy_builder'] = strategy_builder_module
spec.loader.exec_module(strategy_builder_module)

# Load python_adapter
adapter_path = os.path.join(src_path, 'adapters', 'python_adapter.py')
spec = importlib.util.spec_from_file_location("python_adapter", adapter_path)
adapter_module = importlib.util.module_from_spec(spec)
sys.modules['models'] = models
spec.loader.exec_module(adapter_module)

PythonPropertyAdapter = adapter_module.PythonPropertyAdapter
FunctionSignature = models.FunctionSignature
Parameter = models.Parameter
TypeAnnotation = models.TypeAnnotation
SourceLocation = models.SourceLocation
Language = models.Language


def generate_reverse_string_test():
    """Generate property test for reverse_string function."""
    print("=" * 80)
    print("Generating property test for reverse_string()")
    print("=" * 80)
    
    adapter = PythonPropertyAdapter()
    
    # Create function signature
    signature = FunctionSignature(
        name="reverse_string",
        parameters=[
            Parameter(
                name="s",
                type_annotation=TypeAnnotation(base_type="str")
            )
        ],
        return_type=TypeAnnotation(base_type="str"),
        source_location=SourceLocation(
            file_path="examples/string_utils.py",
            line_number=8
        ),
        language=Language.PYTHON
    )
    
    # Generate test for double reversal property
    test_code = adapter.generate_test_code(
        signature=signature,
        property_assertion="reverse_string(reverse_string(s)) == s"
    )
    
    print("\nGenerated Test Code:")
    print("-" * 80)
    print(test_code)
    print("-" * 80)
    
    return test_code


def generate_count_words_test():
    """Generate property test for count_words function."""
    print("\n" + "=" * 80)
    print("Generating property test for count_words()")
    print("=" * 80)
    
    adapter = PythonPropertyAdapter()
    
    # Create function signature
    signature = FunctionSignature(
        name="count_words",
        parameters=[
            Parameter(
                name="text",
                type_annotation=TypeAnnotation(base_type="str")
            )
        ],
        return_type=TypeAnnotation(base_type="int"),
        source_location=SourceLocation(
            file_path="examples/string_utils.py",
            line_number=28
        ),
        language=Language.PYTHON
    )
    
    # Generate test for non-negative count property
    test_code = adapter.generate_test_code(
        signature=signature,
        property_assertion="count_words(text) >= 0"
    )
    
    print("\nGenerated Test Code:")
    print("-" * 80)
    print(test_code)
    print("-" * 80)
    
    return test_code


def generate_merge_lists_test():
    """Generate property test for merge_lists function."""
    print("\n" + "=" * 80)
    print("Generating property test for merge_lists()")
    print("=" * 80)
    
    adapter = PythonPropertyAdapter()
    
    # Create function signature
    signature = FunctionSignature(
        name="merge_lists",
        parameters=[
            Parameter(
                name="a",
                type_annotation=TypeAnnotation(
                    base_type="List",
                    generic_args=[TypeAnnotation(base_type="int")]
                )
            ),
            Parameter(
                name="b",
                type_annotation=TypeAnnotation(
                    base_type="List",
                    generic_args=[TypeAnnotation(base_type="int")]
                )
            )
        ],
        return_type=TypeAnnotation(
            base_type="List",
            generic_args=[TypeAnnotation(base_type="int")]
        ),
        source_location=SourceLocation(
            file_path="examples/string_utils.py",
            line_number=43
        ),
        language=Language.PYTHON
    )
    
    # Generate test for length preservation property
    test_code = adapter.generate_test_code(
        signature=signature,
        property_assertion="len(merge_lists(a, b)) == len(a) + len(b)"
    )
    
    print("\nGenerated Test Code:")
    print("-" * 80)
    print(test_code)
    print("-" * 80)
    
    return test_code


def generate_find_max_test():
    """Generate property test for find_max function."""
    print("\n" + "=" * 80)
    print("Generating property test for find_max()")
    print("=" * 80)
    
    adapter = PythonPropertyAdapter()
    
    # Create function signature
    signature = FunctionSignature(
        name="find_max",
        parameters=[
            Parameter(
                name="numbers",
                type_annotation=TypeAnnotation(
                    base_type="List",
                    generic_args=[TypeAnnotation(base_type="int")]
                )
            )
        ],
        return_type=TypeAnnotation(
            base_type="int",
            is_optional=True
        ),
        source_location=SourceLocation(
            file_path="examples/string_utils.py",
            line_number=73
        ),
        language=Language.PYTHON
    )
    
    # Generate test for max property
    test_code = adapter.generate_test_code(
        signature=signature,
        property_assertion="find_max(numbers) is None or all(find_max(numbers) >= n for n in numbers)"
    )
    
    print("\nGenerated Test Code:")
    print("-" * 80)
    print(test_code)
    print("-" * 80)
    
    return test_code


def save_all_tests():
    """Generate all tests and save to a file."""
    print("\n" + "=" * 80)
    print("PROPERTY-BASED TESTING POWER - REAL WORLD TEST")
    print("=" * 80)
    print("\nGenerating property-based tests for string_utils.py functions...")
    
    # Generate all tests
    test1 = generate_reverse_string_test()
    test2 = generate_count_words_test()
    test3 = generate_merge_lists_test()
    test4 = generate_find_max_test()
    
    # Combine into a single test file
    full_test_file = f"""\"\"\"
Property-based tests for string_utils.py

Generated automatically by the Property-Based Testing Power.
\"\"\"

from hypothesis import given
import hypothesis.strategies as st
from string_utils import reverse_string, count_words, merge_lists, find_max


# Test 1: reverse_string - Double reversal property
{test1}


# Test 2: count_words - Non-negative count property
{test2}


# Test 3: merge_lists - Length preservation property
{test3}


# Test 4: find_max - Maximum property
{test4}


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])
"""
    
    # Save to file
    output_path = os.path.join(os.path.dirname(__file__), "test_string_utils_properties.py")
    with open(output_path, "w") as f:
        f.write(full_test_file)
    
    print("\n" + "=" * 80)
    print(f"✅ All tests saved to: {output_path}")
    print("=" * 80)
    print("\nTo run the tests:")
    print(f"  cd {os.path.dirname(__file__)}")
    print(f"  pytest test_string_utils_properties.py -v")
    print("\n" + "=" * 80)


if __name__ == "__main__":
    save_all_tests()
