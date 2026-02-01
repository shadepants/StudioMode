"""
Kiro Template Engine Implementation.

This module implements the TemplateEngine interface for Kiro IDE,
using LLM-based code generation with Studio Mode patterns.
"""

from typing import Dict, Any, Optional, List
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from core.interfaces.template_engine import TemplateEngine


class KiroTemplateEngine(TemplateEngine):
    """
    Generates code using LLM with Studio Mode patterns.
    
    This implementation uses an LLM client to generate code that follows
    Studio Mode conventions and patterns. It validates generated code
    against project-specific rules.
    
    Example Usage:
        ```python
        engine = KiroTemplateEngine(llm_client)
        
        # Generate service code
        service_code = await engine.generate_service(
            description="Create authentication service",
            context={"tech": "...", "conventions": "..."}
        )
        ```
    """
    
    def __init__(self, llm_client):
        """
        Initialize the Kiro template engine.
        
        Args:
            llm_client: LLM client with generate() method
        """
        self.llm = llm_client
    
    async def generate_service(
        self,
        description: str,
        context: Dict[str, Any]
    ) -> str:
        """
        Generate service code following Studio Mode patterns.
        
        This method generates a complete service implementation that:
        - Inherits from BaseAgentService
        - Uses async/await for all I/O
        - Imports from .core.config.settings
        - Uses AsyncMemoryClient for state
        - Follows Python-Conventions.md patterns
        
        Args:
            description: Task description explaining what the service should do
            context: Context data from ContextProvider (conventions, patterns, etc.)
        
        Returns:
            Generated service code as a string
        
        Raises:
            ValueError: If description is invalid or insufficient
            RuntimeError: If code generation fails
        """
        prompt = f"""Generate a Python service following Studio Mode patterns.

Task: {description}

Context:
{context.get('tech', '')}

{context.get('conventions', '')}

Requirements:
- Inherit from BaseAgentService
- Use async/await for all I/O operations
- Import from .core.config.settings for configuration
- Use AsyncMemoryClient for state management
- Follow all patterns from Python-Conventions.md
- Include proper error handling
- Add comprehensive docstrings (Google style)

Generate complete, production-ready code with proper imports and error handling."""
        
        return await self.llm.generate(prompt)
    
    async def generate_function(
        self,
        description: str,
        context: Dict[str, Any],
        function_type: Optional[str] = None
    ) -> str:
        """
        Generate function code following Studio Mode patterns.
        
        This method generates a standalone function or method based on the
        description. Can generate different types of functions (async, sync,
        class methods, etc.).
        
        Args:
            description: Function description explaining what it should do
            context: Context data from ContextProvider
            function_type: Type of function ("async", "sync", "classmethod", etc.)
        
        Returns:
            Generated function code as a string
        
        Raises:
            ValueError: If description is invalid
            RuntimeError: If code generation fails
        """
        # Determine if function should be async
        # Default to async unless explicitly set to sync
        is_async = function_type != "sync"
        async_keyword = "async " if is_async else ""
        
        prompt = f"""Generate a Python function following Studio Mode patterns.

Task: {description}

Function Type: {function_type or 'async'}

Context:
{context.get('conventions', '')}

Requirements:
- Use {async_keyword}def for function definition
- Include type hints for all parameters and return value
- Add comprehensive docstring (Google style)
- Include proper error handling
- Follow Python-Conventions.md patterns

Generate complete, production-ready function code."""
        
        return await self.llm.generate(prompt)
    
    async def generate_test(
        self,
        code: str,
        context: Dict[str, Any],
        test_type: Optional[str] = None
    ) -> str:
        """
        Generate test code for given code.
        
        This method generates tests for existing code. Can generate different
        types of tests (unit, integration, property-based).
        
        Args:
            code: Code to test
            context: Context data from ContextProvider
            test_type: Type of test ("unit", "integration", "property", etc.)
        
        Returns:
            Generated test code as a string
        
        Raises:
            ValueError: If code is invalid or cannot be parsed
            RuntimeError: If test generation fails
        """
        test_framework = context.get('test_framework', 'pytest')
        test_style = context.get('test_style', 'property_based')
        
        prompt = f"""Generate {test_type or 'unit'} tests for the following code using {test_framework}.

Code to test:
```python
{code}
```

Test Style: {test_style}

Requirements:
- Use {test_framework} framework
- Include @pytest.mark.asyncio for async tests
- Test both success and failure cases
- Include edge cases
- Use descriptive test names
- Add docstrings explaining what each test validates

Generate complete test code with all necessary imports."""
        
        return await self.llm.generate(prompt)
    
    async def generate_documentation(
        self,
        code: str,
        context: Dict[str, Any],
        doc_type: Optional[str] = None
    ) -> str:
        """
        Generate documentation for code.
        
        This method generates documentation (docstrings, README sections, API docs)
        for existing code.
        
        Args:
            code: Code to document
            context: Context data from ContextProvider
            doc_type: Type of documentation ("docstring", "readme", "api", etc.)
        
        Returns:
            Generated documentation as a string
        
        Raises:
            ValueError: If code is invalid or cannot be parsed
            RuntimeError: If documentation generation fails
        """
        doc_style = context.get('doc_style', 'google')
        
        prompt = f"""Generate {doc_type or 'docstring'} documentation for the following code.

Code:
```python
{code}
```

Documentation Style: {doc_style}

Requirements:
- Use {doc_style} style docstrings
- Include description of what the code does
- Document all parameters with types
- Document return values
- Document exceptions that can be raised
- Include usage examples if appropriate

Generate complete documentation."""
        
        return await self.llm.generate(prompt)
    
    async def validate_generated_code(
        self,
        code: str,
        validation_rules: Dict[str, Any]
    ) -> tuple[bool, List[str]]:
        """
        Validate generated code against Studio Mode rules.
        
        This method checks if generated code satisfies validation rules.
        Returns a tuple of (is_valid, error_messages).
        
        Args:
            code: Generated code to validate
            validation_rules: Validation rules from ContextProvider
        
        Returns:
            Tuple of (is_valid: bool, errors: List[str])
            - is_valid: True if code passes all validations
            - errors: List of validation error messages (empty if valid)
        """
        errors = []
        
        # Check async requirement
        if validation_rules.get("async_required", False):
            if "async def" not in code and "def " in code:
                errors.append("Function must be async (async_required=True)")
        
        # Check required imports
        required_imports = validation_rules.get("required_imports", [])
        for required_import in required_imports:
            if required_import not in code:
                errors.append(f"Missing required import: {required_import}")
        
        # Check forbidden imports
        forbidden_imports = validation_rules.get("forbidden_imports", [])
        for forbidden_import in forbidden_imports:
            if forbidden_import in code:
                errors.append(f"Forbidden import found: {forbidden_import}")
        
        # Check required base class
        required_base_class = validation_rules.get("required_base_class")
        if required_base_class:
            if f"class " in code and f"({required_base_class})" not in code:
                errors.append(f"Service must inherit from {required_base_class}")
        
        # Check memory client pattern
        memory_client_pattern = validation_rules.get("memory_client_pattern")
        if memory_client_pattern:
            if "MemoryClient" in code and memory_client_pattern not in code:
                errors.append(f"Must use {memory_client_pattern} for memory operations")
        
        # Check config import pattern
        config_import_pattern = validation_rules.get("config_import_pattern")
        if config_import_pattern:
            if "config" in code.lower() and config_import_pattern not in code:
                errors.append(f"Configuration must be imported using: {config_import_pattern}")
        
        return (len(errors) == 0, errors)
