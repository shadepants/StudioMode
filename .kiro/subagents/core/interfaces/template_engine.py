"""
TemplateEngine Interface - Generates code from templates.

This interface abstracts code generation so different projects can use different
template styles and generation strategies:
- Kiro: Studio Mode templates with specific patterns
- Studio: Generic templates or LLM-based generation
- Custom: Any other code generation approach

Version: 1.0
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List


class TemplateEngine(ABC):
    """
    Generates code from templates.
    
    This interface defines how subagents generate code. Different implementations
    can use different approaches:
    - Template-based (Jinja2, string formatting)
    - LLM-based (GPT, Claude, Gemini)
    - Hybrid (templates + LLM refinement)
    
    All methods are async to support LLM API calls or other async operations.
    
    Example Usage:
        ```python
        engine = KiroTemplateEngine()
        
        # Generate service code
        service_code = await engine.generate_service(
            description="Create authentication service",
            context={"tech": "...", "conventions": "..."}
        )
        
        # Generate tests
        test_code = await engine.generate_test(
            code=service_code,
            context={"test_framework": "pytest"}
        )
        ```
    """
    
    @abstractmethod
    async def generate_service(
        self,
        description: str,
        context: Dict[str, Any]
    ) -> str:
        """
        Generate service code.
        
        This method generates a complete service implementation based on the
        description and project context. The generated code should follow
        project conventions and patterns.
        
        Args:
            description: Task description explaining what the service should do
            context: Context data from ContextProvider (conventions, patterns, etc.)
        
        Returns:
            Generated service code as a string
        
        Raises:
            ValueError: If description is invalid or insufficient
            RuntimeError: If code generation fails
        
        Example:
            ```python
            code = await engine.generate_service(
                description="Create a user authentication service with login/logout",
                context={
                    "tech": "FastAPI, AsyncMemoryClient",
                    "conventions": "Async/await, BaseAgentService inheritance",
                    "required_base_class": "BaseAgentService"
                }
            )
            
            # Generated code will include:
            # - Service class inheriting from BaseAgentService
            # - Async methods for login/logout
            # - Proper imports from .core.config.settings
            # - Memory client integration
            ```
        
        Note:
            The generated code should be syntactically valid and follow all
            validation rules from the ContextProvider.
        """
        pass
    
    @abstractmethod
    async def generate_function(
        self,
        description: str,
        context: Dict[str, Any],
        function_type: Optional[str] = None
    ) -> str:
        """
        Generate function code.
        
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
        
        Example:
            ```python
            code = await engine.generate_function(
                description="Parse configuration from YAML file",
                context={"conventions": "Use pathlib, async I/O"},
                function_type="async"
            )
            
            # Generated code:
            # async def parse_config(path: Path) -> Dict[str, Any]:
            #     '''Parse configuration from YAML file.'''
            #     async with aiofiles.open(path) as f:
            #         content = await f.read()
            #     return yaml.safe_load(content)
            ```
        """
        pass
    
    @abstractmethod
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
        
        Example:
            ```python
            service_code = '''
            class AuthService(BaseAgentService):
                async def login(self, username: str, password: str) -> bool:
                    # Implementation
                    pass
            '''
            
            test_code = await engine.generate_test(
                code=service_code,
                context={"test_framework": "pytest", "test_style": "unit"},
                test_type="unit"
            )
            
            # Generated test code:
            # @pytest.mark.asyncio
            # async def test_auth_service_login():
            #     service = AuthService(...)
            #     result = await service.login("user", "pass")
            #     assert isinstance(result, bool)
            ```
        """
        pass
    
    @abstractmethod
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
        
        Example:
            ```python
            function_code = '''
            async def process_task(task: Task) -> TaskResult:
                # Implementation
                pass
            '''
            
            docstring = await engine.generate_documentation(
                code=function_code,
                context={"doc_style": "google"},
                doc_type="docstring"
            )
            
            # Generated docstring:
            # '''
            # Process a task and return the result.
            #
            # Args:
            #     task: Task to process
            #
            # Returns:
            #     TaskResult containing execution status and output
            #
            # Raises:
            #     ValueError: If task is invalid
            # '''
            ```
        """
        pass
    
    @abstractmethod
    async def validate_generated_code(
        self,
        code: str,
        validation_rules: Dict[str, Any]
    ) -> tuple[bool, List[str]]:
        """
        Validate generated code against rules.
        
        This method checks if generated code satisfies validation rules.
        Returns a tuple of (is_valid, error_messages).
        
        Args:
            code: Generated code to validate
            validation_rules: Validation rules from ContextProvider
        
        Returns:
            Tuple of (is_valid: bool, errors: List[str])
            - is_valid: True if code passes all validations
            - errors: List of validation error messages (empty if valid)
        
        Example:
            ```python
            code = "def hello(): return 'world'"
            rules = {
                "async_required": True,
                "required_imports": ["from .core.config.settings import"]
            }
            
            is_valid, errors = await engine.validate_generated_code(code, rules)
            
            # is_valid = False
            # errors = [
            #     "Function must be async (async_required=True)",
            #     "Missing required import: from .core.config.settings import"
            # ]
            ```
        """
        pass
