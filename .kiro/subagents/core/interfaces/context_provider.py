"""
ContextProvider Interface - Provides project-specific context for code generation.

This interface abstracts how subagents load project conventions, patterns, and
validation rules. Different implementations can load from different sources:
- Kiro: Reads from .kiro/steering/ files
- Studio: Reads from config files or environment
- Custom: Any other source

Version: 1.0
"""

from abc import ABC, abstractmethod
from typing import Dict, Any


class ContextProvider(ABC):
    """
    Provides project-specific context for code generation.
    
    This interface defines how subagents access project conventions, architectural
    patterns, and validation rules. Implementations determine where this context
    comes from (steering files, config files, databases, etc.).
    
    Example Usage:
        ```python
        provider = KiroContextProvider()
        context = await provider.load_context()
        
        # Use context for code generation
        tech_stack = context.get('tech', '')
        conventions = context.get('conventions', '')
        
        # Get validation rules
        rules = provider.get_validation_rules()
        required_imports = rules.get('required_imports', [])
        ```
    """
    
    @abstractmethod
    async def load_context(self) -> Dict[str, str]:
        """
        Load context data (conventions, patterns, templates).
        
        This method loads all project-specific context that subagents need for
        code generation. The context should include architectural patterns,
        coding conventions, technology stack information, and any other
        project-specific guidance.
        
        Returns:
            Dict mapping context keys to content strings.
            
            Standard keys (recommended but not required):
            - "tech": Technology stack and tools
            - "structure": Project structure and organization
            - "conventions": Coding conventions and style guide
            - "product": Product requirements and domain knowledge
            
            Example:
            {
                "tech": "Python 3.10+, FastAPI, LangGraph...",
                "structure": "Directory layout and module organization...",
                "conventions": "Async/await patterns, import rules...",
                "product": "Studio Mode is an autonomous multi-agent..."
            }
        
        Raises:
            IOError: If context files cannot be read
            ValueError: If context data is invalid or corrupted
        """
        pass
    
    @abstractmethod
    def get_validation_rules(self) -> Dict[str, Any]:
        """
        Get validation rules for generated code.
        
        This method returns the validation rules that generated code must satisfy.
        Rules can include required imports, base classes, patterns, and other
        project-specific requirements.
        
        Returns:
            Dict with validation configuration.
            
            Standard keys (recommended but not required):
            - "required_imports": List of import patterns that must be present
            - "forbidden_imports": List of import patterns that must not be present
            - "required_base_class": Base class that services must inherit from
            - "async_required": Whether async/await is required (bool)
            - "memory_client_pattern": Pattern for memory client usage
            - "config_import_pattern": Pattern for configuration imports
            
            Example:
            {
                "required_imports": [
                    "from .core.config.settings import",
                    "from .core.services.base_service import BaseAgentService"
                ],
                "forbidden_imports": [
                    "import os.environ"  # Use config instead
                ],
                "required_base_class": "BaseAgentService",
                "async_required": True,
                "memory_client_pattern": "AsyncMemoryClient",
                "config_import_pattern": "from .core.config.settings"
            }
        
        Raises:
            ValueError: If validation rules are invalid
        """
        pass
    
    @abstractmethod
    def get_template_config(self) -> Dict[str, Any]:
        """
        Get template configuration for code generation.
        
        This method returns configuration that guides how code templates are
        selected and applied. Different projects may use different template
        styles, testing frameworks, documentation formats, etc.
        
        Returns:
            Dict with template settings.
            
            Standard keys (recommended but not required):
            - "service_template": Template style for services
            - "function_template": Template style for functions
            - "test_framework": Testing framework to use
            - "test_style": Test style (unit, integration, property-based)
            - "doc_style": Documentation style (google, numpy, sphinx)
            - "import_style": Import organization style
            
            Example:
            {
                "service_template": "studio_mode",
                "function_template": "async_first",
                "test_framework": "pytest",
                "test_style": "property_based",
                "doc_style": "google",
                "import_style": "absolute_from_core"
            }
        
        Raises:
            ValueError: If template configuration is invalid
        """
        pass
