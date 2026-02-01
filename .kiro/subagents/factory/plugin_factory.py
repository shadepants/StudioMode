"""
Plugin factory pattern for creating plugin adapters.

This module defines the abstract factory interface and plugin registry
for managing multiple plugin implementations.
"""

from abc import ABC, abstractmethod
from typing import Dict, Type, List
import sys
import os

# Add parent directory to path for imports
parent_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from core.interfaces.context_provider import ContextProvider
from core.interfaces.filesystem_adapter import FileSystemAdapter
from core.interfaces.template_engine import TemplateEngine

class PluginFactory(ABC):
    """
    Abstract factory for creating plugin adapters.
    
    Plugins must implement this interface to provide their specific
    adapter implementations to the generic agent system.
    """
    
    @abstractmethod
    def create_context_provider(self, **kwargs) -> ContextProvider:
        """
        Create context provider for this plugin.
        
        Args:
            **kwargs: Plugin-specific configuration/dependencies
            
        Returns:
            ContextProvider instance
        """
        pass
    
    @abstractmethod
    def create_filesystem_adapter(self, **kwargs) -> FileSystemAdapter:
        """
        Create filesystem adapter for this plugin.
        
        Args:
            **kwargs: Plugin-specific configuration/dependencies
            
        Returns:
            FileSystemAdapter instance
        """
        pass
    
    @abstractmethod
    def create_template_engine(self, **kwargs) -> TemplateEngine:
        """
        Create template engine for this plugin.
        
        Args:
            **kwargs: Plugin-specific configuration/dependencies
            
        Returns:
            TemplateEngine instance
        """
        pass
    
    @abstractmethod
    def get_plugin_name(self) -> str:
        """
        Get the unique name of this plugin.
        
        Returns:
            Plugin name string
        """
        pass


class PluginRegistry:
    """
    Registry for managing available plugins.
    
    This class handles registration and retrieval of plugin factories,
    allowing the system to switch between plugins at runtime.
    """
    
    def __init__(self):
        self._factories: Dict[str, Type[PluginFactory]] = {}
        self._instances: Dict[str, PluginFactory] = {}
    
    def register(self, name: str, factory_cls: Type[PluginFactory]) -> None:
        """
        Register a plugin factory class.
        
        Args:
            name: Unique name for the plugin
            factory_cls: The factory class (not instance)
        """
        if name in self._factories:
            # Allow overwriting for testing/development
            pass
        self._factories[name] = factory_cls
        # Clear cached instance if re-registering
        if name in self._instances:
            del self._instances[name]
    
    def get_factory(self, name: str) -> PluginFactory:
        """
        Get a factory instance by name.
        
        Args:
            name: Name of the plugin to retrieve
            
        Returns:
            Instance of the requested PluginFactory
            
        Raises:
            ValueError: If plugin is not registered
        """
        if name not in self._factories:
            raise ValueError(f"Plugin '{name}' not registered. Available: {list(self._factories.keys())}")
        
        # Lazy instantiation
        if name not in self._instances:
            factory_cls = self._factories[name]
            self._instances[name] = factory_cls()
            
        return self._instances[name]
    
    def list_plugins(self) -> List[str]:
        """
        List all registered plugins.
        
        Returns:
            List of plugin names
        """
        return list(self._factories.keys())


# Global registry instance
_registry = PluginRegistry()

def register_plugin(name: str, factory_cls: Type[PluginFactory]) -> None:
    """
    Register a plugin factory.
    
    Args:
        name: Unique name for the plugin
        factory_cls: The factory class
    """
    _registry.register(name, factory_cls)

def get_plugin_factory(name: str) -> PluginFactory:
    """
    Get a plugin factory by name.
    
    Args:
        name: Name of the plugin
        
    Returns:
        PluginFactory instance
    """
    return _registry.get_factory(name)

def list_plugins() -> List[str]:
    """
    List all registered plugins.
    
    Returns:
        List of plugin names
    """
    return _registry.list_plugins()

def clear_registry() -> None:
    """
    Clear all registered plugins.
    
    This is primarily for testing purposes to reset the global registry.
    """
    _registry._factories.clear()
    _registry._instances.clear()