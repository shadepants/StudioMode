"""
Strategy Builder

Builds test data generation strategies from type annotations.
Maps generic types to language-specific strategies (Hypothesis for Python,
fast-check for JavaScript/TypeScript).
"""

import logging
from typing import Dict, Any, Optional, Callable, List

from .models import (
    TypeAnnotation,
    Strategy,
    Constraints,
    Language,
)


logger = logging.getLogger(__name__)


class StrategyBuilder:
    """
    Builds test data generation strategies from type annotations.
    
    For MVP, supports basic Python types only. Custom strategy registry
    and advanced type handling will be added in full feature release.
    """
    
    def __init__(self):
        """Initialize the strategy builder."""
        # Custom strategies: type_name -> list of (name, factory) tuples
        self._custom_strategies: Dict[str, List[tuple[str, Callable]]] = {}
        # Default custom strategy per type
        self._default_custom: Dict[str, str] = {}
        
        # Basic type mappings for Python/Hypothesis
        self._python_type_map = {
            "int": "st.integers()",
            "str": "st.text()",
            "float": "st.floats(allow_nan=False, allow_infinity=False)",
            "bool": "st.booleans()",
            "bytes": "st.binary()",
            "None": "st.none()",
            "Any": "st.from_type(Any)",
        }
        
        logger.info("StrategyBuilder initialized")
    
    def build_strategy(
        self,
        type_annotation: TypeAnnotation,
        parameter_name: str,
        language: Language = Language.PYTHON,
        constraints: Optional[Constraints] = None
    ) -> Strategy:
        """
        Build a strategy for the given type annotation.
        
        Maps types to appropriate generators based on the target language.
        For MVP, only Python/Hypothesis is supported.
        
        Args:
            type_annotation: Type annotation to map
            parameter_name: Name of the parameter
            language: Target language (default: Python)
            constraints: Optional constraints for generation
        
        Returns:
            Strategy with generator code
        
        Raises:
            ValueError: If language is not supported
        """
        if language != Language.PYTHON:
            raise ValueError(f"Language {language} not supported in MVP")
        
        logger.debug(f"Building strategy for {parameter_name}: {type_annotation.base_type}")
        
        # Check for custom strategy first
        if type_annotation.base_type in self._custom_strategies:
            # Get the default custom strategy for this type
            strategy_name = self._default_custom.get(type_annotation.base_type)
            if strategy_name:
                # Find the strategy factory
                for name, factory in self._custom_strategies[type_annotation.base_type]:
                    if name == strategy_name:
                        generator_code = factory()
                        return Strategy(
                            parameter_name=parameter_name,
                            type_annotation=type_annotation,
                            generator_code=generator_code,
                            constraints=constraints,
                            custom=True
                        )
            
            # No default set, use the first registered strategy
            if self._custom_strategies[type_annotation.base_type]:
                _, factory = self._custom_strategies[type_annotation.base_type][0]
                generator_code = factory()
                return Strategy(
                    parameter_name=parameter_name,
                    type_annotation=type_annotation,
                    generator_code=generator_code,
                    constraints=constraints,
                    custom=True
                )
        
        # Build strategy based on type
        generator_code = self._build_python_strategy(type_annotation, constraints)
        
        return Strategy(
            parameter_name=parameter_name,
            type_annotation=type_annotation,
            generator_code=generator_code,
            constraints=constraints,
            custom=False
        )
    
    def _build_python_strategy(
        self,
        type_annotation: TypeAnnotation,
        constraints: Optional[Constraints] = None
    ) -> str:
        """
        Build a Hypothesis strategy for a Python type.
        
        Args:
            type_annotation: Type annotation
            constraints: Optional constraints
        
        Returns:
            Hypothesis strategy code as string
        """
        base_type = type_annotation.base_type
        
        # Handle optional types
        if type_annotation.is_optional:
            inner_type = TypeAnnotation(base_type=base_type)
            inner_strategy = self._build_python_strategy(inner_type, constraints)
            return f"st.one_of(st.none(), {inner_strategy})"
        
        # Handle union types
        if type_annotation.is_union:
            union_strategies = []
            for union_type in type_annotation.union_types:
                union_strategy = self._build_python_strategy(union_type, constraints)
                union_strategies.append(union_strategy)
            return f"st.one_of({', '.join(union_strategies)})"
        
        # Handle List types
        if base_type in ["List", "list"]:
            if type_annotation.generic_args:
                element_type = type_annotation.generic_args[0]
                element_strategy = self._build_python_strategy(element_type, constraints)
                
                # Apply length constraints if provided
                if constraints and (constraints.min_length is not None or constraints.max_length is not None):
                    min_len = constraints.min_length or 0
                    max_len = constraints.max_length or None
                    if max_len is not None:
                        return f"st.lists({element_strategy}, min_size={min_len}, max_size={max_len})"
                    else:
                        return f"st.lists({element_strategy}, min_size={min_len})"
                
                return f"st.lists({element_strategy})"
            else:
                return "st.lists(st.integers())"  # Default to list of ints
        
        # Handle Dict types
        if base_type in ["Dict", "dict"]:
            if len(type_annotation.generic_args) >= 2:
                key_type = type_annotation.generic_args[0]
                value_type = type_annotation.generic_args[1]
                key_strategy = self._build_python_strategy(key_type, constraints)
                value_strategy = self._build_python_strategy(value_type, constraints)
                return f"st.dictionaries({key_strategy}, {value_strategy})"
            else:
                return "st.dictionaries(st.text(), st.integers())"  # Default
        
        # Handle Set types
        if base_type in ["Set", "set"]:
            if type_annotation.generic_args:
                element_type = type_annotation.generic_args[0]
                element_strategy = self._build_python_strategy(element_type, constraints)
                return f"st.sets({element_strategy})"
            else:
                return "st.sets(st.integers())"
        
        # Handle Tuple types
        if base_type in ["Tuple", "tuple"]:
            if type_annotation.generic_args:
                element_strategies = []
                for arg_type in type_annotation.generic_args:
                    element_strategy = self._build_python_strategy(arg_type, constraints)
                    element_strategies.append(element_strategy)
                return f"st.tuples({', '.join(element_strategies)})"
            else:
                return "st.tuples(st.integers(), st.integers())"  # Default
        
        # Handle basic types with constraints
        if base_type == "int" and constraints:
            min_val = constraints.min_value
            max_val = constraints.max_value
            if min_val is not None and max_val is not None:
                return f"st.integers(min_value={int(min_val)}, max_value={int(max_val)})"
            elif min_val is not None:
                return f"st.integers(min_value={int(min_val)})"
            elif max_val is not None:
                return f"st.integers(max_value={int(max_val)})"
        
        if base_type == "float" and constraints:
            min_val = constraints.min_value
            max_val = constraints.max_value
            if min_val is not None and max_val is not None:
                return f"st.floats(min_value={min_val}, max_value={max_val}, allow_nan=False, allow_infinity=False)"
            elif min_val is not None:
                return f"st.floats(min_value={min_val}, allow_nan=False, allow_infinity=False)"
            elif max_val is not None:
                return f"st.floats(max_value={max_val}, allow_nan=False, allow_infinity=False)"
        
        if base_type == "str" and constraints:
            if constraints.min_length is not None or constraints.max_length is not None:
                min_len = constraints.min_length or 0
                max_len = constraints.max_length or None
                if max_len is not None:
                    return f"st.text(min_size={min_len}, max_size={max_len})"
                else:
                    return f"st.text(min_size={min_len})"
            
            if constraints.pattern:
                return f"st.from_regex(r'{constraints.pattern}')"
        
        # Handle basic types without constraints
        if base_type in self._python_type_map:
            return self._python_type_map[base_type]
        
        # Unknown type - use from_type
        logger.warning(f"Unknown type: {base_type}, using st.from_type")
        return f"st.from_type({base_type})"
    
    def register_custom_strategy(
        self,
        type_name: str,
        strategy_factory: Callable[[], str],
        strategy_name: Optional[str] = None,
        set_as_default: bool = True
    ) -> None:
        """
        Register a custom generator for a type.
        
        Supports multiple strategies per type. Each strategy has a name
        and can be set as the default for that type.
        
        Args:
            type_name: Name of the type (e.g., "Email", "UUID")
            strategy_factory: Function that returns strategy code as string
            strategy_name: Optional name for this strategy (defaults to type_name)
            set_as_default: Whether to set this as the default strategy for the type
        
        Example:
            >>> builder = StrategyBuilder()
            >>> builder.register_custom_strategy(
            ...     "Email",
            ...     lambda: "st.emails()",
            ...     strategy_name="valid_email"
            ... )
        """
        if strategy_name is None:
            strategy_name = type_name
        
        logger.info(f"Registering custom strategy '{strategy_name}' for type: {type_name}")
        
        # Initialize list if this is the first strategy for this type
        if type_name not in self._custom_strategies:
            self._custom_strategies[type_name] = []
        
        # Check if strategy with this name already exists
        existing_names = [name for name, _ in self._custom_strategies[type_name]]
        if strategy_name in existing_names:
            logger.warning(
                f"Strategy '{strategy_name}' already exists for type {type_name}, "
                "replacing it"
            )
            # Remove the old strategy
            self._custom_strategies[type_name] = [
                (n, f) for n, f in self._custom_strategies[type_name]
                if n != strategy_name
            ]
        
        # Add the new strategy
        self._custom_strategies[type_name].append((strategy_name, strategy_factory))
        
        # Set as default if requested or if it's the first strategy
        if set_as_default or len(self._custom_strategies[type_name]) == 1:
            self._default_custom[type_name] = strategy_name
            logger.debug(f"Set '{strategy_name}' as default strategy for {type_name}")
    
    def get_custom_strategies(self, type_name: str) -> List[str]:
        """
        Get list of registered custom strategy names for a type.
        
        Args:
            type_name: Name of the type
        
        Returns:
            List of strategy names
        """
        if type_name not in self._custom_strategies:
            return []
        return [name for name, _ in self._custom_strategies[type_name]]
    
    def set_default_strategy(self, type_name: str, strategy_name: str) -> None:
        """
        Set the default strategy for a type.
        
        Args:
            type_name: Name of the type
            strategy_name: Name of the strategy to set as default
        
        Raises:
            ValueError: If type or strategy name not found
        """
        if type_name not in self._custom_strategies:
            raise ValueError(f"No custom strategies registered for type: {type_name}")
        
        strategy_names = [name for name, _ in self._custom_strategies[type_name]]
        if strategy_name not in strategy_names:
            raise ValueError(
                f"Strategy '{strategy_name}' not found for type {type_name}. "
                f"Available: {strategy_names}"
            )
        
        self._default_custom[type_name] = strategy_name
        logger.info(f"Set '{strategy_name}' as default strategy for {type_name}")
    
    def validate_strategy(
        self,
        strategy: Strategy,
        expected_type: type,
        num_samples: int = 10
    ) -> tuple[bool, Optional[str]]:
        """
        Verify that a strategy produces values of the correct type.
        
        Generates sample values using the strategy and checks their types.
        This helps catch issues with custom strategies before test execution.
        
        Args:
            strategy: Strategy to validate
            expected_type: Expected Python type
            num_samples: Number of samples to generate for validation (default: 10)
        
        Returns:
            Tuple of (is_valid, error_message)
            - is_valid: True if strategy is valid
            - error_message: None if valid, error description if invalid
        
        Example:
            >>> strategy = Strategy(
            ...     parameter_name="x",
            ...     type_annotation=TypeAnnotation(base_type="int"),
            ...     generator_code="st.integers()",
            ...     constraints=None,
            ...     custom=False
            ... )
            >>> is_valid, error = builder.validate_strategy(strategy, int)
            >>> assert is_valid
        """
        logger.debug(f"Validating strategy for {strategy.parameter_name}")
        
        try:
            # Import hypothesis for validation
            import hypothesis.strategies as st
            from hypothesis import given, settings, Phase
            
            # Parse the strategy code to get the actual strategy object
            # This is a simplified validation - in production, we'd use safer evaluation
            strategy_code = strategy.generator_code
            
            # Create a namespace with hypothesis strategies
            namespace = {"st": st, "Any": Any}
            
            # Evaluate the strategy code
            try:
                strategy_obj = eval(strategy_code, namespace)
            except Exception as e:
                return False, f"Failed to evaluate strategy code: {e}"
            
            # Generate samples and check types
            errors = []
            for i in range(num_samples):
                try:
                    # Generate a single example
                    example = strategy_obj.example()
                    
                    # Check type
                    if not isinstance(example, expected_type):
                        errors.append(
                            f"Sample {i+1}: Expected {expected_type.__name__}, "
                            f"got {type(example).__name__} (value: {example!r})"
                        )
                except Exception as e:
                    errors.append(f"Sample {i+1}: Failed to generate - {e}")
            
            if errors:
                error_msg = f"Strategy validation failed:\n" + "\n".join(errors)
                logger.warning(error_msg)
                return False, error_msg
            
            logger.debug(f"Strategy validation passed for {strategy.parameter_name}")
            return True, None
            
        except ImportError:
            # Hypothesis not available - skip validation
            logger.warning("Hypothesis not available, skipping strategy validation")
            return True, None
        except Exception as e:
            error_msg = f"Unexpected error during validation: {e}"
            logger.error(error_msg)
            return False, error_msg
    
    def get_supported_types(self, language: Language = Language.PYTHON) -> list[str]:
        """
        Get list of supported types for a language.
        
        Args:
            language: Target language
        
        Returns:
            List of supported type names
        """
        if language == Language.PYTHON:
            return list(self._python_type_map.keys()) + [
                "List", "list", "Dict", "dict", "Set", "set", "Tuple", "tuple"
            ]
        else:
            return []
    
    def __repr__(self) -> str:
        """String representation."""
        return f"StrategyBuilder(custom_strategies={len(self._custom_strategies)})"
