"""
Unit tests for TaskCoordinator.

Tests task submission, queueing, priority ordering, concurrency limits,
task assignment, and dependency resolution.
"""

import pytest
import asyncio
import time
from typing import List
from pathlib import Path

from ..models import Task, TaskType, TaskStatus, TaskResult
from ..coordination.task_coordinator import TaskCoordinator
from ..coordination.conflict_resolver import ConflictResolver


@pytest.mark.asyncio
class TestTaskCoordinator:
    """Test suite for TaskCoordinator class."""
    
    async def test_submit_task_creates_task(self):
        """Test that submitting a task creates and stores it."""
        coordinator = TaskCoordinator()
        
        task_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Test task",
            files=["test.py"],
            priority=0
        )
        
        assert task_id is not None
        assert task_id.startswith("task-")
        
        task = await coordinator.get_task_status(task_id)
        assert task is not None
        assert task.type == TaskType.IMPLEMENTATION
        assert task.description == "Test task"
        assert task.files == ["test.py"]
        assert task.priority == 0
    
    async def test_submit_task_with_dependencies(self):
        """Test that tasks with dependencies are not queued immediately."""
        coordinator = TaskCoordinator()
        
        # Submit first task (no dependencies)
        task1_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Task 1",
            files=["file1.py"]
        )
        
        # Submit second task with dependency on first
        task2_id = await coordinator.submit_task(
            task_type=TaskType.TESTING,
            description="Task 2",
            files=["test_file1.py"],
            dependencies=[task1_id]
        )
        
        task1 = await coordinator.get_task_status(task1_id)
        task2 = await coordinator.get_task_status(task2_id)
        
        # Task 1 should be queued, task 2 should be pending
        assert task1.status == TaskStatus.QUEUED
        assert task2.status == TaskStatus.PENDING
    
    async def test_priority_queue_ordering(self):
        """Test that tasks are queued in priority order."""
        coordinator = TaskCoordinator()
        
        # Submit tasks with different priorities
        low_priority_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Low priority",
            files=["low.py"],
            priority=1
        )
        
        high_priority_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="High priority",
            files=["high.py"],
            priority=10
        )
        
        medium_priority_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Medium priority",
            files=["medium.py"],
            priority=5
        )
        
        # Get queued tasks
        queued_tasks = await coordinator.get_queued_tasks()
        
        # Should be ordered by priority (descending)
        assert len(queued_tasks) == 3
        assert queued_tasks[0].id == high_priority_id
        assert queued_tasks[1].id == medium_priority_id
        assert queued_tasks[2].id == low_priority_id
    
    async def test_concurrency_limit_enforcement(self):
        """Test that concurrency limit is enforced during registration."""
        coordinator = TaskCoordinator(max_concurrent=2)
        
        # Register first subagent
        success1 = await coordinator.register_subagent("subagent-1", "implementation")
        assert success1 is True
        
        # Register second subagent
        success2 = await coordinator.register_subagent("subagent-2", "implementation")
        assert success2 is True
        
        # Try to register third subagent (should fail due to limit)
        success3 = await coordinator.register_subagent("subagent-3", "implementation")
        assert success3 is False
        
        # Verify only 2 subagents are active
        active = await coordinator.get_active_subagents()
        assert len(active) == 2
    
    async def test_set_concurrency_limit(self):
        """Test that concurrency limit can be changed."""
        coordinator = TaskCoordinator(max_concurrent=2)
        
        assert await coordinator.get_concurrency_limit() == 2
        
        await coordinator.set_concurrency_limit(5)
        
        assert await coordinator.get_concurrency_limit() == 5
    
    async def test_register_and_unregister_subagent(self):
        """Test subagent registration and unregistration."""
        coordinator = TaskCoordinator()
        
        # Register subagent
        success = await coordinator.register_subagent("subagent-1", "implementation")
        assert success is True
        
        active = await coordinator.get_active_subagents()
        assert len(active) == 1
        assert active[0].subagent_id == "subagent-1"
        assert active[0].specialization == "implementation"
        assert active[0].status == "idle"
        
        # Unregister subagent
        success = await coordinator.unregister_subagent("subagent-1")
        assert success is True
        
        active = await coordinator.get_active_subagents()
        assert len(active) == 0
    
    async def test_claim_task_by_specialization(self):
        """Test that tasks are claimed by matching specialization."""
        coordinator = TaskCoordinator()
        
        # Submit implementation task
        impl_task_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Implementation task",
            files=["impl.py"]
        )
        
        # Submit testing task
        test_task_id = await coordinator.submit_task(
            task_type=TaskType.TESTING,
            description="Testing task",
            files=["test_impl.py"]
        )
        
        # Register implementation subagent
        await coordinator.register_subagent("impl-agent", "implementation")
        
        # Claim task
        claimed_task = await coordinator.claim_task("impl-agent", "implementation")
        
        # Should claim the implementation task, not the testing task
        assert claimed_task is not None
        assert claimed_task.id == impl_task_id
        assert claimed_task.status == TaskStatus.IN_PROGRESS
        assert claimed_task.assigned_to == "impl-agent"
    
    async def test_claim_task_returns_none_when_no_compatible_tasks(self):
        """Test that claim_task returns None when no compatible tasks exist."""
        coordinator = TaskCoordinator()
        
        # Submit implementation task
        await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Implementation task",
            files=["impl.py"]
        )
        
        # Register testing subagent
        await coordinator.register_subagent("test-agent", "testing")
        
        # Try to claim task (no testing tasks available)
        claimed_task = await coordinator.claim_task("test-agent", "testing")
        
        assert claimed_task is None
    
    async def test_complete_task_updates_status(self):
        """Test that completing a task updates its status correctly."""
        coordinator = TaskCoordinator()
        
        # Submit and claim task
        task_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Test task",
            files=["test.py"]
        )
        
        await coordinator.register_subagent("subagent-1", "implementation")
        claimed_task = await coordinator.claim_task("subagent-1", "implementation")
        
        assert claimed_task is not None
        
        # Complete task
        result = TaskResult(
            task_id=task_id,
            status=TaskStatus.COMPLETED,
            files_modified=["test.py"],
            duration=10.0
        )
        
        success = await coordinator.complete_task(task_id, result)
        assert success is True
        
        # Verify task status
        task = await coordinator.get_task_status(task_id)
        assert task.status == TaskStatus.COMPLETED
        assert task.completed_at is not None
        
        # Verify subagent is idle
        active = await coordinator.get_active_subagents()
        assert active[0].status == "idle"
        assert active[0].current_task is None
        assert active[0].tasks_completed == 1
    
    async def test_fail_task_with_retry(self):
        """Test that failing a task queues it for retry or auto-assigns next task."""
        coordinator = TaskCoordinator()
        
        # Submit and claim task
        task_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Test task",
            files=["test.py"]
        )
        
        await coordinator.register_subagent("subagent-1", "implementation")
        claimed_task = await coordinator.claim_task("subagent-1", "implementation")
        
        assert claimed_task is not None
        
        # Fail task
        success = await coordinator.fail_task(task_id, "Test error")
        assert success is True
        
        # Verify task is marked for retry
        task = await coordinator.get_task_status(task_id)
        # With automatic progression, the failed task may be immediately re-assigned
        # to the same subagent if no other tasks are available
        assert task.status in [TaskStatus.QUEUED, TaskStatus.IN_PROGRESS]
        assert task.retry_count == 1
        assert task.error_message == "Test error"
        
        # Verify subagent status updated
        active = await coordinator.get_active_subagents()
        assert active[0].tasks_failed == 1
    
    async def test_fail_task_escalation_after_three_failures(self):
        """Test that tasks are not retried after 3 failures."""
        coordinator = TaskCoordinator()
        
        # Submit the test task
        task_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Test task",
            files=["test.py"]
        )
        
        await coordinator.register_subagent("subagent-1", "implementation")
        
        # Claim the task initially
        claimed_task = await coordinator.claim_task("subagent-1", "implementation")
        assert claimed_task is not None
        assert claimed_task.id == task_id
        
        # Fail task 3 times
        # With automatic progression, after each failure the task is re-queued
        # and immediately re-assigned to the same subagent
        for i in range(3):
            await coordinator.fail_task(task_id, f"Error {i+1}")
            
            # After failure, check task status
            task = await coordinator.get_task_status(task_id)
            
            if i < 2:
                # First two failures: task should be re-queued and re-assigned
                assert task.status == TaskStatus.IN_PROGRESS
                assert task.retry_count == i + 1
            else:
                # Third failure: task should be marked as failed (no more retries)
                assert task.status == TaskStatus.FAILED
                assert task.retry_count == 3
        
        # Verify task is not in queue
        queued_tasks = await coordinator.get_queued_tasks()
        assert task_id not in [t.id for t in queued_tasks]
        
        # Verify subagent is idle (no more tasks to assign)
        subagent_info = (await coordinator.get_active_subagents())[0]
        assert subagent_info.status == "idle"
    
    async def test_dependency_resolution(self):
        """Test that dependent tasks are queued when dependencies complete."""
        coordinator = TaskCoordinator()
        
        # Submit task 1
        task1_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Task 1",
            files=["file1.py"]
        )
        
        # Submit task 2 with dependency on task 1
        task2_id = await coordinator.submit_task(
            task_type=TaskType.TESTING,
            description="Task 2",
            files=["test_file1.py"],
            dependencies=[task1_id]
        )
        
        # Task 2 should be pending
        task2 = await coordinator.get_task_status(task2_id)
        assert task2.status == TaskStatus.PENDING
        
        # Complete task 1
        await coordinator.register_subagent("subagent-1", "implementation")
        claimed_task = await coordinator.claim_task("subagent-1", "implementation")
        assert claimed_task.id == task1_id
        
        result = TaskResult(
            task_id=task1_id,
            status=TaskStatus.COMPLETED,
            files_modified=["file1.py"],
            duration=10.0
        )
        await coordinator.complete_task(task1_id, result)
        
        # Task 2 should now be queued
        task2 = await coordinator.get_task_status(task2_id)
        assert task2.status == TaskStatus.QUEUED
    
    async def test_cancel_pending_task(self):
        """Test that pending tasks can be cancelled."""
        coordinator = TaskCoordinator()
        
        # Submit task with dependency (will be pending)
        task1_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Task 1",
            files=["file1.py"]
        )
        
        task2_id = await coordinator.submit_task(
            task_type=TaskType.TESTING,
            description="Task 2",
            files=["test_file1.py"],
            dependencies=[task1_id]
        )
        
        # Cancel task 2
        success = await coordinator.cancel_task(task2_id)
        assert success is True
        
        # Verify task is cancelled
        task2 = await coordinator.get_task_status(task2_id)
        assert task2.status == TaskStatus.CANCELLED
    
    async def test_cancel_queued_task(self):
        """Test that queued tasks can be cancelled."""
        coordinator = TaskCoordinator()
        
        # Submit task
        task_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Test task",
            files=["test.py"]
        )
        
        # Verify task is queued
        task = await coordinator.get_task_status(task_id)
        assert task.status == TaskStatus.QUEUED
        
        # Cancel task
        success = await coordinator.cancel_task(task_id)
        assert success is True
        
        # Verify task is cancelled
        task = await coordinator.get_task_status(task_id)
        assert task.status == TaskStatus.CANCELLED
    
    async def test_cannot_cancel_in_progress_task(self):
        """Test that in-progress tasks cannot be cancelled."""
        coordinator = TaskCoordinator()
        
        # Submit and claim task
        task_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Test task",
            files=["test.py"]
        )
        
        await coordinator.register_subagent("subagent-1", "implementation")
        await coordinator.claim_task("subagent-1", "implementation")
        
        # Try to cancel task
        success = await coordinator.cancel_task(task_id)
        assert success is False
        
        # Verify task is still in progress
        task = await coordinator.get_task_status(task_id)
        assert task.status == TaskStatus.IN_PROGRESS
    
    async def test_get_task_count(self):
        """Test that task counts are accurate."""
        coordinator = TaskCoordinator()
        
        # Submit various tasks
        task1_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Task 1",
            files=["file1.py"]
        )
        
        task2_id = await coordinator.submit_task(
            task_type=TaskType.TESTING,
            description="Task 2",
            files=["test_file1.py"],
            dependencies=[task1_id]  # Will be pending
        )
        
        task3_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Task 3",
            files=["file3.py"]
        )
        
        # Claim one task
        await coordinator.register_subagent("subagent-1", "implementation")
        await coordinator.claim_task("subagent-1", "implementation")
        
        # Get counts
        counts = await coordinator.get_task_count()
        
        assert counts["pending"] == 1  # task2
        assert counts["queued"] == 1   # task3
        assert counts["in_progress"] == 1  # task1
        assert counts["completed"] == 0
        assert counts["failed"] == 0
        assert counts["cancelled"] == 0
    
    async def test_unregister_subagent_with_in_progress_task(self):
        """Test that unregistering a subagent with a task in progress fails the task."""
        coordinator = TaskCoordinator()
        
        # Submit and claim task
        task_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Test task",
            files=["test.py"]
        )
        
        await coordinator.register_subagent("subagent-1", "implementation")
        claimed_task = await coordinator.claim_task("subagent-1", "implementation")
        
        assert claimed_task is not None
        
        # Unregister subagent
        success = await coordinator.unregister_subagent("subagent-1")
        assert success is True
        
        # Verify task is queued for retry
        task = await coordinator.get_task_status(task_id)
        assert task.status == TaskStatus.QUEUED
        assert task.retry_count == 1
        assert "unregistered" in task.error_message.lower()
    
    async def test_file_conflict_prevents_task_claim(self):
        """Test that file conflicts prevent task claiming."""
        coordinator = TaskCoordinator()
        
        # Submit two tasks that modify the same file
        task1_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Task 1",
            files=["shared.py"]
        )
        
        task2_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Task 2",
            files=["shared.py"]
        )
        
        # Register two subagents
        await coordinator.register_subagent("subagent-1", "implementation")
        await coordinator.register_subagent("subagent-2", "implementation")
        
        # First subagent claims task 1
        claimed1 = await coordinator.claim_task("subagent-1", "implementation")
        assert claimed1 is not None
        assert claimed1.id == task1_id
        
        # Second subagent tries to claim task 2 (should fail due to file conflict)
        claimed2 = await coordinator.claim_task("subagent-2", "implementation")
        assert claimed2 is None
        
        # Complete task 1
        result = TaskResult(
            task_id=task1_id,
            status=TaskStatus.COMPLETED,
            files_modified=["shared.py"],
            duration=10.0
        )
        await coordinator.complete_task(task1_id, result)
        
        # With automatic progression, subagent-1 should have been assigned task 2
        # Verify task 2 is now in progress
        task2 = await coordinator.get_task_status(task2_id)
        assert task2.status == TaskStatus.IN_PROGRESS
        # It should be assigned to subagent-1 (automatic progression after completion)
        assert task2.assigned_to == "subagent-1"
    
    async def test_has_pending_tasks(self):
        """Test has_pending_tasks method."""
        coordinator = TaskCoordinator()
        
        # Initially no pending tasks
        assert await coordinator.has_pending_tasks() is False
        
        # Submit task
        task_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Test task",
            files=["test.py"]
        )
        
        # Now has pending tasks
        assert await coordinator.has_pending_tasks() is True
        
        # Claim and complete task
        await coordinator.register_subagent("subagent-1", "implementation")
        claimed_task = await coordinator.claim_task("subagent-1", "implementation")
        
        result = TaskResult(
            task_id=task_id,
            status=TaskStatus.COMPLETED,
            files_modified=["test.py"],
            duration=10.0
        )
        await coordinator.complete_task(task_id, result)
        
        # After completing an implementation task, an automatic testing task is created
        # So it SHOULD still have pending tasks
        assert await coordinator.has_pending_tasks() is True
        
        # Claim and complete the testing task
        await coordinator.register_subagent("test-agent", "testing")
        claimed_test = await coordinator.claim_task("test-agent", "testing")
        
        result_test = TaskResult(
            task_id=claimed_test.id,
            status=TaskStatus.COMPLETED,
            files_modified=["tests/test_test.py"],
            duration=5.0
        )
        await coordinator.complete_task(claimed_test.id, result_test)
        
        # Now no more pending tasks
        assert await coordinator.has_pending_tasks() is False
    
    async def test_automatic_task_progression_after_completion(self):
        """Test that completing a task automatically assigns the next compatible task."""
        coordinator = TaskCoordinator()
        
        # Submit multiple implementation tasks
        task1_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Task 1",
            files=["file1.py"]
        )
        
        task2_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Task 2",
            files=["file2.py"]
        )
        
        task3_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Task 3",
            files=["file3.py"]
        )
        
        # Register subagent
        await coordinator.register_subagent("subagent-1", "implementation")
        
        # Claim first task
        claimed_task = await coordinator.claim_task("subagent-1", "implementation")
        assert claimed_task.id == task1_id
        
        # Complete first task
        result = TaskResult(
            task_id=task1_id,
            status=TaskStatus.COMPLETED,
            files_modified=["file1.py"],
            duration=10.0
        )
        await coordinator.complete_task(task1_id, result)
        
        # Verify subagent was automatically assigned task 2
        subagent_info = (await coordinator.get_active_subagents())[0]
        assert subagent_info.status == "working"
        assert subagent_info.current_task == task2_id
        
        # Verify task 2 is in progress
        task2 = await coordinator.get_task_status(task2_id)
        assert task2.status == TaskStatus.IN_PROGRESS
        assert task2.assigned_to == "subagent-1"
    
    async def test_automatic_task_progression_after_failure(self):
        """Test that failing a task automatically assigns the next compatible task."""
        coordinator = TaskCoordinator()
        
        # Submit multiple implementation tasks
        task1_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Task 1",
            files=["file1.py"]
        )
        
        task2_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Task 2",
            files=["file2.py"]
        )
        
        # Register subagent
        await coordinator.register_subagent("subagent-1", "implementation")
        
        # Claim first task
        claimed_task = await coordinator.claim_task("subagent-1", "implementation")
        assert claimed_task.id == task1_id
        
        # Fail first task
        await coordinator.fail_task(task1_id, "Test error")
        
        # Verify subagent was automatically assigned a task
        # It could be task2 OR the failed task1 (queued for retry)
        subagent_info = (await coordinator.get_active_subagents())[0]
        assert subagent_info.status == "working"
        assert subagent_info.current_task in [task1_id, task2_id]
        
        # Verify the assigned task is in progress
        assigned_task = await coordinator.get_task_status(subagent_info.current_task)
        assert assigned_task.status == TaskStatus.IN_PROGRESS
        assert assigned_task.assigned_to == "subagent-1"
    
    async def test_automatic_task_progression_respects_specialization(self):
        """Test that automatic progression only assigns compatible tasks."""
        coordinator = TaskCoordinator()
        
        # Submit implementation task and testing task
        impl_task_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Implementation task",
            files=["impl.py"]
        )
        
        test_task_id = await coordinator.submit_task(
            task_type=TaskType.TESTING,
            description="Testing task",
            files=["test_impl.py"]
        )
        
        # Register implementation subagent
        await coordinator.register_subagent("impl-agent", "implementation")
        
        # Claim and complete implementation task
        claimed_task = await coordinator.claim_task("impl-agent", "implementation")
        assert claimed_task.id == impl_task_id
        
        result = TaskResult(
            task_id=impl_task_id,
            status=TaskStatus.COMPLETED,
            files_modified=["impl.py"],
            duration=10.0
        )
        await coordinator.complete_task(impl_task_id, result)
        
        # Verify subagent is idle (no compatible tasks available)
        subagent_info = (await coordinator.get_active_subagents())[0]
        assert subagent_info.status == "idle"
        assert subagent_info.current_task is None
        
        # Verify testing task is still queued
        test_task = await coordinator.get_task_status(test_task_id)
        assert test_task.status == TaskStatus.QUEUED
    
    async def test_automatic_task_progression_respects_file_conflicts(self):
        """Test that automatic progression respects file locks."""
        coordinator = TaskCoordinator()
        
        # Submit tasks that modify the same file
        task1_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Task 1",
            files=["shared.py"]
        )
        
        task2_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Task 2",
            files=["shared.py"]
        )
        
        task3_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Task 3",
            files=["other.py"]
        )
        
        # Register two subagents
        await coordinator.register_subagent("subagent-1", "implementation")
        await coordinator.register_subagent("subagent-2", "implementation")
        
        # Subagent 1 claims task 1
        claimed1 = await coordinator.claim_task("subagent-1", "implementation")
        assert claimed1.id == task1_id
        
        # Subagent 2 claims task 3 (task 2 has file conflict)
        claimed2 = await coordinator.claim_task("subagent-2", "implementation")
        assert claimed2.id == task3_id
        
        # Complete task 1
        result = TaskResult(
            task_id=task1_id,
            status=TaskStatus.COMPLETED,
            files_modified=["shared.py"],
            duration=10.0
        )
        await coordinator.complete_task(task1_id, result)
        
        # Verify subagent 1 was automatically assigned task 2 (no more conflicts)
        subagent_info = (await coordinator.get_active_subagents())[0]
        assert subagent_info.status == "working"
        assert subagent_info.current_task == task2_id
    
    async def test_automatic_task_progression_with_no_available_tasks(self):
        """Test that subagent becomes idle when no compatible tasks are available."""
        coordinator = TaskCoordinator()
        
        # Submit single task
        task_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Only task",
            files=["file.py"]
        )
        
        # Register subagent
        await coordinator.register_subagent("subagent-1", "implementation")
        
        # Claim and complete task
        claimed_task = await coordinator.claim_task("subagent-1", "implementation")
        assert claimed_task.id == task_id
        
        result = TaskResult(
            task_id=task_id,
            status=TaskStatus.COMPLETED,
            files_modified=["file.py"],
            duration=10.0
        )
        await coordinator.complete_task(task_id, result)
        
        # Verify subagent is idle (no more tasks)
        subagent_info = (await coordinator.get_active_subagents())[0]
        assert subagent_info.status == "idle"
        assert subagent_info.current_task is None
    
    async def test_automatic_task_progression_with_priority(self):
        """Test that automatic progression respects task priority."""
        coordinator = TaskCoordinator()
        
        # Submit tasks with different priorities
        task1_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Task 1",
            files=["file1.py"],
            priority=1
        )
        
        task2_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Task 2 (high priority)",
            files=["file2.py"],
            priority=10
        )
        
        task3_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Task 3",
            files=["file3.py"],
            priority=5
        )
        
        # Register subagent
        await coordinator.register_subagent("subagent-1", "implementation")
        
        # Claim and complete task 1
        claimed_task = await coordinator.claim_task("subagent-1", "implementation")
        # Should claim task 2 (highest priority)
        assert claimed_task.id == task2_id
        
        result = TaskResult(
            task_id=task2_id,
            status=TaskStatus.COMPLETED,
            files_modified=["file2.py"],
            duration=10.0
        )
        await coordinator.complete_task(task2_id, result)
        
        # Should automatically assign task 3 (next highest priority)
        subagent_info = (await coordinator.get_active_subagents())[0]
        assert subagent_info.current_task == task3_id


