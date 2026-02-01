"""
Core Interfaces for Kiro Parallel Subagents.

This package defines the adapter interfaces that enable the core engine to work
with different plugin implementations (Kiro, Studio Mode, etc.).

Version: 1.0
Status: FROZEN (changes require both team approvals)
"""

from .context_provider import ContextProvider
from .filesystem_adapter import FileSystemAdapter
from .template_engine import TemplateEngine

__all__ = [
    'ContextProvider',
    'FileSystemAdapter',
    'TemplateEngine',
]

__version__ = '1.0.0'
