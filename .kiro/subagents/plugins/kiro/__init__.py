"""
Kiro Plugin for Parallel Subagents.

This plugin adapts the core subagent engine to work with Kiro IDE tools.
It implements the three core interfaces using Kiro's tool system:
- KiroContextProvider: Loads context from .kiro/steering/ files
- KiroFileSystemAdapter: Uses Kiro tools (fsWrite, strReplace, executePwsh)
- KiroTemplateEngine: Generates code using LLM with Studio Mode patterns

Version: 1.0.0
"""

import sys
import os

# Add parent directories to path for imports
parent_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from .kiro_context_provider import KiroContextProvider
from .kiro_filesystem_adapter import KiroFileSystemAdapter
from .kiro_template_engine import KiroTemplateEngine
from .kiro_factory import KiroPluginFactory

# Register Kiro plugin with the global registry
try:
    from factory.plugin_factory import register_plugin
    register_plugin("kiro", KiroPluginFactory)
except (ImportError, ValueError):
    # Factory module not available yet or plugin already registered
    pass

__all__ = [
    'KiroContextProvider',
    'KiroFileSystemAdapter',
    'KiroTemplateEngine',
    'KiroPluginFactory'
]

__version__ = "1.0.0"