if __name__ == "__main__":
    pytest.main([__file__, "-v"])


# ============================================================================
# Property-Based Tests
# ============================================================================

from hypothesis import given, strategies as st, assume, settings
import random


# Custom strategies for generating test data
def task_type_strategy():
    """Strategy for generating TaskType values."""
    return st.sampled_from([
        TaskType.IMPLEMENTATION,
        TaskType.TESTING,
        TaskType.DOCUMENTATION,
        TaskType.REFACTORING
    ])


def task_strategy(with_dependencies=False):
    """Strategy for generating task submission parameters."""
    return st.builds(
        lambda ttype, desc, files, deps, prio: {
            'task_type': ttype,
            'description': desc,
            'files': files,
            'dependencies': deps if with_dependencies else [],
            'priority': prio
        },
        task_type_strategy(),
        st.text(min_size=10, max_size=100),
        st.lists(st.text(min_size=5, max_size=30, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'), whitelist_characters='._-/')), min_size=1, max_size=5),
        st.lists(st.text(min_size=5, max_size=20), min_size=0, max_size=3) if with_dependencies else st.just([]),
        st.integers(min_value=0, max_value=10)
    )


@pytest.mark.asyncio
@pytest.mark.property_test
class TestTaskCoordinatorProperties:
    """Property-based tests for TaskCoordinator."""
    
    @given(
        tasks=st.lists(task_strategy(), min_size=1, max_size=20),
        max_concurrent=st.integers(min_value=1, max_value=10)
    )
    @settings(max_examples=100, deadline=None)
    async def test_property_1_concurrency_limit_invariant(self, tasks, max_concurrent):
        """
        Feature: kiro-parallel-subagents, Property 1: Concurrency Limit Invariant
        
        For any sequence of task submissions and completions, the number of
        concurrently active subagents should never exceed the configured maximum.
        
        **Validates: Requirements 1.5, 9.1**
        """
        coordinator = TaskCoordinator(max_concurrent=max_concurrent)
        
        # Submit all tasks
        task_ids = []
        for task_data in tasks:
            task_id = await coordinator.submit_task(**task_data)
            task_ids.append(task_id)
        
        # Register subagents up to the limit and verify we can't exceed it
        registered_subagents = []
        for i in range(max_concurrent + 5):  # Try to register more than the limit
            subagent_id = f"subagent-{i}"
            specialization = random.choice(["implementation", "testing", "documentation", "refactoring"])
            success = await coordinator.register_subagent(subagent_id, specialization)
            
            if success:
                registered_subagents.append(subagent_id)
            
            # Check invariant: never exceed max_concurrent
            active = await coordinator.get_active_subagents()
            assert len(active) <= max_concurrent, \
                f"Concurrency limit violated: {len(active)} > {max_concurrent}"
        
        # Verify exactly max_concurrent subagents were registered
        assert len(registered_subagents) == max_concurrent
        
        # Simulate task execution with random completions
        completed_count = 0
        max_iterations = len(task_ids) * 2  # Prevent infinite loops
        iteration = 0
        
        while await coordinator.has_pending_tasks() and iteration < max_iterations:
            iteration += 1
            
            # Check invariant before any operation
            active = await coordinator.get_active_subagents()
            assert len(active) <= max_concurrent, \
                f"Concurrency limit violated during execution: {len(active)} > {max_concurrent}"
            
            # Have each subagent try to claim a task
            for subagent_id in registered_subagents:
                subagent_info = None
                for info in active:
                    if info.subagent_id == subagent_id:
                        subagent_info = info
                        break
                
                if not subagent_info:
                    continue
                
                # If subagent is idle, try to claim a task
                if subagent_info.status == "idle":
                    claimed_task = await coordinator.claim_task(
                        subagent_id,
                        subagent_info.specialization
                    )
                    
                    # Check invariant after claiming
                    active = await coordinator.get_active_subagents()
                    assert len(active) <= max_concurrent, \
                        f"Concurrency limit violated after claim: {len(active)} > {max_concurrent}"
            
            # Randomly complete some tasks
            in_progress = await coordinator.get_in_progress_tasks()
            if in_progress and random.random() < 0.5:
                task_to_complete = random.choice(in_progress)
                result = TaskResult(
                    task_id=task_to_complete.id,
                    status=TaskStatus.COMPLETED,
                    files_modified=task_to_complete.files,
                    duration=random.uniform(1.0, 10.0)
                )
                await coordinator.complete_task(task_to_complete.id, result)
                completed_count += 1
                
                # Check invariant after completion
                active = await coordinator.get_active_subagents()
                assert len(active) <= max_concurrent, \
                    f"Concurrency limit violated after completion: {len(active)} > {max_concurrent}"
        
        # Final invariant check
        active = await coordinator.get_active_subagents()
        assert len(active) <= max_concurrent, \
            f"Concurrency limit violated at end: {len(active)} > {max_concurrent}"
    
    @given(
        tasks=st.lists(
            st.builds(
                lambda ttype, desc, files, prio: {
                    'task_type': ttype,
                    'description': desc,
                    'files': files,
                    'priority': prio
                },
                task_type_strategy(),
                st.text(min_size=10, max_size=100),
                st.lists(st.text(min_size=5, max_size=30), min_size=1, max_size=5),
                st.integers(min_value=0, max_value=10)
            ),
            min_size=1,
            max_size=15
        )
    )
    @settings(max_examples=100, deadline=None)
    async def test_property_2_task_assignment_specialization(self, tasks):
        """
        Feature: kiro-parallel-subagents, Property 2: Task Assignment Specialization
        
        For any task in the queue and any available subagent, when the Task_Coordinator
        assigns the task, the subagent's specialization should match the task type.
        
        **Validates: Requirements 1.1, 3.2**
        """
        coordinator = TaskCoordinator(max_concurrent=5)
        
        # Submit all tasks
        task_ids = []
        for task_data in tasks:
            task_id = await coordinator.submit_task(**task_data)
            task_ids.append(task_id)
        
        # Register subagents with different specializations
        specializations = ["implementation", "testing", "documentation", "refactoring"]
        for spec in specializations:
            await coordinator.register_subagent(f"{spec}-agent", spec)
        
        # Claim tasks and verify specialization matching
        claimed_tasks = []
        for spec in specializations:
            subagent_id = f"{spec}-agent"
            claimed_task = await coordinator.claim_task(subagent_id, spec)
            
            if claimed_task:
                claimed_tasks.append((claimed_task, spec))
                
                # Verify specialization matches task type
                assert claimed_task.type.value == spec, \
                    f"Task type {claimed_task.type.value} doesn't match specialization {spec}"
                
                # Verify task is assigned to the correct subagent
                assert claimed_task.assigned_to == subagent_id, \
                    f"Task assigned to {claimed_task.assigned_to}, expected {subagent_id}"
                
                # Verify task status is IN_PROGRESS
                assert claimed_task.status == TaskStatus.IN_PROGRESS, \
                    f"Task status is {claimed_task.status}, expected IN_PROGRESS"
        
        # Verify all claimed tasks have correct specialization
        for task, spec in claimed_tasks:
            assert task.type.value == spec, \
                f"Claimed task type {task.type.value} doesn't match specialization {spec}"
    
    @given(
        num_tasks=st.integers(min_value=3, max_value=10),
        seed=st.integers(min_value=0, max_value=1000000)
    )
    @settings(max_examples=100, deadline=None)
    async def test_property_4_dependency_ordering(self, num_tasks, seed):
        """
        Feature: kiro-parallel-subagents, Property 4: Dependency Ordering
        
        For any task with dependencies, the task should not be assigned to any
        subagent until all prerequisite tasks have completed successfully.
        
        **Validates: Requirements 1.3, 8.2**
        """
        random.seed(seed)
        coordinator = TaskCoordinator(max_concurrent=5)
        
        # Create a chain of dependent tasks: task0 -> task1 -> task2 -> ...
        task_ids = []
        for i in range(num_tasks):
            dependencies = [task_ids[i-1]] if i > 0 else []
            task_id = await coordinator.submit_task(
                task_type=TaskType.IMPLEMENTATION,
                description=f"Task {i}",
                files=[f"file{i}.py"],
                dependencies=dependencies,
                priority=0
            )
            task_ids.append(task_id)
        
        # Verify all tasks except the first are pending (dependencies not satisfied)
        for i in range(1, num_tasks):
            task = await coordinator.get_task_status(task_ids[i])
            assert task.status == TaskStatus.PENDING, \
                f"Task {i} should be PENDING initially (dependency not satisfied), but is {task.status}"
        
        # Register a subagent
        await coordinator.register_subagent("impl-agent", "implementation")
        
        # Process tasks in order
        for i, task_id in enumerate(task_ids):
            # Get the current task status
            current_task = await coordinator.get_task_status(task_id)
            
            # If task is not already in progress (from automatic progression), claim it
            if current_task.status != TaskStatus.IN_PROGRESS:
                claimed_task = await coordinator.claim_task("impl-agent", "implementation")
                assert claimed_task is not None, f"Failed to claim task {i}"
                assert claimed_task.id == task_id, \
                    f"Claimed wrong task: got {claimed_task.id}, expected {task_id}"
            
            # Verify all subsequent tasks are still pending (dependencies not satisfied)
            for j in range(i + 1, num_tasks):
                future_task = await coordinator.get_task_status(task_ids[j])
                assert future_task.status == TaskStatus.PENDING, \
                    f"Task {j} should be PENDING (dependency not satisfied), but is {future_task.status}"
            
            # Complete the current task
            result = TaskResult(
                task_id=task_id,
                status=TaskStatus.COMPLETED,
                files_modified=[f"file{i}.py"],
                duration=1.0
            )
            await coordinator.complete_task(task_id, result)
            
            # Verify the task is completed
            completed_task = await coordinator.get_task_status(task_id)
            assert completed_task.status == TaskStatus.COMPLETED
            
            # If there's a next task, verify it's now queued or in progress (automatic progression)
            if i + 1 < num_tasks:
                next_task = await coordinator.get_task_status(task_ids[i + 1])
                assert next_task.status in [TaskStatus.QUEUED, TaskStatus.IN_PROGRESS], \
                    f"Next task should be QUEUED or IN_PROGRESS after dependency satisfied, but is {next_task.status}"
    
    @given(
        priorities=st.lists(st.integers(min_value=0, max_value=100), min_size=5, max_size=15)
    )
    @settings(max_examples=100, deadline=None)
    async def test_property_5_priority_queue_ordering(self, priorities):
        """
        Feature: kiro-parallel-subagents, Property 5: Priority Queue Ordering
        
        For any state where all subagents are busy, incoming tasks should be
        queued in descending priority order (higher priority tasks first).
        
        **Validates: Requirements 1.4**
        """
        # Use max_concurrent=1 to ensure all tasks after the first are queued
        coordinator = TaskCoordinator(max_concurrent=1)
        
        # Submit tasks with the given priorities
        task_ids = []
        for i, priority in enumerate(priorities):
            task_id = await coordinator.submit_task(
                task_type=TaskType.IMPLEMENTATION,
                description=f"Task with priority {priority}",
                files=[f"file{i}.py"],
                priority=priority
            )
            task_ids.append((task_id, priority))
        
        # Register one subagent and have it claim the first task
        await coordinator.register_subagent("impl-agent", "implementation")
        first_task = await coordinator.claim_task("impl-agent", "implementation")
        
        assert first_task is not None, "Failed to claim first task"
        
        # Now all remaining tasks should be queued
        # Get queued tasks and verify they're in priority order
        queued_tasks = await coordinator.get_queued_tasks()
        
        # Verify tasks are ordered by priority (descending)
        for i in range(len(queued_tasks) - 1):
            current_priority = queued_tasks[i].priority
            next_priority = queued_tasks[i + 1].priority
            
            # Higher priority should come first
            # If priorities are equal, earlier creation time should come first
            assert current_priority >= next_priority, \
                f"Priority ordering violated: task at index {i} has priority {current_priority}, " \
                f"but task at index {i+1} has priority {next_priority}"
        
        # Verify the highest priority task (excluding the claimed one) is at the front
        if queued_tasks:
            remaining_priorities = [p for tid, p in task_ids if tid != first_task.id]
            if remaining_priorities:
                max_remaining_priority = max(remaining_priorities)
                assert queued_tasks[0].priority == max_remaining_priority, \
                    f"Highest priority task not at front: got {queued_tasks[0].priority}, " \
                    f"expected {max_remaining_priority}"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-k", "property"])


# ============================================================================
# Tests for Automatic Testing Task Creation (Requirement 6.3)
# ============================================================================

@pytest.mark.asyncio
class TestAutomaticTestingTaskCreation:
    """Test suite for automatic testing task creation after implementation tasks."""
    
    async def test_implementation_task_creates_testing_task(self):
        """Test that completing an implementation task automatically creates a testing task."""
        coordinator = TaskCoordinator()
        
        # Submit implementation task
        impl_task_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Add user authentication endpoint",
            files=["core/services/auth_service.py"],
            priority=5
        )
        
        # Register and claim the implementation task
        await coordinator.register_subagent("impl-agent", "implementation")
        claimed_task = await coordinator.claim_task("impl-agent", "implementation")
        assert claimed_task is not None
        assert claimed_task.id == impl_task_id
        
        # Complete the implementation task
        result = TaskResult(
            task_id=impl_task_id,
            status=TaskStatus.COMPLETED,
            files_modified=["core/services/auth_service.py"],
            duration=30.0
        )
        await coordinator.complete_task(impl_task_id, result)
        
        # Verify a testing task was automatically created
        all_tasks = list(coordinator._tasks.values())
        testing_tasks = [t for t in all_tasks if t.type == TaskType.TESTING]
        
        assert len(testing_tasks) == 1, "Expected exactly one testing task to be created"
        
        testing_task = testing_tasks[0]
        assert testing_task.type == TaskType.TESTING
        assert impl_task_id in testing_task.dependencies
        assert "tests/test_auth_service.py" in testing_task.files
        assert testing_task.priority == 5  # Same priority as implementation task
        assert "authentication" in testing_task.description.lower()
    
    async def test_testing_task_has_correct_dependencies(self):
        """Test that the automatically created testing task depends on the implementation task."""
        coordinator = TaskCoordinator()
        
        # Submit and complete implementation task
        impl_task_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Implement feature X",
            files=["feature_x.py"]
        )
        
        await coordinator.register_subagent("impl-agent", "implementation")
        claimed_task = await coordinator.claim_task("impl-agent", "implementation")
        
        result = TaskResult(
            task_id=impl_task_id,
            status=TaskStatus.COMPLETED,
            files_modified=["feature_x.py"],
            duration=20.0
        )
        await coordinator.complete_task(impl_task_id, result)
        
        # Get the testing task
        testing_tasks = [t for t in coordinator._tasks.values() if t.type == TaskType.TESTING]
        assert len(testing_tasks) == 1
        
        testing_task = testing_tasks[0]
        
        # Verify dependency
        assert impl_task_id in testing_task.dependencies
        
        # Verify the testing task is queued (dependency already satisfied)
        assert testing_task.status == TaskStatus.QUEUED
    
    async def test_testing_task_file_paths_for_core_files(self):
        """Test that testing tasks for core files use tests/ directory."""
        coordinator = TaskCoordinator()
        
        impl_task_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Add memory client",
            files=["core/lib/memory_client.py"]
        )
        
        await coordinator.register_subagent("impl-agent", "implementation")
        claimed_task = await coordinator.claim_task("impl-agent", "implementation")
        
        result = TaskResult(
            task_id=impl_task_id,
            status=TaskStatus.COMPLETED,
            files_modified=["core/lib/memory_client.py"],
            duration=25.0
        )
        await coordinator.complete_task(impl_task_id, result)
        
        # Get the testing task
        testing_tasks = [t for t in coordinator._tasks.values() if t.type == TaskType.TESTING]
        assert len(testing_tasks) == 1
        
        testing_task = testing_tasks[0]
        
        # Verify test file path
        assert "tests/test_memory_client.py" in testing_task.files
    
    async def test_testing_task_file_paths_for_subagent_files(self):
        """Test that testing tasks for subagent files use local tests/ directory."""
        coordinator = TaskCoordinator()
        
        impl_task_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Add new coordinator feature",
            files=["subagents/coordination/task_coordinator.py"]
        )
        
        await coordinator.register_subagent("impl-agent", "implementation")
        claimed_task = await coordinator.claim_task("impl-agent", "implementation")
        
        result = TaskResult(
            task_id=impl_task_id,
            status=TaskStatus.COMPLETED,
            files_modified=["subagents/coordination/task_coordinator.py"],
            duration=40.0
        )
        await coordinator.complete_task(impl_task_id, result)
        
        # Get the testing task
        testing_tasks = [t for t in coordinator._tasks.values() if t.type == TaskType.TESTING]
        assert len(testing_tasks) == 1
        
        testing_task = testing_tasks[0]
        
        # Verify test file path (now using local tests/ subdirectory)
        # Use as_posix() to normalize separators for comparison
        normalized_files = [Path(f).as_posix() for f in testing_task.files]
        assert "subagents/coordination/tests/test_task_coordinator.py" in normalized_files
    
    async def test_testing_task_for_multiple_files(self):
        """Test that testing tasks are created for multiple implementation files."""
        coordinator = TaskCoordinator()
        
        impl_task_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Add authentication system",
            files=[
                "core/services/auth_service.py",
                "core/lib/auth_utils.py"
            ]
        )
        
        await coordinator.register_subagent("impl-agent", "implementation")
        claimed_task = await coordinator.claim_task("impl-agent", "implementation")
        
        result = TaskResult(
            task_id=impl_task_id,
            status=TaskStatus.COMPLETED,
            files_modified=[
                "core/services/auth_service.py",
                "core/lib/auth_utils.py"
            ],
            duration=50.0
        )
        await coordinator.complete_task(impl_task_id, result)
        
        # Get the testing task
        testing_tasks = [t for t in coordinator._tasks.values() if t.type == TaskType.TESTING]
        assert len(testing_tasks) == 1
        
        testing_task = testing_tasks[0]
        
        # Verify both test files are included
        assert "tests/test_auth_service.py" in testing_task.files
        assert "tests/test_auth_utils.py" in testing_task.files
    
    async def test_no_testing_task_for_non_python_files(self):
        """Test that no testing task is created if no Python files were modified."""
        coordinator = TaskCoordinator()
        
        impl_task_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Update documentation",
            files=["README.md", "docs/guide.md"]
        )
        
        await coordinator.register_subagent("impl-agent", "implementation")
        claimed_task = await coordinator.claim_task("impl-agent", "implementation")
        
        result = TaskResult(
            task_id=impl_task_id,
            status=TaskStatus.COMPLETED,
            files_modified=["README.md", "docs/guide.md"],
            duration=15.0
        )
        await coordinator.complete_task(impl_task_id, result)
        
        # Verify no testing task was created
        testing_tasks = [t for t in coordinator._tasks.values() if t.type == TaskType.TESTING]
        assert len(testing_tasks) == 0
    
    async def test_testing_task_not_created_for_non_implementation_tasks(self):
        """Test that testing tasks are only created for implementation tasks."""
        coordinator = TaskCoordinator()
        
        # Test with documentation task
        doc_task_id = await coordinator.submit_task(
            task_type=TaskType.DOCUMENTATION,
            description="Document API",
            files=["api_docs.py"]
        )
        
        await coordinator.register_subagent("doc-agent", "documentation")
        claimed_task = await coordinator.claim_task("doc-agent", "documentation")
        
        result = TaskResult(
            task_id=doc_task_id,
            status=TaskStatus.COMPLETED,
            files_modified=["api_docs.py"],
            duration=20.0
        )
        await coordinator.complete_task(doc_task_id, result)
        
        # Verify no testing task was created
        testing_tasks = [t for t in coordinator._tasks.values() if t.type == TaskType.TESTING]
        assert len(testing_tasks) == 0
    
    async def test_testing_task_can_be_claimed_by_testing_agent(self):
        """Test that the automatically created testing task can be claimed by a testing agent."""
        coordinator = TaskCoordinator()
        
        # Submit and complete implementation task
        impl_task_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Implement feature",
            files=["feature.py"]
        )
        
        await coordinator.register_subagent("impl-agent", "implementation")
        claimed_impl = await coordinator.claim_task("impl-agent", "implementation")
        
        result = TaskResult(
            task_id=impl_task_id,
            status=TaskStatus.COMPLETED,
            files_modified=["feature.py"],
            duration=30.0
        )
        await coordinator.complete_task(impl_task_id, result)
        
        # Register testing agent
        await coordinator.register_subagent("test-agent", "testing")
        
        # Claim the testing task
        claimed_test = await coordinator.claim_task("test-agent", "testing")
        
        assert claimed_test is not None
        assert claimed_test.type == TaskType.TESTING
        assert claimed_test.status == TaskStatus.IN_PROGRESS
        assert claimed_test.assigned_to == "test-agent"
    
    async def test_follow_up_tasks_includes_testing_task_id(self):
        """Test that the TaskResult includes the testing task ID in follow_up_tasks."""
        coordinator = TaskCoordinator()
        
        impl_task_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description="Implement feature",
            files=["feature.py"]
        )
        
        await coordinator.register_subagent("impl-agent", "implementation")
        claimed_task = await coordinator.claim_task("impl-agent", "implementation")
        
        result = TaskResult(
            task_id=impl_task_id,
            status=TaskStatus.COMPLETED,
            files_modified=["feature.py"],
            duration=30.0
        )
        
        # Complete task (this modifies result.follow_up_tasks)
        await coordinator.complete_task(impl_task_id, result)
        
        # Verify follow_up_tasks was populated
        assert len(result.follow_up_tasks) == 1
        
        # Verify the follow-up task is the testing task
        testing_task_id = result.follow_up_tasks[0]
        testing_task = await coordinator.get_task_status(testing_task_id)
        
        assert testing_task is not None
        assert testing_task.type == TaskType.TESTING
    
    async def test_testing_task_description_includes_implementation_details(self):
        """Test that the testing task description includes relevant implementation details."""
        coordinator = TaskCoordinator()
        
        impl_description = "Add user authentication with JWT tokens"
        impl_files = ["core/services/auth_service.py"]
        
        impl_task_id = await coordinator.submit_task(
            task_type=TaskType.IMPLEMENTATION,
            description=impl_description,
            files=impl_files
        )
        
        await coordinator.register_subagent("impl-agent", "implementation")
        claimed_task = await coordinator.claim_task("impl-agent", "implementation")
        
        result = TaskResult(
            task_id=impl_task_id,
            status=TaskStatus.COMPLETED,
            files_modified=impl_files,
            duration=35.0
        )
        await coordinator.complete_task(impl_task_id, result)
        
        # Get the testing task
        testing_tasks = [t for t in coordinator._tasks.values() if t.type == TaskType.TESTING]
        assert len(testing_tasks) == 1
        
        testing_task = testing_tasks[0]
        
        # Verify description includes implementation details
        assert "authentication" in testing_task.description.lower()
        assert "core/services/auth_service.py" in testing_task.description
        assert "tests/test_auth_service.py" in testing_task.description
        assert "unit tests" in testing_task.description.lower()
        assert "property-based tests" in testing_task.description.lower()


