#!/usr/bin/env python3
"""
Simple test for test_generator.py to verify it works correctly
"""

import json
import sys
import os

# Add parent directory to path to import test_generator
sys.path.insert(0, os.path.dirname(__file__))

from test_generator import HypothesisTestGenerator, TypeToStrategyMapper


def test_basic_type_mapping():
    """Test basic type to strategy mapping"""
    mapper = TypeToStrategyMapper()
    
    # Test int
    int_type = {'base_type': 'int', 'is_optional': False, 'is_union': False}
    assert mapper.map_type(int_type) == 'st.integers()'
    
    # Test str
    str_type = {'base_type': 'str', 'is_optional': False, 'is_union': False}
    assert mapper.map_type(str_type) == 'st.text()'
    
    # Test bool
    bool_type = {'base_type': 'bool', 'is_optional': False, 'is_union': False}
    assert mapper.map_type(bool_type) == 'st.booleans()'
    
    print("✓ Basic type mapping works")


def test_list_type_mapping():
    """Test List type mapping"""
    mapper = TypeToStrategyMapper()
    
    # Test List[int]
    list_int_type = {
        'base_type': 'List',
        'generic_args': [
            {'base_type': 'int', 'is_optional': False, 'is_union': False}
        ],
        'is_optional': False,
        'is_union': False
    }
    assert mapper.map_type(list_int_type) == 'st.lists(st.integers())'
    
    print("✓ List type mapping works")


def test_optional_type_mapping():
    """Test Optional type mapping"""
    mapper = TypeToStrategyMapper()
    
    # Test Optional[str]
    optional_str_type = {
        'base_type': 'str',
        'is_optional': True,
        'is_union': False
    }
    result = mapper.map_type(optional_str_type)
    assert 'st.none()' in result and 'st.text()' in result
    
    print("✓ Optional type mapping works")


def test_union_type_mapping():
    """Test Union type mapping"""
    mapper = TypeToStrategyMapper()
    
    # Test Union[int, str]
    union_type = {
        'base_type': 'Union',
        'is_union': True,
        'union_types': [
            {'base_type': 'int', 'is_optional': False, 'is_union': False},
            {'base_type': 'str', 'is_optional': False, 'is_union': False}
        ],
        'is_optional': False
    }
    result = mapper.map_type(union_type)
    assert 'st.one_of' in result
    assert 'st.integers()' in result
    assert 'st.text()' in result
    
    print("✓ Union type mapping works")


def test_dict_type_mapping():
    """Test Dict type mapping"""
    mapper = TypeToStrategyMapper()
    
    # Test Dict[str, int]
    dict_type = {
        'base_type': 'Dict',
        'generic_args': [
            {'base_type': 'str', 'is_optional': False, 'is_union': False},
            {'base_type': 'int', 'is_optional': False, 'is_union': False}
        ],
        'is_optional': False,
        'is_union': False
    }
    result = mapper.map_type(dict_type)
    assert result == 'st.dictionaries(st.text(), st.integers())'
    
    print("✓ Dict type mapping works")


def test_custom_type_mapping():
    """Test custom type mapping"""
    custom_mappings = {
        'EmailAddress': 'st.emails()',
        'PhoneNumber': 'st.from_regex(r"\\+?1?\\d{9,15}")'
    }
    mapper = TypeToStrategyMapper(custom_mappings)
    
    # Test custom EmailAddress type
    email_type = {
        'base_type': 'EmailAddress',
        'custom_type': 'EmailAddress',
        'is_optional': False,
        'is_union': False
    }
    assert mapper.map_type(email_type) == 'st.emails()'
    
    print("✓ Custom type mapping works")


def test_generate_simple_test():
    """Test generating a simple test"""
    generator = HypothesisTestGenerator()
    
    function_signature = {
        'name': 'add',
        'parameters': [
            {
                'name': 'x',
                'type_annotation': {'base_type': 'int', 'is_optional': False, 'is_union': False}
            },
            {
                'name': 'y',
                'type_annotation': {'base_type': 'int', 'is_optional': False, 'is_union': False}
            }
        ]
    }
    
    property_assertion = "result = add(x, y)\nassert result == x + y"
    
    test_code = generator.generate_from_signature(function_signature, property_assertion)
    
    # Verify test code contains expected elements
    assert 'from hypothesis import given' in test_code
    assert '@given(x=st.integers(), y=st.integers())' in test_code
    assert 'def test_add_property(x, y):' in test_code
    assert 'result = add(x, y)' in test_code
    assert 'assert result == x + y' in test_code
    
    print("✓ Simple test generation works")
    print("\nGenerated test code:")
    print("-" * 60)
    print(test_code)
    print("-" * 60)


def test_generate_complex_test():
    """Test generating a test with complex types"""
    generator = HypothesisTestGenerator()
    
    function_signature = {
        'name': 'process_data',
        'parameters': [
            {
                'name': 'items',
                'type_annotation': {
                    'base_type': 'List',
                    'generic_args': [
                        {'base_type': 'str', 'is_optional': False, 'is_union': False}
                    ],
                    'is_optional': False,
                    'is_union': False
                }
            },
            {
                'name': 'config',
                'type_annotation': {
                    'base_type': 'Dict',
                    'generic_args': [
                        {'base_type': 'str', 'is_optional': False, 'is_union': False},
                        {'base_type': 'int', 'is_optional': False, 'is_union': False}
                    ],
                    'is_optional': False,
                    'is_union': False
                }
            }
        ]
    }
    
    property_assertion = "result = process_data(items, config)\nassert isinstance(result, list)"
    
    test_code = generator.generate_from_signature(function_signature, property_assertion)
    
    # Verify test code contains expected elements
    assert '@given(items=st.lists(st.text()), config=st.dictionaries(st.text(), st.integers()))' in test_code
    assert 'def test_process_data_property(items, config):' in test_code
    
    print("✓ Complex test generation works")


def run_all_tests():
    """Run all tests"""
    print("Running test_generator.py tests...\n")
    
    try:
        test_basic_type_mapping()
        test_list_type_mapping()
        test_optional_type_mapping()
        test_union_type_mapping()
        test_dict_type_mapping()
        test_custom_type_mapping()
        test_generate_simple_test()
        test_generate_complex_test()
        
        print("\n" + "=" * 60)
        print("All tests passed! ✓")
        print("=" * 60)
        return 0
        
    except AssertionError as e:
        print(f"\n✗ Test failed: {e}")
        return 1
    except Exception as e:
        print(f"\n✗ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(run_all_tests())
