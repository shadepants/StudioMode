"""
Specialized subagent implementations.

This package contains the specialized subagent classes:
- SpecializedSubagent: Base class for all specialized subagents
- ImplementationAgent: Generates code following Studio Mode patterns
- TestingAgent: Writes unit tests and property-based tests
- DocumentationAgent: Creates and updates documentation
- RefactoringAgent: Improves code quality without changing behavior
"""

from .specialized_subagent import SpecializedSubagent
from .implementation_agent import ImplementationAgent

__all__ = ['SpecializedSubagent', 'ImplementationAgent']
