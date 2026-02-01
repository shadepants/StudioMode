"""
Studio Plugin Package.

This package contains the Studio Mode plugin implementation, including
adapters for the Antigravity IDE environment and the plugin factory.
"""

from factory.plugin_factory import register_plugin
from .studio_context_provider import StudioContextProvider
from .studio_filesystem_adapter import StudioFileSystemAdapter
from .studio_template_engine import StudioTemplateEngine
from .studio_factory import StudioPluginFactory

# Register Studio plugin
register_plugin("studio", StudioPluginFactory)

__all__ = [
    "StudioContextProvider",
    "StudioFileSystemAdapter",
    "StudioTemplateEngine",
    "StudioPluginFactory"
]
