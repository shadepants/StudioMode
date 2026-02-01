"""
MVP Integration Test

Tests the basic MVP functionality end-to-end.
"""

import pytest
from property_based_testing.models import (
    FunctionSignature,
    Parameter,
    TypeAnnotation,
    SourceLocation,
    Language,
    TestConfig,
)
from property_based_testing.adapters.python_adapter import PythonPropertyAdapter
from property_based_testing.strategy_builder import StrategyBuilder
from property_based_testing.error_handler import ErrorHandler


class TestMVPIntegration:
    """Test MVP functionality end-to-end."""
    
    def test_type_annotation_creation(self):
        """Test creating type annotations."""
        # Simple type
        int_type = TypeAnnotation(base_type="int")
        assert int_type.base_type == "int"
        assert not int_type.is_optional
        assert not int_type.is_union
        
        # Optional type
        optional_str = TypeAnnotation(
            base_type="str",
            is_optional=True
        )
        assert optional_str.base_type == "str"
        assert optional_str.is_optional
        
        # List type
        list_int = TypeAnnotation(
            base_type="List",
            generic_args=[TypeAnnotation(base_type="int")]
        )
        assert list_int.base_type == "List"
        assert len(list_int.generic_args) == 1
        assert list_int.generic_args[0].base_type == "int"
    
    def test_function_signature_creation(self):
        """Test creating function signatures."""
        signature = FunctionSignature(
            name="add",
            parameters=[
                Parameter(
                    name="a",
                    type_annotation=TypeAnnotation(base_type="int")
                ),
                Parameter(
                    name="b",
                    type_annotation=TypeAnnotation(base_type="int")
                ),
            ],
            return_type=TypeAnnotation(base_type="int"),
            source_location=SourceLocation(
                file_path="test.py",
                line_number=1
            ),
            language=Language.PYTHON
        )
        
        assert signature.name == "add"
        assert len(signature.parameters) == 2
        assert signature.parameters[0].name == "a"
        assert signature.parameters[1].name == "b"
        assert signature.return_type.base_type == "int"
    
    def test_strategy_builder_basic_types(self):
        """Test strategy builder with basic types."""
        builder = StrategyBuilder()
        
        # Integer strategy
        int_strategy = builder.build_strategy(
            TypeAnnotation(base_type="int"),
            "x"
        )
        assert "st.integers()" in int_strategy.generator_code
        
        # String strategy
        str_strategy = builder.build_strategy(
            TypeAnnotation(base_type="str"),
            "s"
        )
        assert "st.text()" in str_strategy.generator_code
        
        # Boolean strategy
        bool_strategy = builder.build_strategy(
            TypeAnnotation(base_type="bool"),
            "b"
        )
        assert "st.booleans()" in bool_strategy.generator_code
    
    def test_strategy_builder_collections(self):
        """Test strategy builder with collection types."""
        builder = StrategyBuilder()
        
        # List[int]
        list_int = TypeAnnotation(
            base_type="List",
            generic_args=[TypeAnnotation(base_type="int")]
        )
        list_strategy = builder.build_strategy(list_int, "lst")
        assert "st.lists(" in list_strategy.generator_code
        assert "st.integers()" in list_strategy.generator_code
        
        # Dict[str, int]
        dict_type = TypeAnnotation(
            base_type="Dict",
            generic_args=[
                TypeAnnotation(base_type="str"),
                TypeAnnotation(base_type="int")
            ]
        )
        dict_strategy = builder.build_strategy(dict_type, "d")
        assert "st.dictionaries(" in dict_strategy.generator_code
    
    def test_strategy_builder_optional(self):
        """Test strategy builder with Optional types."""
        builder = StrategyBuilder()
        
        # Optional[str]
        optional_str = TypeAnnotation(
            base_type="str",
            is_optional=True
        )
        strategy = builder.build_strategy(optional_str, "s")
        assert "st.one_of(" in strategy.generator_code
        assert "st.none()" in strategy.generator_code
        assert "st.text()" in strategy.generator_code
    
    def test_python_adapter_test_generation(self):
        """Test Python adapter test code generation."""
        adapter = PythonPropertyAdapter()
        
        signature = FunctionSignature(
            name="add",
            parameters=[
                Parameter(
                    name="a",
                    type_annotation=TypeAnnotation(base_type="int")
                ),
                Parameter(
                    name="b",
                    type_annotation=TypeAnnotation(base_type="int")
                ),
            ],
            return_type=TypeAnnotation(base_type="int"),
            source_location=SourceLocation(
                file_path="test.py",
                line_number=1
            ),
            language=Language.PYTHON
        )
        
        test_code = adapter.generate_test_code(
            signature=signature,
            property_assertion="add(a, b) == add(b, a)"
        )
        
        # Verify test code structure
        assert "from hypothesis import given" in test_code
        assert "import hypothesis.strategies as st" in test_code
        assert "@given(" in test_code
        assert "def test_add_" in test_code
        assert "add(a, b) == add(b, a)" in test_code
    
    def test_error_handler_configuration_error(self):
        """Test error handler with configuration errors."""
        handler = ErrorHandler()
        
        error = ValueError("num_examples must be at least 1")
        from property_based_testing.models import ErrorContext
        
        context = ErrorContext(error_category="configuration")
        formatted = handler.format_error(error, context)
        
        assert formatted.title == "Configuration Error"
        assert "num_examples" in formatted.description
        assert len(formatted.suggested_fixes) > 0
        assert formatted.severity == "error"
    
    def test_error_handler_strategy_error(self):
        """Test error handler with strategy errors."""
        handler = ErrorHandler()
        
        error = TypeError("Unsupported type: CustomClass")
        from property_based_testing.models import ErrorContext
        
        context = ErrorContext(
            error_category="strategy",
            function_name="process_data"
        )
        formatted = handler.format_error(error, context)
        
        assert formatted.title == "Strategy Generation Error"
        assert "strategy" in formatted.description.lower()
        assert len(formatted.suggested_fixes) > 0
    
    def test_test_config_validation(self):
        """Test TestConfig validation."""
        # Valid config
        config = TestConfig(
            num_examples=100,
            timeout_seconds=60,
            seed=42
        )
        assert config.num_examples == 100
        assert config.timeout_seconds == 60
        assert config.seed == 42
        
        # Invalid num_examples
        with pytest.raises(ValueError):
            TestConfig(num_examples=0)
        
        # Invalid timeout
        with pytest.raises(ValueError):
            TestConfig(timeout_seconds=0)
        
        # Invalid seed
        with pytest.raises(ValueError):
            TestConfig(seed=-1)
        
        with pytest.raises(ValueError):
            TestConfig(seed=2**32)
    
    def test_end_to_end_simple_function(self):
        """Test end-to-end generation for a simple function."""
        adapter = PythonPropertyAdapter()
        
        # Create signature for: def reverse(s: str) -> str
        signature = FunctionSignature(
            name="reverse",
            parameters=[
                Parameter(
                    name="s",
                    type_annotation=TypeAnnotation(base_type="str")
                )
            ],
            return_type=TypeAnnotation(base_type="str"),
            source_location=SourceLocation(
                file_path="test.py",
                line_number=1
            ),
            language=Language.PYTHON
        )
        
        # Generate test
        test_code = adapter.generate_test_code(
            signature=signature,
            property_assertion="reverse(reverse(s)) == s"
        )
        
        # Verify generated test
        assert "from hypothesis import given" in test_code
        assert "@given(s=st.text())" in test_code
        assert "def test_reverse_" in test_code
        assert "reverse(reverse(s)) == s" in test_code
    
    def test_end_to_end_complex_function(self):
        """Test end-to-end generation for a complex function."""
        adapter = PythonPropertyAdapter()
        
        # Create signature for: def merge(a: List[int], b: List[int]) -> List[int]
        signature = FunctionSignature(
            name="merge",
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
                file_path="test.py",
                line_number=1
            ),
            language=Language.PYTHON
        )
        
        # Generate test
        test_code = adapter.generate_test_code(
            signature=signature,
            property_assertion="len(merge(a, b)) == len(a) + len(b)"
        )
        
        # Verify generated test
        assert "from hypothesis import given" in test_code
        assert "@given(" in test_code
        assert "a=st.lists(st.integers())" in test_code
        assert "b=st.lists(st.integers())" in test_code
        assert "def test_merge_" in test_code
        assert "len(merge(a, b)) == len(a) + len(b)" in test_code


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
