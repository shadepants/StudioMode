"""
Unit tests for FileLockManager.

Tests cover:
- Basic lock acquisition and release
- Mutual exclusion (two subagents cannot lock same file)
- Lock timeout and expiration
- Multiple file locking (atomic all-or-nothing)
- Subagent lock tracking
- Edge cases (re-acquisition, release by wrong subagent, etc.)
- Property-based tests for universal correctness properties
"""

import asyncio
import pytest
import time
from hypothesis import given, strategies as st, settings
from ..coordination.file_lock_manager import FileLockManager


class TestFileLockManager:
    """Test suite for FileLockManager class."""
    
    @pytest.mark.asyncio
    async def test_basic_lock_acquisition(self):
        """Test basic lock acquisition and release."""
        manager = FileLockManager()
        
        # Acquire lock
        success = await manager.acquire("test.py", "subagent-1")
        assert success is True
        
        # Verify lock is held
        is_locked = await manager.is_locked("test.py")
        assert is_locked is True
        
        # Release lock
        released = await manager.release("test.py", "subagent-1")
        assert released is True
        
        # Verify lock is released
        is_locked = await manager.is_locked("test.py")
        assert is_locked is False
    
    @pytest.mark.asyncio
    async def test_mutual_exclusion(self):
        """
        Test mutual exclusion: two subagents cannot lock the same file simultaneously.
        Validates: Requirements 2.2
        """
        manager = FileLockManager()
        
        # Subagent 1 acquires lock
        success1 = await manager.acquire("test.py", "subagent-1")
        assert success1 is True
        
        # Subagent 2 attempts to acquire same lock with short timeout
        success2 = await manager.acquire("test.py", "subagent-2", timeout=0.2)
        assert success2 is False
        
        # Verify only subagent 1 holds the lock
        lock = await manager.check_lock("test.py")
        assert lock is not None
        assert lock.locked_by == "subagent-1"
        
        # Subagent 1 releases lock
        await manager.release("test.py", "subagent-1")
        
        # Now subagent 2 can acquire the lock
        success3 = await manager.acquire("test.py", "subagent-2")
        assert success3 is True
    
    @pytest.mark.asyncio
    async def test_lock_timeout(self):
        """Test that lock acquisition times out when file is locked by another subagent."""
        manager = FileLockManager()
        
        # Subagent 1 acquires lock
        await manager.acquire("test.py", "subagent-1")
        
        # Subagent 2 attempts to acquire with timeout
        start_time = time.time()
        success = await manager.acquire("test.py", "subagent-2", timeout=0.5)
        elapsed = time.time() - start_time
        
        assert success is False
        assert elapsed >= 0.5
        assert elapsed < 1.0  # Should not wait much longer than timeout
    
    @pytest.mark.asyncio
    async def test_lock_expiration(self):
        """
        Test that locks expire after timeout period.
        Validates: Requirements 2.3 - Timeout-based lock expiration
        """
        manager = FileLockManager(default_timeout=0.5)
        
        # Acquire lock with short timeout
        await manager.acquire("test.py", "subagent-1")
        
        # Wait for lock to expire
        await asyncio.sleep(0.6)
        
        # Clean up expired locks
        expired_count = await manager.cleanup_expired_locks()
        assert expired_count == 1
        
        # Lock should now be available
        is_locked = await manager.is_locked("test.py")
        assert is_locked is False
    
    @pytest.mark.asyncio
    async def test_release_all_locks(self):
        """
        Test releasing all locks held by a subagent.
        Validates: Requirements 2.3 - Lock release on completion
        """
        manager = FileLockManager()
        
        # Subagent acquires multiple locks
        await manager.acquire("file1.py", "subagent-1")
        await manager.acquire("file2.py", "subagent-1")
        await manager.acquire("file3.py", "subagent-1")
        
        # Verify locks are held
        locks = await manager.get_locks_by_subagent("subagent-1")
        assert len(locks) == 3
        
        # Release all locks
        released_count = await manager.release_all("subagent-1")
        assert released_count == 3
        
        # Verify all locks are released
        locks = await manager.get_locks_by_subagent("subagent-1")
        assert len(locks) == 0
        
        assert await manager.is_locked("file1.py") is False
        assert await manager.is_locked("file2.py") is False
        assert await manager.is_locked("file3.py") is False
    
    @pytest.mark.asyncio
    async def test_idempotent_acquisition(self):
        """Test that a subagent can re-acquire a lock it already holds."""
        manager = FileLockManager()
        
        # Acquire lock
        success1 = await manager.acquire("test.py", "subagent-1")
        assert success1 is True
        
        # Re-acquire same lock (should succeed immediately)
        success2 = await manager.acquire("test.py", "subagent-1")
        assert success2 is True
        
        # Verify only one lock exists
        all_locks = await manager.get_all_locks()
        assert len(all_locks) == 1
    
    @pytest.mark.asyncio
    async def test_release_by_wrong_subagent(self):
        """Test that a subagent cannot release a lock held by another subagent."""
        manager = FileLockManager()
        
        # Subagent 1 acquires lock
        await manager.acquire("test.py", "subagent-1")
        
        # Subagent 2 attempts to release the lock
        released = await manager.release("test.py", "subagent-2")
        assert released is False
        
        # Lock should still be held by subagent 1
        lock = await manager.check_lock("test.py")
        assert lock is not None
        assert lock.locked_by == "subagent-1"
    
    @pytest.mark.asyncio
    async def test_acquire_multiple_files_success(self):
        """
        Test atomic acquisition of multiple files (all-or-nothing).
        Validates: Requirements 2.1, 2.2
        """
        manager = FileLockManager()
        
        files = ["file1.py", "file2.py", "file3.py"]
        
        # Acquire all files atomically
        success = await manager.acquire_multiple(files, "subagent-1")
        assert success is True
        
        # Verify all files are locked
        for file_path in files:
            is_locked = await manager.is_locked(file_path)
            assert is_locked is True
            
            lock = await manager.check_lock(file_path)
            assert lock.locked_by == "subagent-1"
    
    @pytest.mark.asyncio
    async def test_acquire_multiple_files_partial_conflict(self):
        """Test that acquire_multiple fails if any file is locked by another subagent."""
        manager = FileLockManager()
        
        # Subagent 1 locks one file
        await manager.acquire("file2.py", "subagent-1")
        
        # Subagent 2 attempts to acquire multiple files including the locked one
        files = ["file1.py", "file2.py", "file3.py"]
        success = await manager.acquire_multiple(files, "subagent-2", timeout=0.2)
        assert success is False
        
        # Verify subagent 2 did not acquire any locks (all-or-nothing)
        assert await manager.is_locked("file1.py") is False
        assert await manager.is_locked("file3.py") is False
        
        # Verify file2.py is still locked by subagent 1
        lock = await manager.check_lock("file2.py")
        assert lock.locked_by == "subagent-1"
    
    @pytest.mark.asyncio
    async def test_acquire_multiple_empty_list(self):
        """Test that acquire_multiple with empty list succeeds immediately."""
        manager = FileLockManager()
        
        success = await manager.acquire_multiple([], "subagent-1")
        assert success is True
    
    @pytest.mark.asyncio
    async def test_get_locks_by_subagent(self):
        """Test tracking of locks by subagent ID."""
        manager = FileLockManager()
        
        # Subagent 1 acquires some locks
        await manager.acquire("file1.py", "subagent-1")
        await manager.acquire("file2.py", "subagent-1")
        
        # Subagent 2 acquires different locks
        await manager.acquire("file3.py", "subagent-2")
        
        # Verify tracking
        locks1 = await manager.get_locks_by_subagent("subagent-1")
        assert set(locks1) == {"file1.py", "file2.py"}
        
        locks2 = await manager.get_locks_by_subagent("subagent-2")
        assert set(locks2) == {"file3.py"}
        
        # Non-existent subagent
        locks3 = await manager.get_locks_by_subagent("subagent-3")
        assert locks3 == []
    
    @pytest.mark.asyncio
    async def test_get_all_locks(self):
        """Test retrieving all current locks."""
        manager = FileLockManager()
        
        # Initially no locks
        all_locks = await manager.get_all_locks()
        assert len(all_locks) == 0
        
        # Acquire some locks
        await manager.acquire("file1.py", "subagent-1")
        await manager.acquire("file2.py", "subagent-2")
        
        # Verify all locks are returned
        all_locks = await manager.get_all_locks()
        assert len(all_locks) == 2
        
        file_paths = {lock.file_path for lock in all_locks}
        assert file_paths == {"file1.py", "file2.py"}
    
    @pytest.mark.asyncio
    async def test_concurrent_lock_attempts(self):
        """
        Test that concurrent lock attempts are handled correctly with mutual exclusion.
        
        When multiple subagents try to acquire the same lock concurrently, only one
        should succeed. The others should timeout since the lock is held.
        """
        # Use a longer default timeout for locks so they don't expire during the test
        manager = FileLockManager(default_timeout=10.0)
        
        # Multiple subagents try to acquire the same lock concurrently
        # Use a short timeout so failed attempts don't wait too long
        async def try_acquire(subagent_id: str) -> bool:
            return await manager.acquire("test.py", subagent_id, timeout=0.5)
        
        # Start all acquisition attempts at the same time
        results = await asyncio.gather(
            try_acquire("subagent-1"),
            try_acquire("subagent-2"),
            try_acquire("subagent-3"),
            return_exceptions=False
        )
        
        # Exactly one should succeed (the first to acquire the lock)
        # The others should timeout since the lock is held
        success_count = sum(1 for r in results if r)
        assert success_count == 1, f"Expected 1 success, got {success_count}. Results: {results}"
        
        # Verify only one lock exists
        all_locks = await manager.get_all_locks()
        assert len(all_locks) == 1
        
        # Verify the lock is held by one of the subagents
        lock = all_locks[0]
        assert lock.locked_by in ["subagent-1", "subagent-2", "subagent-3"]
    
    @pytest.mark.asyncio
    async def test_lock_wait_and_acquire(self):
        """Test that a subagent can wait for a lock to become available."""
        manager = FileLockManager()
        
        # Subagent 1 acquires lock
        await manager.acquire("test.py", "subagent-1")
        
        # Subagent 2 starts waiting for the lock
        async def wait_and_acquire():
            await asyncio.sleep(0.3)  # Wait a bit
            return await manager.acquire("test.py", "subagent-2", timeout=2.0)
        
        # Subagent 1 releases lock after delay
        async def release_after_delay():
            await asyncio.sleep(0.5)
            await manager.release("test.py", "subagent-1")
        
        # Run both concurrently
        acquire_task = asyncio.create_task(wait_and_acquire())
        release_task = asyncio.create_task(release_after_delay())
        
        success = await acquire_task
        await release_task
        
        # Subagent 2 should have acquired the lock after subagent 1 released it
        assert success is True
        
        lock = await manager.check_lock("test.py")
        assert lock.locked_by == "subagent-2"
    
    @pytest.mark.asyncio
    async def test_check_lock_returns_none_for_unlocked_file(self):
        """Test that check_lock returns None for unlocked files."""
        manager = FileLockManager()
        
        lock = await manager.check_lock("nonexistent.py")
        assert lock is None
    
    @pytest.mark.asyncio
    async def test_release_nonexistent_lock(self):
        """Test that releasing a non-existent lock returns False."""
        manager = FileLockManager()
        
        released = await manager.release("nonexistent.py", "subagent-1")
        assert released is False
    
    @pytest.mark.asyncio
    async def test_release_all_with_no_locks(self):
        """Test that release_all with no locks returns 0."""
        manager = FileLockManager()
        
        released_count = await manager.release_all("subagent-1")
        assert released_count == 0
    
    @pytest.mark.asyncio
    async def test_lock_expiration_during_check(self):
        """Test that expired locks are cleaned up during check operations."""
        manager = FileLockManager(default_timeout=0.3)
        
        # Acquire lock
        await manager.acquire("test.py", "subagent-1")
        
        # Wait for expiration
        await asyncio.sleep(0.4)
        
        # Check lock (should trigger cleanup)
        lock = await manager.check_lock("test.py")
        assert lock is None
        
        # Verify lock is no longer tracked
        is_locked = await manager.is_locked("test.py")
        assert is_locked is False


