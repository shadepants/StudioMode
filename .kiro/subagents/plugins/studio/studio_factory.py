"""
Studio Plugin Factory.

This module provides the factory implementation for the Studio plugin,
creating adapters for the Studio Mode environment.
"""

from typing import Optional, Any
from factory.plugin_factory import PluginFactory, register_plugin
from core.interfaces.context_provider import ContextProvider
from core.interfaces.filesystem_adapter import FileSystemAdapter
from core.interfaces.template_engine import TemplateEngine

from .studio_context_provider import StudioContextProvider
from .studio_filesystem_adapter import StudioFileSystemAdapter
from .studio_template_engine import StudioTemplateEngine

class StudioPluginFactory(PluginFactory):
    """
    Factory for creating Studio Mode plugin adapters.
    """
    
    def create_context_provider(self, config_path: Optional[str] = None, **kwargs) -> ContextProvider:
        """
        Create Studio context provider.
        
        Args:
            config_path: Path to configuration
            **kwargs: Additional arguments
            
        Returns:
            StudioContextProvider instance
        """
        return StudioContextProvider(config_path or ".studio/config")
    
    def create_filesystem_adapter(self, **kwargs) -> FileSystemAdapter:
        """
        Create Studio filesystem adapter.
        
        Args:
            **kwargs: Additional arguments
            
        Returns:
            StudioFileSystemAdapter instance
        """
        return StudioFileSystemAdapter()
    
    def create_template_engine(self, llm_client: Optional[Any] = None, **kwargs) -> TemplateEngine:
        """
        Create Studio template engine.
        
        Args:
            llm_client: The LLM client object (required)
            **kwargs: Additional arguments
            
        Returns:
            StudioTemplateEngine instance
            
        Raises:
            ValueError: If llm_client is missing
        """
        if llm_client is None:
            raise ValueError("llm_client required for Studio plugin template engine")
        return StudioTemplateEngine(llm_client)
    
    def get_plugin_name(self) -> str:
        """Get plugin name."""
        return "studio"

# Register Studio plugin
register_plugin("studio", StudioPluginFactory)
