#!/usr/bin/env python3
"""
Test Generator for Hypothesis

Generates complete Hypothesis test code from function signatures and property assertions.
Maps Python types to Hypothesis strategies and generates properly formatted test code.
"""

import sys
import json
import ast
from typing import Dict, List, Any, Optional, Union


class TypeToStrategyMapper:
    """Maps Python types to Hypothesis strategies"""
    
    # Basic type mappings
    BASIC_TYPES = {
        'int': 'st.integers()',
        'float': 'st.floats(allow_nan=False, allow_infinity=False)',
        'str': 'st.text()',
        'bool': 'st.booleans()',
        'bytes': 'st.binary()',
        'None': 'st.none()',
    }
    
    def __init__(self, custom_mappings: Optional[Dict[str, str]] = None):
        """
        Initialize mapper with optional custom type mappings
        
        Args:
            custom_mappings: Dictionary of custom type name to strategy code
        """
        self.custom_mappings = custom_mappings or {}
    
    def map_type(self, type_annotation: Dict[str, Any]) -> str:
        """
        Map a type annotation to a Hypothesis strategy
        
        Args:
            type_annotation: Type annotation dictionary with structure:
                {
                    'base_type': str,
                    'generic_args': List[Dict],
                    'is_optional': bool,
                    'is_union': bool,
                    'union_types': List[Dict],
                    'custom_type': Optional[str]
                }
        
        Returns:
            Hypothesis strategy code as string
        """
        base_type = type_annotation.get('base_type', 'Any')
        is_optional = type_annotation.get('is_optional', False)
        is_union = type_annotation.get('is_union', False)
        custom_type = type_annotation.get('custom_type')
        
        # Handle custom types first
        if custom_type and custom_type in self.custom_mappings:
            strategy = self.custom_mappings[custom_type]
        # Handle union types
        elif is_union:
            union_types = type_annotation.get('union_types', [])
            strategies = [self.map_type(t) for t in union_types]
            strategy = f"st.one_of({', '.join(strategies)})"
        # Handle basic types
        elif base_type in self.BASIC_TYPES:
            strategy = self.BASIC_TYPES[base_type]
        # Handle generic types
        elif base_type == 'List':
            generic_args = type_annotation.get('generic_args', [])
            if generic_args:
                element_strategy = self.map_type(generic_args[0])
                strategy = f"st.lists({element_strategy})"
            else:
                strategy = "st.lists(st.integers())"  # Default to list of integers
        elif base_type == 'Dict':
            generic_args = type_annotation.get('generic_args', [])
            if len(generic_args) >= 2:
                key_strategy = self.map_type(generic_args[0])
                value_strategy = self.map_type(generic_args[1])
                strategy = f"st.dictionaries({key_strategy}, {value_strategy})"
            else:
                strategy = "st.dictionaries(st.text(), st.integers())"  # Default
        elif base_type == 'Set':
            generic_args = type_annotation.get('generic_args', [])
            if generic_args:
                element_strategy = self.map_type(generic_args[0])
                strategy = f"st.sets({element_strategy})"
            else:
                strategy = "st.sets(st.integers())"
        elif base_type == 'Tuple':
            generic_args = type_annotation.get('generic_args', [])
            if generic_args:
                element_strategies = [self.map_type(arg) for arg in generic_args]
                strategy = f"st.tuples({', '.join(element_strategies)})"
            else:
                strategy = "st.tuples(st.integers(), st.integers())"
        elif base_type == 'Optional':
            generic_args = type_annotation.get('generic_args', [])
            if generic_args:
                inner_strategy = self.map_type(generic_args[0])
                strategy = f"st.one_of(st.none(), {inner_strategy})"
            else:
                strategy = "st.none()"
        elif base_type == 'Union':
            # Already handled above, but keep for completeness
            union_types = type_annotation.get('union_types', [])
            strategies = [self.map_type(t) for t in union_types]
            strategy = f"st.one_of({', '.join(strategies)})"
        elif base_type == 'Any':
            # For Any type, use a reasonable default
            strategy = "st.one_of(st.integers(), st.text(), st.booleans(), st.none())"
        else:
            # Unknown type - use a sensible default and add comment
            strategy = f"st.text()  # TODO: Define strategy for {base_type}"
        
        # Wrap in optional if needed (and not already handled)
        if is_optional and not is_union and base_type != 'Optional':
            strategy = f"st.one_of(st.none(), {strategy})"
        
        return strategy