# ============================================================================
# Property-Based Test for Automatic Testing Task Creation
# ============================================================================

@pytest.mark.asyncio
@pytest.mark.property_test
class TestAutomaticTestingTaskCreationProperty:
    """Property-based test for automatic testing task creation."""
    
    @given(
        num_impl_tasks=st.integers(min_value=1, max_value=10),
        priorities=st.lists(st.integers(min_value=0, max_value=10), min_size=1, max_size=10)
    )
    @settings(max_examples=50, deadline=None)
    async def test_property_19_automatic_testing_task_creation(self, num_impl_tasks, priorities):
        """
        Feature: kiro-parallel-subagents, Property 19: Automatic Testing Task Creation
        
        For any implementation task completed by an Implementation_Agent, the system
        should automatically create a corresponding testing task for the Testing_Agent.
        
        **Validates: Requirements 6.3**
        """
        coordinator = TaskCoordinator()
        
        # Ensure we have enough priorities
        while len(priorities) < num_impl_tasks:
            priorities.append(0)
        
        # Submit implementation tasks
        impl_task_ids = []
        for i in range(num_impl_tasks):
            task_id = await coordinator.submit_task(
                task_type=TaskType.IMPLEMENTATION,
                description=f"Implementation task {i}",
                files=[f"impl_{i}.py"],
                priority=priorities[i]
            )
            impl_task_ids.append(task_id)
        
        # Register implementation agent
        await coordinator.register_subagent("impl-agent", "implementation")
        
        # Complete all implementation tasks
        testing_task_count = 0
        for impl_task_id in impl_task_ids:
            # Claim task (may already be claimed due to automatic progression)
            task = await coordinator.get_task_status(impl_task_id)
            if task.status != TaskStatus.IN_PROGRESS:
                claimed_task = await coordinator.claim_task("impl-agent", "implementation")
                if claimed_task:
                    assert claimed_task.id == impl_task_id
            
            # Complete task
            result = TaskResult(
                task_id=impl_task_id,
                status=TaskStatus.COMPLETED,
                files_modified=[f"impl_{impl_task_ids.index(impl_task_id)}.py"],
                duration=10.0
            )
            await coordinator.complete_task(impl_task_id, result)
            
            # Count testing tasks created so far
            all_tasks = list(coordinator._tasks.values())
            current_testing_tasks = [t for t in all_tasks if t.type == TaskType.TESTING]
            
            # Verify a testing task was created for this implementation task
            assert len(current_testing_tasks) == testing_task_count + 1, \
                f"Expected {testing_task_count + 1} testing tasks after completing " \
                f"implementation task {impl_task_ids.index(impl_task_id)}, " \
                f"but found {len(current_testing_tasks)}"
            
            testing_task_count += 1
            
            # Verify the latest testing task has correct properties
            latest_testing_task = current_testing_tasks[-1]
            assert latest_testing_task.type == TaskType.TESTING
            assert impl_task_id in latest_testing_task.dependencies
            assert latest_testing_task.status == TaskStatus.QUEUED
        
        # Final verification: exactly one testing task per implementation task
        all_tasks = list(coordinator._tasks.values())
        final_testing_tasks = [t for t in all_tasks if t.type == TaskType.TESTING]
        
        assert len(final_testing_tasks) == num_impl_tasks, \
            f"Expected {num_impl_tasks} testing tasks, but found {len(final_testing_tasks)}"
        
        # Verify each testing task depends on exactly one implementation task
        for testing_task in final_testing_tasks:
            assert len(testing_task.dependencies) == 1, \
                f"Testing task should depend on exactly one implementation task, " \
                f"but has {len(testing_task.dependencies)} dependencies"
            
            dep_id = testing_task.dependencies[0]
            assert dep_id in impl_task_ids, \
                f"Testing task depends on {dep_id}, which is not an implementation task"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