# ============================================================================
# Property-Based Tests
# ============================================================================

class TestFileLockManagerProperties:
    """Property-based tests for FileLockManager using Hypothesis."""
    
    @given(
        file_path=st.text(min_size=1, max_size=50, alphabet=st.characters(
            whitelist_categories=('Lu', 'Ll', 'Nd'), 
            whitelist_characters='._-/'
        )),
        subagent_ids=st.lists(
            st.text(min_size=1, max_size=20, alphabet=st.characters(
                whitelist_categories=('Lu', 'Ll', 'Nd'),
                whitelist_characters='-_'
            )),
            min_size=2,
            max_size=5,
            unique=True
        )
    )
    @settings(max_examples=100, deadline=None)
    @pytest.mark.asyncio
    @pytest.mark.property_test
    async def test_property_mutual_exclusion_on_files(self, file_path, subagent_ids):
        """
        Feature: kiro-parallel-subagents, Property 7: Mutual Exclusion on Files
        
        For any two subagents and any file, at no point in time should both 
        subagents hold a lock on the same file simultaneously.
        
        **Validates: Requirements 2.2**
        """
        manager = FileLockManager(default_timeout=10.0)
        
        # First subagent acquires the lock
        first_subagent = subagent_ids[0]
        success = await manager.acquire(file_path, first_subagent)
        assert success is True, f"First subagent {first_subagent} should acquire lock"
        
        # All other subagents attempt to acquire the same lock with timeout
        for other_subagent in subagent_ids[1:]:
            # Should fail to acquire since first subagent holds it
            success = await manager.acquire(file_path, other_subagent, timeout=0.2)
            assert success is False, \
                f"Subagent {other_subagent} should not acquire lock held by {first_subagent}"
            
            # Verify the lock is still held by the first subagent
            lock = await manager.check_lock(file_path)
            assert lock is not None
            assert lock.locked_by == first_subagent, \
                f"Lock should still be held by {first_subagent}, not {lock.locked_by}"
        
        # Release the lock
        await manager.release(file_path, first_subagent)
        
        # Now another subagent should be able to acquire it
        second_subagent = subagent_ids[1]
        success = await manager.acquire(file_path, second_subagent)
        assert success is True, \
            f"Subagent {second_subagent} should acquire lock after {first_subagent} released it"
        
        # Verify mutual exclusion still holds
        for other_subagent in [first_subagent] + subagent_ids[2:]:
            success = await manager.acquire(file_path, other_subagent, timeout=0.2)
            assert success is False, \
                f"Subagent {other_subagent} should not acquire lock held by {second_subagent}"
    
    @given(
        files=st.lists(
            st.text(min_size=1, max_size=50, alphabet=st.characters(
                whitelist_categories=('Lu', 'Ll', 'Nd'),
                whitelist_characters='._-/'
            )),
            min_size=1,
            max_size=10,
            unique=True
        ),
        subagent_id=st.text(min_size=1, max_size=20, alphabet=st.characters(
            whitelist_categories=('Lu', 'Ll', 'Nd'),
            whitelist_characters='-_'
        ))
    )
    @settings(max_examples=100, deadline=None)
    @pytest.mark.asyncio
    @pytest.mark.property_test
    async def test_property_lock_release_on_completion(self, files, subagent_id):
        """
        Feature: kiro-parallel-subagents, Property 8: Lock Release on Completion
        
        For any subagent that completes a task, after completion the subagent 
        should hold zero file locks.
        
        **Validates: Requirements 2.3**
        """
        manager = FileLockManager(default_timeout=10.0)
        
        # Subagent acquires locks on all files
        for file_path in files:
            success = await manager.acquire(file_path, subagent_id)
            assert success is True, f"Should acquire lock on {file_path}"
        
        # Verify all locks are held
        held_locks = await manager.get_locks_by_subagent(subagent_id)
        assert set(held_locks) == set(files), \
            f"Subagent should hold locks on all files: {files}"
        
        # Simulate task completion by releasing all locks
        released_count = await manager.release_all(subagent_id)
        assert released_count == len(files), \
            f"Should release {len(files)} locks, released {released_count}"
        
        # Verify subagent holds zero locks after completion
        held_locks_after = await manager.get_locks_by_subagent(subagent_id)
        assert len(held_locks_after) == 0, \
            f"Subagent should hold zero locks after completion, but holds: {held_locks_after}"
        
        # Verify all files are unlocked
        for file_path in files:
            is_locked = await manager.is_locked(file_path)
            assert is_locked is False, \
                f"File {file_path} should be unlocked after completion"
    
    @given(
        files=st.lists(
            st.text(min_size=1, max_size=50, alphabet=st.characters(
                whitelist_categories=('Lu', 'Ll', 'Nd'),
                whitelist_characters='._-/'
            )),
            min_size=1,
            max_size=10,
            unique=True
        ),
        subagent_id=st.text(min_size=1, max_size=20, alphabet=st.characters(
            whitelist_categories=('Lu', 'Ll', 'Nd'),
            whitelist_characters='-_'
        ))
    )
    @settings(max_examples=100, deadline=None)
    @pytest.mark.asyncio
    @pytest.mark.property_test
    async def test_property_individual_lock_release(self, files, subagent_id):
        """
        Property test for individual lock release.
        
        For any set of files locked by a subagent, releasing individual locks
        should correctly update the lock state and subagent tracking.
        
        **Validates: Requirements 2.3**
        """
        manager = FileLockManager(default_timeout=10.0)
        
        # Acquire all locks
        for file_path in files:
            await manager.acquire(file_path, subagent_id)
        
        # Release locks one by one
        for i, file_path in enumerate(files):
            # Release the lock
            released = await manager.release(file_path, subagent_id)
            assert released is True, f"Should successfully release {file_path}"
            
            # Verify this file is unlocked
            is_locked = await manager.is_locked(file_path)
            assert is_locked is False, f"{file_path} should be unlocked"
            
            # Verify remaining locks are still held
            remaining_files = files[i+1:]
            held_locks = await manager.get_locks_by_subagent(subagent_id)
            assert set(held_locks) == set(remaining_files), \
                f"Should hold locks on remaining files: {remaining_files}"
        
        # After releasing all, subagent should hold zero locks
        final_locks = await manager.get_locks_by_subagent(subagent_id)
        assert len(final_locks) == 0, "Should hold zero locks after releasing all"


