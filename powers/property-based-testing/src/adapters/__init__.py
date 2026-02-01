"""Language adapters for property-based testing.

This module contains adapters for different programming languages:
- PythonPropertyAdapter: Interfaces with hypothesis-mcp-server
- JSPropertyAdapter: Interfaces with fast-check-mcp-server
"""

from .python_adapter import PythonPropertyAdapter

__all__ = [
    "PythonPropertyAdapter",
]
