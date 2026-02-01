"""
Kiro plugin factory for creating Kiro-specific adapters.

This module provides the factory implementation for the Kiro plugin,
which creates adapters that work with Kiro IDE tools.
"""

import sys
import os
from typing import Optional, Any

# Add parent directories to path for imports
parent_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from factory.plugin_factory import PluginFactory
from core.interfaces.context_provider import ContextProvider
from core.interfaces.filesystem_adapter import FileSystemAdapter
from core.interfaces.template_engine import TemplateEngine
from plugins.kiro.kiro_context_provider import KiroContextProvider
from plugins.kiro.kiro_filesystem_adapter import KiroFileSystemAdapter
from plugins.kiro.kiro_template_engine import KiroTemplateEngine
from .kiro_template_engine import KiroTemplateEngine

class KiroPluginFactory(PluginFactory):
    """
    Factory for creating Kiro plugin adapters.
    """
    
    def create_context_provider(self, kiro_tools=None, **kwargs):
        """
        Create Kiro context provider.
        
        Args:
            kiro_tools: Kiro tools object for reading steering files
            **kwargs: Additional configuration (ignored)
            
        Returns:
            KiroContextProvider instance
            
        Raises:
            ValueError: If kiro_tools is not provided
        """
        if kiro_tools is None:
            raise ValueError(
                "kiro_tools required for Kiro plugin. "
                "Pass kiro_tools=<tools_object> to create_context_provider()"
            )
        
        return KiroContextProvider(kiro_tools)
    
    def create_filesystem_adapter(self, kiro_tools: Optional[Any] = None, **kwargs) -> FileSystemAdapter:
        """
        Create Kiro filesystem adapter.
        
        Args:
            kiro_tools: The Kiro tools object (required)
            **kwargs: Additional arguments
            
        Returns:
            KiroFileSystemAdapter instance
            
        Raises:
            ValueError: If kiro_tools is missing
        """
        if kiro_tools is None:
            raise ValueError("kiro_tools required for Kiro plugin filesystem adapter")
        return KiroFileSystemAdapter(kiro_tools)
    
    def create_template_engine(self, llm_client: Optional[Any] = None, **kwargs) -> TemplateEngine:
        """
        Create Kiro template engine.
        
        Args:
            llm_client: The LLM client object (required)
            **kwargs: Additional arguments
            
        Returns:
            KiroTemplateEngine instance
            
        Raises:
            ValueError: If llm_client is missing
        """
        if llm_client is None:
            raise ValueError("llm_client required for Kiro plugin template engine")
        return KiroTemplateEngine(llm_client)
    
    def get_plugin_name(self) -> str:
        """Get plugin name."""
        return "kiro"