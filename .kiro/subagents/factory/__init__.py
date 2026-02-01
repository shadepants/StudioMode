"""
Factory pattern for plugin management.

This module provides the factory pattern infrastructure for creating
and managing plugin adapters at runtime.
"""

from .plugin_factory import (
    PluginFactory,
    PluginRegistry,
    register_plugin,
    get_plugin_factory,
    list_plugins
)

__all__ = [
    "PluginFactory",
    "PluginRegistry",
    "register_plugin",
    "get_plugin_factory",
    "list_plugins"
]
