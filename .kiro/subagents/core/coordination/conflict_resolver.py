"""
Conflict Resolver for Kiro Parallel Subagents.

This module provides conflict detection and resolution mechanisms to prevent
concurrent modifications by multiple subagents. It analyzes file dependencies,
detects conflicts, and provides notifications when conflicts are detected.

Requirements:
- 2.1: File identification and dependency analysis
- 2.4: Conflict-based queueing
- 2.5: Conflict notification
"""

import asyncio
import os
from typing import Dict, List, Optional, Set, Tuple
from pathlib import Path

from ..models import Task, FileLock, DeadlockInfo
from .file_lock_manager import FileLockManager


class ConflictNotification:
    """
    Represents a notification about a detected conflict.
    
    Attributes:
        conflict_type: Type of conflict (file_lock, dependency, deadlock)
        message: Human-readable description of the conflict
        task_id: ID of the task that encountered the conflict
        conflicting_files: List of files involved in the conflict
        conflicting_subagents: List of subagent IDs involved in the conflict
        timestamp: Unix timestamp when conflict was detected
    """
    
    def __init__(
        self,
        conflict_type: str,
        message: str,
        task_id: str,
        conflicting_files: List[str] = None,
        conflicting_subagents: List[str] = None
    ):
        import time
        self.conflict_type = conflict_type
        self.message = message
        self.task_id = task_id
        self.conflicting_files = conflicting_files or []
        self.conflicting_subagents = conflicting_subagents or []
        self.timestamp = time.time()
    
    def __str__(self) -> str:
        """Return human-readable string representation."""
        return (
            f"[{self.conflict_type.upper()}] Task {self.task_id}: {self.message}\n"
            f"  Files: {', '.join(self.conflicting_files) if self.conflicting_files else 'N/A'}\n"
            f"  Subagents: {', '.join(self.conflicting_subagents) if self.conflicting_subagents else 'N/A'}"
        )


