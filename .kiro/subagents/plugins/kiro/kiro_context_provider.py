"""
Kiro Context Provider Implementation.

This module implements the ContextProvider interface for Kiro IDE,
loading project context from .kiro/steering/ files using Kiro tools.
"""

from typing import Dict, Any
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from core.interfaces.context_provider import ContextProvider
from .kiro_config import KiroConfig


class KiroContextProvider(ContextProvider):
    """
    Provides project context by reading from .kiro/steering/ files.
    
    This implementation uses Kiro's readFile tool to load context from
    steering files that contain project-specific conventions, patterns,
    and architectural guidance.
    
    Example Usage:
        ```python
        provider = KiroContextProvider(kiro_tools)
        context = await provider.load_context()
        
        tech_stack = context.get('tech', '')
        conventions = context.get('conventions', '')
        ```
    """
    
    def __init__(self, kiro_tools):
        """
        Initialize the Kiro context provider.
        
        Args:
            kiro_tools: Kiro tools object with readFile method
        """
        self.tools = kiro_tools
        self.config = KiroConfig()
    
    async def load_context(self) -> Dict[str, str]:
        """
        Load context from .kiro/steering/ files.
        
        This method reads all steering files and returns their content
        as a dictionary. If a file doesn't exist, it's skipped with a
        warning logged.
        
        Returns:
            Dict mapping context keys to file content strings.
            Keys: tech, structure, conventions, product
        
        Raises:
            IOError: If critical steering files cannot be read
        """
        context = {}
        steering_files = self.config.get_steering_files()
        
        for key, file_path in steering_files.items():
            try:
                content = await self.tools.readFile(
                    path=str(file_path),
                    explanation=f"Loading {key} context from steering file"
                )
                context[key] = content
            except FileNotFoundError:
                # Log warning but continue - not all files may exist
                print(f"Warning: Steering file not found: {file_path}")
                context[key] = ""
            except Exception as e:
                # Log error but continue with empty content
                print(f"Error reading {file_path}: {e}")
                context[key] = ""
        
        return context
    
    def get_validation_rules(self) -> Dict[str, Any]:
        """
        Get validation rules for Studio Mode code generation.
        
        These rules define what patterns must be present in generated code
        (required imports, base classes) and what patterns are forbidden.
        
        Returns:
            Dict with validation configuration for Studio Mode:
            - required_imports: List of import patterns that must be present
            - forbidden_imports: List of import patterns that must not be present
            - required_base_class: Base class that services must inherit from
            - async_required: Whether async/await is required (bool)
            - memory_client_pattern: Pattern for memory client usage
            - config_import_pattern: Pattern for configuration imports
        """
        return self.config.get_validation_rules()
    
    def get_template_config(self) -> Dict[str, Any]:
        """
        Get template configuration for Studio Mode code generation.
        
        This configuration guides how code templates are selected and applied,
        including testing framework, documentation style, and import patterns.
        
        Returns:
            Dict with template settings for Studio Mode:
            - service_template: Template style for services ("studio_mode")
            - function_template: Template style for functions ("async_first")
            - test_framework: Testing framework to use ("pytest")
            - test_style: Test style ("property_based")
            - doc_style: Documentation style ("google")
            - import_style: Import organization style ("absolute_from_core")
        """
        return self.config.get_template_config()