# ============================================================================
# Additional Unit Tests for Task 2.4
# ============================================================================

class TestFileLockManagerTimeoutAndDeadlock:
    """
    Unit tests for lock timeout and deadlock detection.
    Validates: Requirements 2.4, 8.4
    """
    
    @pytest.mark.asyncio
    async def test_lock_timeout_with_multiple_waiters(self):
        """
        Test that multiple subagents waiting for the same lock all timeout correctly.
        """
        manager = FileLockManager(default_timeout=10.0)
        
        # First subagent acquires lock
        await manager.acquire("test.py", "subagent-1")
        
        # Multiple subagents try to acquire with timeout
        async def try_acquire_with_timeout(subagent_id: str) -> tuple[str, bool]:
            success = await manager.acquire("test.py", subagent_id, timeout=0.3)
            return (subagent_id, success)
        
        # Start multiple waiters
        results = await asyncio.gather(
            try_acquire_with_timeout("subagent-2"),
            try_acquire_with_timeout("subagent-3"),
            try_acquire_with_timeout("subagent-4"),
        )
        
        # All should timeout (fail to acquire)
        for subagent_id, success in results:
            assert success is False, f"{subagent_id} should timeout"
        
        # Original lock should still be held
        lock = await manager.check_lock("test.py")
        assert lock.locked_by == "subagent-1"
    
    @pytest.mark.asyncio
    async def test_lock_timeout_precision(self):
        """Test that lock timeout is reasonably precise."""
        manager = FileLockManager(default_timeout=10.0)
        
        # Acquire lock
        await manager.acquire("test.py", "subagent-1")
        
        # Try to acquire with specific timeout
        timeout_duration = 0.5
        start_time = time.time()
        success = await manager.acquire("test.py", "subagent-2", timeout=timeout_duration)
        elapsed = time.time() - start_time
        
        assert success is False
        # Should be close to timeout duration (within 0.2s tolerance)
        assert timeout_duration <= elapsed < timeout_duration + 0.3, \
            f"Timeout should be ~{timeout_duration}s, but was {elapsed}s"
    
    @pytest.mark.asyncio
    async def test_expired_lock_cleanup_allows_acquisition(self):
        """
        Test that expired locks are cleaned up and allow new acquisitions.
        Validates: Requirements 2.3 - Timeout-based lock expiration
        """
        manager = FileLockManager(default_timeout=0.4)
        
        # Subagent 1 acquires lock
        await manager.acquire("test.py", "subagent-1")
        
        # Wait for lock to expire
        await asyncio.sleep(0.5)
        
        # Subagent 2 should be able to acquire the lock (expired lock cleaned up)
        success = await manager.acquire("test.py", "subagent-2", timeout=0.5)
        assert success is True, "Should acquire lock after expiration"
        
        # Verify lock is held by subagent 2
        lock = await manager.check_lock("test.py")
        assert lock.locked_by == "subagent-2"
    
    @pytest.mark.asyncio
    async def test_deadlock_scenario_with_lock_expiration(self):
        """
        Test potential deadlock scenario where lock expiration prevents permanent deadlock.
        
        Scenario: Two subagents each hold one lock and want the other's lock.
        With lock expiration, this eventually resolves.
        """
        manager = FileLockManager(default_timeout=0.5)
        
        # Subagent 1 locks file A
        await manager.acquire("fileA.py", "subagent-1")
        
        # Subagent 2 locks file B
        await manager.acquire("fileB.py", "subagent-2")
        
        # Subagent 1 tries to acquire file B (will timeout)
        success1 = await manager.acquire("fileB.py", "subagent-1", timeout=0.2)
        assert success1 is False
        
        # Subagent 2 tries to acquire file A (will timeout)
        success2 = await manager.acquire("fileA.py", "subagent-2", timeout=0.2)
        assert success2 is False
        
        # Wait for locks to expire
        await asyncio.sleep(0.6)
        
        # Now both files should be available
        await manager.cleanup_expired_locks()
        
        assert await manager.is_locked("fileA.py") is False
        assert await manager.is_locked("fileB.py") is False
        
        # Subagent 1 can now acquire both
        success = await manager.acquire_multiple(["fileA.py", "fileB.py"], "subagent-1")
        assert success is True
    
    @pytest.mark.asyncio
    async def test_acquire_multiple_timeout_with_partial_availability(self):
        """
        Test that acquire_multiple times out correctly when some files are locked.
        Validates: Requirements 2.4
        """
        manager = FileLockManager(default_timeout=10.0)
        
        # Subagent 1 locks some files
        await manager.acquire("file1.py", "subagent-1")
        await manager.acquire("file3.py", "subagent-1")
        
        # Subagent 2 tries to acquire multiple files including locked ones
        files = ["file1.py", "file2.py", "file3.py", "file4.py"]
        
        start_time = time.time()
        success = await manager.acquire_multiple(files, "subagent-2", timeout=0.5)
        elapsed = time.time() - start_time
        
        assert success is False
        assert elapsed >= 0.5
        
        # Verify subagent 2 acquired no locks (all-or-nothing)
        locks = await manager.get_locks_by_subagent("subagent-2")
        assert len(locks) == 0
    
    @pytest.mark.asyncio
    async def test_lock_expiration_with_multiple_subagents(self):
        """
        Test that lock expiration works correctly with multiple subagents.
        """
        manager = FileLockManager(default_timeout=0.4)
        
        # Multiple subagents acquire different locks
        await manager.acquire("file1.py", "subagent-1")
        await manager.acquire("file2.py", "subagent-2")
        await manager.acquire("file3.py", "subagent-3")
        
        # Wait for all locks to expire
        await asyncio.sleep(0.5)
        
        # Clean up expired locks
        expired_count = await manager.cleanup_expired_locks()
        assert expired_count == 3
        
        # All files should be unlocked
        assert await manager.is_locked("file1.py") is False
        assert await manager.is_locked("file2.py") is False
        assert await manager.is_locked("file3.py") is False
        
        # All subagents should have zero locks
        assert len(await manager.get_locks_by_subagent("subagent-1")) == 0
        assert len(await manager.get_locks_by_subagent("subagent-2")) == 0
        assert len(await manager.get_locks_by_subagent("subagent-3")) == 0