class ConflictResolver:
    """
    Prevents concurrent modifications to the same files and detects conflicts.
    
    This class provides file dependency analysis, conflict detection, and notification
    mechanisms to coordinate multiple subagents working in parallel. It integrates with
    FileLockManager to enforce mutual exclusion on files.
    
    Attributes:
        _lock_manager: FileLockManager instance for file locking
        _file_dependencies: Cache of file dependencies for tasks
        _conflict_notifications: List of conflict notifications
        _notification_callbacks: List of callback functions for conflict notifications
    """
    
    def __init__(self, lock_manager: Optional[FileLockManager] = None):
        """
        Initialize the ConflictResolver.
        
        Args:
            lock_manager: FileLockManager instance (creates new one if None)
        """
        self._lock_manager = lock_manager or FileLockManager()
        self._file_dependencies: Dict[str, Set[str]] = {}
        self._conflict_notifications: List[ConflictNotification] = []
        self._notification_callbacks: List = []
    
    async def acquire_locks(
        self,
        subagent_id: str,
        files: List[str],
        timeout: float = 30.0
    ) -> bool:
        """
        Attempt to acquire locks on specified files for a subagent.
        
        This method attempts to acquire locks on all specified files atomically.
        If any file is locked by another subagent, it will wait up to the timeout
        period. If locks cannot be acquired, a conflict notification is generated.
        
        Args:
            subagent_id: Identifier of the requesting subagent
            files: List of file paths to lock
            timeout: Maximum time to wait for locks (seconds)
        
        Returns:
            True if all locks acquired, False if timeout or conflict
        
        Validates:
            Requirements 2.1, 2.2 - File lock acquisition with conflict detection
        """
        if not files:
            return True
        
        # Normalize file paths
        normalized_files = [self._normalize_path(f) for f in files]
        
        # Check for conflicts before attempting to acquire
        conflicts = await self.check_conflicts(normalized_files)
        
        if conflicts:
            # Generate conflict notification
            conflicting_subagents = list(set(conflicts.values()))
            conflicting_files = list(conflicts.keys())
            
            notification = ConflictNotification(
                conflict_type="file_lock",
                message=f"Cannot acquire locks: {len(conflicting_files)} file(s) locked by other subagent(s)",
                task_id=subagent_id,  # Using subagent_id as task identifier
                conflicting_files=conflicting_files,
                conflicting_subagents=conflicting_subagents
            )
            
            await self._notify_conflict(notification)
        
        # Attempt to acquire locks
        success = await self._lock_manager.acquire_multiple(
            normalized_files,
            subagent_id,
            timeout
        )
        
        if not success and not conflicts:
            # Timeout occurred without initial conflicts (race condition)
            # Check again to identify which files are now locked
            current_conflicts = await self.check_conflicts(normalized_files)
            if current_conflicts:
                notification = ConflictNotification(
                    conflict_type="file_lock",
                    message=f"Lock acquisition timeout: {len(current_conflicts)} file(s) became locked during wait",
                    task_id=subagent_id,
                    conflicting_files=list(current_conflicts.keys()),
                    conflicting_subagents=list(set(current_conflicts.values()))
                )
                await self._notify_conflict(notification)
        
        return success
    
    async def release_locks(self, subagent_id: str) -> None:
        """
        Release all locks held by a subagent.
        
        This method releases all file locks held by the specified subagent,
        making the files available for other subagents.
        
        Args:
            subagent_id: Identifier of the subagent releasing locks
        
        Validates:
            Requirements 2.3 - Lock release on completion
        """
        await self._lock_manager.release_all(subagent_id)
    
    async def check_conflicts(
        self,
        files: List[str]
    ) -> Dict[str, str]:
        """
        Check which files are currently locked.
        
        This method checks if any of the specified files are currently locked
        by other subagents.
        
        Args:
            files: List of file paths to check
        
        Returns:
            Dictionary mapping locked files to subagent IDs holding the locks
        
        Validates:
            Requirements 2.2, 2.4 - Conflict detection
        """
        conflicts = {}
        
        # Normalize file paths
        normalized_files = [self._normalize_path(f) for f in files]
        
        for file_path in normalized_files:
            lock = await self._lock_manager.check_lock(file_path)
            if lock:
                conflicts[file_path] = lock.locked_by
        
        return conflicts
    
    async def detect_deadlocks(self) -> List[DeadlockInfo]:
        """
        Detect circular lock dependencies that could cause deadlocks.
        
        This method analyzes the current lock state to identify potential deadlock
        situations where subagents are waiting for locks held by each other in a
        circular dependency.
        
        Returns:
            List of DeadlockInfo objects describing detected deadlocks
        
        Validates:
            Requirements 2.4 - Deadlock detection
        """
        import time
        deadlocks = []
        
        # Get all current locks
        all_locks = await self._lock_manager.get_all_locks()
        
        # Build a graph of subagent dependencies
        # subagent_files[subagent_id] = set of files locked by that subagent
        subagent_files: Dict[str, Set[str]] = {}
        
        for lock in all_locks:
            if lock.locked_by not in subagent_files:
                subagent_files[lock.locked_by] = set()
            subagent_files[lock.locked_by].add(lock.file_path)
        
        # For deadlock detection, we would need to know which subagents are waiting
        # for which files. Since we don't track waiting state in this implementation,
        # we can only detect potential deadlocks based on lock patterns.
        
        # A simple heuristic: if multiple subagents hold locks and there are
        # overlapping file dependencies, there's potential for deadlock
        subagent_ids = list(subagent_files.keys())
        
        for i, subagent1 in enumerate(subagent_ids):
            for subagent2 in subagent_ids[i+1:]:
                files1 = subagent_files[subagent1]
                files2 = subagent_files[subagent2]
                
                # Check if there are any overlapping dependencies
                # (This is a simplified check - real deadlock detection would need
                # to track waiting state and build a wait-for graph)
                if files1 and files2:
                    # If both subagents hold locks, they could potentially deadlock
                    # if they try to acquire each other's files
                    all_files = files1.union(files2)
                    
                    if len(all_files) > 1:  # Multiple files involved
                        deadlock = DeadlockInfo(
                            subagent_ids=[subagent1, subagent2],
                            file_paths=list(all_files),
                            detected_at=time.time()
                        )
                        deadlocks.append(deadlock)
        
        # Notify about detected deadlocks
        for deadlock in deadlocks:
            notification = ConflictNotification(
                conflict_type="deadlock",
                message=f"Potential deadlock detected between {len(deadlock.subagent_ids)} subagent(s)",
                task_id="system",
                conflicting_files=deadlock.file_paths,
                conflicting_subagents=deadlock.subagent_ids
            )
            await self._notify_conflict(notification)
        
        return deadlocks
    
    async def analyze_file_dependencies(
        self,
        task: Task
    ) -> Set[str]:
        """
        Analyze a task to identify all files that will be modified.
        
        This method examines the task description and type to determine which files
        will be modified during task execution. It includes both explicitly specified
        files and implicitly related files (e.g., test files for implementation tasks).
        
        Args:
            task: Task to analyze
        
        Returns:
            Set of file paths that will be modified
        
        Validates:
            Requirements 2.1 - File identification completeness
        """
        files = set()
        
        # Add explicitly specified files
        for file_path in task.files:
            normalized = self._normalize_path(file_path)
            files.add(normalized)
        
        # Analyze task type to identify implicit dependencies
        if task.type.value == "implementation":
            # Implementation tasks may also modify related test files
            for file_path in task.files:
                test_file = self._get_test_file_path(file_path)
                if test_file:
                    files.add(self._normalize_path(test_file))
        
        elif task.type.value == "testing":
            # Testing tasks may need to read the implementation files
            for file_path in task.files:
                impl_file = self._get_implementation_file_path(file_path)
                if impl_file:
                    # Note: We don't add impl_file to locks for testing tasks
                    # because tests only read, not modify implementation
                    pass
        
        elif task.type.value == "documentation":
            # Documentation tasks may modify README and related docs
            for file_path in task.files:
                if file_path.endswith('.py'):
                    # Python files get docstrings
                    files.add(self._normalize_path(file_path))
                # Could also add README.md if it exists in the same directory
        
        elif task.type.value == "refactoring":
            # Refactoring tasks modify the specified files and their tests
            for file_path in task.files:
                normalized = self._normalize_path(file_path)
                files.add(normalized)
                test_file = self._get_test_file_path(file_path)
                if test_file:
                    files.add(self._normalize_path(test_file))
        
        # Cache the dependencies for this task
        self._file_dependencies[task.id] = files
        
        return files
    
    async def can_execute_task(
        self,
        task: Task,
        subagent_id: str
    ) -> Tuple[bool, Optional[str]]:
        """
        Check if a task can be executed without conflicts.
        
        This method analyzes the task's file dependencies and checks if all required
        files are available (not locked by other subagents).
        
        Args:
            task: Task to check
            subagent_id: ID of the subagent that would execute the task
        
        Returns:
            Tuple of (can_execute, reason) where can_execute is True if task can run,
            and reason is a string explaining why not if can_execute is False
        
        Validates:
            Requirements 2.4 - Conflict-based queueing
        """
        # Analyze file dependencies
        required_files = await self.analyze_file_dependencies(task)
        
        if not required_files:
            return True, None
        
        # Check for conflicts
        conflicts = await self.check_conflicts(list(required_files))
        
        if conflicts:
            conflicting_subagents = list(set(conflicts.values()))
            reason = (
                f"Cannot execute: {len(conflicts)} file(s) locked by "
                f"{len(conflicting_subagents)} other subagent(s): "
                f"{', '.join(conflicting_subagents)}"
            )
            return False, reason
        
        return True, None
    
    def register_notification_callback(self, callback) -> None:
        """
        Register a callback function to be called when conflicts are detected.
        
        The callback function should accept a ConflictNotification object as its
        only argument. Multiple callbacks can be registered.
        
        Args:
            callback: Async function that accepts ConflictNotification
        
        Validates:
            Requirements 2.5 - Conflict notification system
        """
        self._notification_callbacks.append(callback)
    
    async def get_conflict_notifications(
        self,
        since: Optional[float] = None
    ) -> List[ConflictNotification]:
        """
        Get conflict notifications, optionally filtered by timestamp.
        
        Args:
            since: Unix timestamp to filter notifications (only return notifications after this time)
        
        Returns:
            List of ConflictNotification objects
        """
        if since is None:
            return list(self._conflict_notifications)
        
        return [
            notification for notification in self._conflict_notifications
            if notification.timestamp >= since
        ]
    
    async def clear_conflict_notifications(self) -> None:
        """Clear all stored conflict notifications."""
        self._conflict_notifications.clear()
    
    def _normalize_path(self, file_path: str) -> str:
        """
        Normalize a file path to a canonical form.
        
        This ensures consistent path comparison across different platforms
        and path representations.
        
        Args:
            file_path: File path to normalize
        
        Returns:
            Normalized file path
        """
        # Convert to Path object and resolve to absolute path
        path = Path(file_path)
        
        # If path is relative, keep it relative but normalize
        if not path.is_absolute():
            # Normalize separators and remove redundant parts
            return str(Path(os.path.normpath(file_path)))
        
        # For absolute paths, resolve completely
        return str(path.resolve())
    
    def _get_test_file_path(self, impl_file: str) -> Optional[str]:
        """
        Get the corresponding test file path for an implementation file.
        
        Args:
            impl_file: Path to implementation file
        
        Returns:
            Path to test file, or None if not applicable
        """
        path = Path(impl_file)
        
        # Skip if already a test file
        if path.name.startswith('test_') or '_test' in path.name:
            return None
        
        # Skip if not a Python file
        if path.suffix != '.py':
            return None
        
        # Determine test file location
        # Convention: tests/test_<module>.py or <module>_test.py
        
        # Try tests/ directory structure
        if 'core' in path.parts or '.core' in path.parts:
            # For core files, tests are in root tests/ directory
            test_name = f"test_{path.stem}.py"
            return str(Path('tests') / test_name)
        
        # For other files, test file is in same directory
        test_name = f"test_{path.name}"
        return str(path.parent / test_name)
    
    def _get_implementation_file_path(self, test_file: str) -> Optional[str]:
        """
        Get the corresponding implementation file path for a test file.
        
        Args:
            test_file: Path to test file
        
        Returns:
            Path to implementation file, or None if not applicable
        """
        path = Path(test_file)
        
        # Check if this is a test file
        if not (path.name.startswith('test_') or '_test' in path.name):
            return None
        
        # Extract implementation file name
        if path.name.startswith('test_'):
            impl_name = path.name[5:]  # Remove 'test_' prefix
        elif path.name.endswith('_test.py'):
            impl_name = path.name[:-8] + '.py'  # Remove '_test' suffix
        else:
            return None
        
        # Determine implementation file location
        if path.parent.name == 'tests':
            # Tests in tests/ directory, implementation in core/
            # This is a simplified heuristic
            return str(Path('core') / impl_name)
        
        # Test file in same directory as implementation
        return str(path.parent / impl_name)
    
    async def _notify_conflict(self, notification: ConflictNotification) -> None:
        """
        Send a conflict notification to all registered callbacks.
        
        Args:
            notification: ConflictNotification to send
        
        Validates:
            Requirements 2.5 - Conflict notification
        """
        # Store notification
        self._conflict_notifications.append(notification)
        
        # Call all registered callbacks
        for callback in self._notification_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(notification)
                else:
                    callback(notification)
            except Exception as e:
                # Don't let callback errors break the notification system
                print(f"Error in conflict notification callback: {e}")
    
    @property
    def lock_manager(self) -> FileLockManager:
        """Get the underlying FileLockManager instance."""
        return self._lock_manager
