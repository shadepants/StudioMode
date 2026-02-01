"""
File Lock Manager for Kiro Parallel Subagents.

This module provides atomic file locking mechanisms to prevent concurrent modifications
by multiple subagents. It implements timeout-based lock expiration and tracks locks
by file path and subagent ID.

Requirements:
- 2.1: File identification and lock tracking
- 2.2: Mutual exclusion on files
- 2.3: Lock release on completion
"""

import asyncio
import time
from typing import Dict, List, Optional, Set

from ..models import FileLock


class FileLockManager:
    """
    Manages file locks to prevent concurrent modifications by multiple subagents.
    
    This class provides atomic lock acquisition and release operations using asyncio.Lock
    for thread-safe access to the lock registry. It implements timeout-based lock expiration
    to prevent deadlocks from crashed or unresponsive subagents.
    
    Attributes:
        _locks: Dictionary mapping file paths to FileLock objects
        _subagent_locks: Dictionary mapping subagent IDs to sets of locked file paths
        _lock_mutex: Asyncio lock for atomic operations on the lock registry
        _default_timeout: Default lock timeout in seconds
    """
    
    def __init__(self, default_timeout: float = 300.0):
        """
        Initialize the FileLockManager.
        
        Args:
            default_timeout: Default timeout for locks in seconds (default: 300s = 5 minutes)
        """
        self._locks: Dict[str, FileLock] = {}
        self._subagent_locks: Dict[str, Set[str]] = {}
        self._lock_mutex = asyncio.Lock()
        self._default_timeout = default_timeout
    
    async def acquire(
        self,
        file_path: str,
        subagent_id: str,
        timeout: Optional[float] = None
    ) -> bool:
        """
        Attempt to acquire a lock on a file for a subagent.
        
        This method implements atomic lock acquisition with timeout support. If the file
        is already locked by another subagent, the method will wait up to the specified
        timeout for the lock to become available. If the timeout expires, the method
        returns False.
        
        Args:
            file_path: Path to the file to lock
            subagent_id: ID of the subagent requesting the lock
            timeout: Maximum time to wait for lock in seconds (None = wait indefinitely)
        
        Returns:
            True if lock was acquired, False if timeout expired or lock unavailable
        
        Validates:
            Requirements 2.1, 2.2 - Atomic lock acquisition with mutual exclusion
        """
        start_time = time.time()
        
        while True:
            # Check timeout before attempting to acquire
            if timeout is not None:
                elapsed = time.time() - start_time
                if elapsed >= timeout:
                    return False
            
            async with self._lock_mutex:
                # Clean up expired locks first
                await self._cleanup_expired_locks()
                
                # Check if file is already locked
                if file_path in self._locks:
                    existing_lock = self._locks[file_path]
                    
                    # If locked by the same subagent, allow re-acquisition (idempotent)
                    if existing_lock.locked_by == subagent_id:
                        return True
                    
                    # File is locked by another subagent, will retry after releasing mutex
                else:
                    # File is not locked, acquire it atomically
                    # Lock expiration uses default_timeout, not the wait timeout
                    expires_at = time.time() + self._default_timeout
                    
                    lock = FileLock(
                        file_path=file_path,
                        locked_by=subagent_id,
                        locked_at=time.time(),
                        expires_at=expires_at
                    )
                    
                    self._locks[file_path] = lock
                    
                    # Track lock by subagent
                    if subagent_id not in self._subagent_locks:
                        self._subagent_locks[subagent_id] = set()
                    self._subagent_locks[subagent_id].add(file_path)
                    
                    return True
            
            # Wait a bit before retrying
            await asyncio.sleep(0.1)
    
    async def release(self, file_path: str, subagent_id: str) -> bool:
        """
        Release a lock on a file held by a subagent.
        
        This method atomically releases a file lock. It only succeeds if the lock
        is currently held by the specified subagent.
        
        Args:
            file_path: Path to the file to unlock
            subagent_id: ID of the subagent releasing the lock
        
        Returns:
            True if lock was released, False if lock not held by this subagent
        
        Validates:
            Requirements 2.3 - Lock release on completion
        """
        async with self._lock_mutex:
            if file_path not in self._locks:
                return False
            
            lock = self._locks[file_path]
            
            # Only allow release if lock is held by this subagent
            if lock.locked_by != subagent_id:
                return False
            
            # Release the lock
            del self._locks[file_path]
            
            # Remove from subagent tracking
            if subagent_id in self._subagent_locks:
                self._subagent_locks[subagent_id].discard(file_path)
                if not self._subagent_locks[subagent_id]:
                    del self._subagent_locks[subagent_id]
            
            return True
    
    async def release_all(self, subagent_id: str) -> int:
        """
        Release all locks held by a subagent.
        
        This method is typically called when a subagent completes a task or encounters
        an error. It ensures all locks are properly released to prevent deadlocks.
        
        Args:
            subagent_id: ID of the subagent whose locks should be released
        
        Returns:
            Number of locks released
        
        Validates:
            Requirements 2.3 - Lock release on completion
        """
        async with self._lock_mutex:
            if subagent_id not in self._subagent_locks:
                return 0
            
            # Get all files locked by this subagent
            locked_files = list(self._subagent_locks[subagent_id])
            
            # Release each lock
            for file_path in locked_files:
                if file_path in self._locks:
                    del self._locks[file_path]
            
            # Clear subagent tracking
            del self._subagent_locks[subagent_id]
            
            return len(locked_files)
    
    async def check_lock(self, file_path: str) -> Optional[FileLock]:
        """
        Check if a file is currently locked.
        
        Args:
            file_path: Path to the file to check
        
        Returns:
            FileLock object if file is locked, None otherwise
        """
        async with self._lock_mutex:
            await self._cleanup_expired_locks()
            return self._locks.get(file_path)
    
    async def get_locks_by_subagent(self, subagent_id: str) -> List[str]:
        """
        Get all file paths locked by a specific subagent.
        
        Args:
            subagent_id: ID of the subagent
        
        Returns:
            List of file paths locked by the subagent
        """
        async with self._lock_mutex:
            await self._cleanup_expired_locks()
            return list(self._subagent_locks.get(subagent_id, set()))
    
    async def get_all_locks(self) -> List[FileLock]:
        """
        Get all current file locks.
        
        Returns:
            List of all FileLock objects
        """
        async with self._lock_mutex:
            await self._cleanup_expired_locks()
            return list(self._locks.values())
    
    async def is_locked(self, file_path: str) -> bool:
        """
        Check if a file is currently locked.
        
        Args:
            file_path: Path to the file to check
        
        Returns:
            True if file is locked, False otherwise
        """
        async with self._lock_mutex:
            await self._cleanup_expired_locks()
            return file_path in self._locks
    
    async def acquire_multiple(
        self,
        file_paths: List[str],
        subagent_id: str,
        timeout: Optional[float] = None
    ) -> bool:
        """
        Attempt to acquire locks on multiple files atomically.
        
        This method ensures all-or-nothing semantics: either all locks are acquired,
        or none are. This prevents partial lock acquisition which could lead to deadlocks.
        
        Args:
            file_paths: List of file paths to lock
            subagent_id: ID of the subagent requesting the locks
            timeout: Maximum time to wait for all locks in seconds
        
        Returns:
            True if all locks were acquired, False otherwise
        
        Validates:
            Requirements 2.1, 2.2 - Atomic multi-file lock acquisition
        """
        if not file_paths:
            return True
        
        start_time = time.time()
        
        while True:
            async with self._lock_mutex:
                # Clean up expired locks first
                await self._cleanup_expired_locks()
                
                # Check if all files are available
                locked_by_others = []
                for file_path in file_paths:
                    if file_path in self._locks:
                        existing_lock = self._locks[file_path]
                        if existing_lock.locked_by != subagent_id:
                            locked_by_others.append(file_path)
                
                # If any file is locked by another subagent, check timeout
                if locked_by_others:
                    if timeout is not None:
                        elapsed = time.time() - start_time
                        if elapsed >= timeout:
                            return False
                else:
                    # All files are available, acquire all locks
                    # Lock expiration uses default_timeout, not the wait timeout
                    expires_at = time.time() + self._default_timeout
                    
                    for file_path in file_paths:
                        if file_path not in self._locks:
                            lock = FileLock(
                                file_path=file_path,
                                locked_by=subagent_id,
                                locked_at=time.time(),
                                expires_at=expires_at
                            )
                            self._locks[file_path] = lock
                            
                            # Track lock by subagent
                            if subagent_id not in self._subagent_locks:
                                self._subagent_locks[subagent_id] = set()
                            self._subagent_locks[subagent_id].add(file_path)
                    
                    return True
            
            # Wait a bit before retrying
            await asyncio.sleep(0.1)
    
    async def _cleanup_expired_locks(self) -> int:
        """
        Clean up expired locks (internal method, assumes _lock_mutex is held).
        
        This method removes locks that have exceeded their expiration time,
        preventing deadlocks from crashed or unresponsive subagents.
        
        Returns:
            Number of expired locks removed
        
        Validates:
            Requirements 2.3 - Timeout-based lock expiration
        """
        current_time = time.time()
        expired_files = []
        
        # Find expired locks
        for file_path, lock in self._locks.items():
            if current_time >= lock.expires_at:
                expired_files.append(file_path)
        
        # Remove expired locks
        for file_path in expired_files:
            lock = self._locks[file_path]
            subagent_id = lock.locked_by
            
            del self._locks[file_path]
            
            # Remove from subagent tracking
            if subagent_id in self._subagent_locks:
                self._subagent_locks[subagent_id].discard(file_path)
                if not self._subagent_locks[subagent_id]:
                    del self._subagent_locks[subagent_id]
        
        return len(expired_files)
    
    async def cleanup_expired_locks(self) -> int:
        """
        Clean up expired locks (public method with mutex).
        
        This method can be called periodically to clean up expired locks.
        
        Returns:
            Number of expired locks removed
        """
        async with self._lock_mutex:
            return await self._cleanup_expired_locks()