class HypothesisTestGenerator:
    """Generates complete Hypothesis test code"""
    
    def __init__(self, custom_mappings: Optional[Dict[str, str]] = None):
        """
        Initialize test generator
        
        Args:
            custom_mappings: Custom type to strategy mappings
        """
        self.mapper = TypeToStrategyMapper(custom_mappings)
    
    def generate_test(
        self,
        function_name: str,
        parameters: List[Dict[str, Any]],
        property_assertion: str,
        return_type: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Generate complete Hypothesis test code
        
        Args:
            function_name: Name of function to test
            parameters: List of parameter dictionaries with 'name' and 'type_annotation'
            property_assertion: Python code for the property assertion
            return_type: Optional return type annotation
        
        Returns:
            Complete test code as string
        """
        # Generate imports
        imports = self._generate_imports()
        
        # Generate strategies for each parameter
        strategies = {}
        for param in parameters:
            param_name = param['name']
            type_annotation = param['type_annotation']
            strategies[param_name] = self.mapper.map_type(type_annotation)
        
        # Generate @given decorator
        given_decorator = self._generate_given_decorator(strategies)
        
        # Generate test function
        test_function = self._generate_test_function(
            function_name,
            parameters,
            property_assertion
        )
        
        # Combine all parts
        test_code = f"{imports}\n\n{given_decorator}\n{test_function}"
        
        return test_code
    
    def _generate_imports(self) -> str:
        """Generate necessary imports"""
        return """from hypothesis import given, strategies as st
from typing import Any, List, Dict, Set, Tuple, Optional, Union"""
    
    def _generate_given_decorator(self, strategies: Dict[str, str]) -> str:
        """
        Generate @given decorator with strategies
        
        Args:
            strategies: Dictionary mapping parameter names to strategy code
        
        Returns:
            @given decorator as string
        """
        strategy_args = [f"{name}={strategy}" for name, strategy in strategies.items()]
        return f"@given({', '.join(strategy_args)})"
    
    def _generate_test_function(
        self,
        function_name: str,
        parameters: List[Dict[str, Any]],
        property_assertion: str
    ) -> str:
        """
        Generate test function body
        
        Args:
            function_name: Name of function being tested
            parameters: List of parameter dictionaries
            property_assertion: Property assertion code
        
        Returns:
            Test function code as string
        """
        # Generate parameter list
        param_names = [param['name'] for param in parameters]
        param_list = ', '.join(param_names)
        
        # Generate test function signature
        test_name = f"test_{function_name}_property"
        signature = f"def {test_name}({param_list}):"
        
        # Indent the property assertion
        indented_assertion = self._indent_code(property_assertion, 1)
        
        # Generate docstring
        docstring = f'    """Property test for {function_name}"""'
        
        # Combine parts
        function_code = f"{signature}\n{docstring}\n{indented_assertion}"
        
        return function_code
    
    def _indent_code(self, code: str, levels: int = 1) -> str:
        """
        Indent code by specified number of levels (4 spaces per level)
        
        Args:
            code: Code to indent
            levels: Number of indentation levels
        
        Returns:
            Indented code
        """
        indent = '    ' * levels
        lines = code.split('\n')
        return '\n'.join(f"{indent}{line}" if line.strip() else "" for line in lines)
    
    def generate_from_signature(
        self,
        function_signature: Dict[str, Any],
        property_assertion: str,
        custom_mappings: Optional[Dict[str, str]] = None
    ) -> str:
        """
        Generate test from a function signature dictionary
        
        Args:
            function_signature: Function signature with 'name', 'parameters', 'return_type'
            property_assertion: Property assertion code
            custom_mappings: Optional custom type mappings
        
        Returns:
            Complete test code
        """
        if custom_mappings:
            self.mapper.custom_mappings.update(custom_mappings)
        
        return self.generate_test(
            function_name=function_signature['name'],
            parameters=function_signature['parameters'],
            property_assertion=property_assertion,
            return_type=function_signature.get('return_type')
        )


def main():
    """
    Main entry point for test generator
    
    Expects JSON input with:
    {
        "function_signature": {
            "name": str,
            "parameters": List[Dict],
            "return_type": Dict
        },
        "property_assertion": str,
        "custom_mappings": Optional[Dict[str, str]]
    }
    
    Outputs JSON with:
    {
        "success": bool,
        "test_code": str,
        "imports": List[str],
        "error": Optional[Dict]
    }
    """
    try:
        # Read input from command line argument or stdin
        if len(sys.argv) > 1:
            input_json = sys.argv[1]
        else:
            input_json = sys.stdin.read()
        
        # Parse input
        input_data = json.loads(input_json)
        
        # Extract required fields
        function_signature = input_data.get('function_signature')
        property_assertion = input_data.get('property_assertion')
        custom_mappings = input_data.get('custom_mappings')
        
        if not function_signature:
            raise ValueError("Missing required field: function_signature")
        if not property_assertion:
            raise ValueError("Missing required field: property_assertion")
        
        # Generate test
        generator = HypothesisTestGenerator(custom_mappings)
        test_code = generator.generate_from_signature(
            function_signature,
            property_assertion,
            custom_mappings
        )
        
        # Extract imports for reference
        imports = [
            "hypothesis",
            "typing"
        ]
        
        # Output result
        result = {
            "success": True,
            "test_code": test_code,
            "imports": imports,
            "strategies": {
                param['name']: generator.mapper.map_type(param['type_annotation'])
                for param in function_signature['parameters']
            }
        }
        
        print(json.dumps(result, indent=2))
        
    except json.JSONDecodeError as e:
        error_result = {
            "success": False,
            "test_code": "",
            "imports": [],
            "error": {
                "type": "JSONDecodeError",
                "message": f"Invalid JSON input: {str(e)}"
            }
        }
        print(json.dumps(error_result, indent=2))
        sys.exit(1)
        
    except ValueError as e:
        error_result = {
            "success": False,
            "test_code": "",
            "imports": [],
            "error": {
                "type": "ValueError",
                "message": str(e)
            }
        }
        print(json.dumps(error_result, indent=2))
        sys.exit(1)
        
    except Exception as e:
        error_result = {
            "success": False,
            "test_code": "",
            "imports": [],
            "error": {
                "type": type(e).__name__,
                "message": str(e)
            }
        }
        print(json.dumps(error_result, indent=2))
        sys.exit(1)


if __name__ == '__main__':
    main()
