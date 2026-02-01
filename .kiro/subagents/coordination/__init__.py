"""
Task coordination components for the parallel subagent system.

This package contains the TaskCoordinator, ConflictResolver, and FileLockManager
that manage task distribution, dependency resolution, and conflict prevention.
"""

from .file_lock_manager import FileLockManager

__all__ = ["FileLockManager"]
