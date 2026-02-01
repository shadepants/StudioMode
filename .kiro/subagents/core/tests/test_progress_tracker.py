"""
Unit tests for ProgressTracker.

Tests progress update collection, metrics aggregation, and structured logging.
"""

import pytest
import asyncio
import time
from unittest.mock import Mock, patch

from ..utils.progress_tracker import ProgressTracker, ProgressMetrics, ProgressUpdate
from ..models import Task, TaskType, TaskStatus, TaskResult


@pytest.fixture
def progress_tracker():
    """Create a ProgressTracker instance for testing."""
    return ProgressTracker(logger_name="test.progress")


@pytest.fixture
def sample_task():
    """Create a sample task for testing."""
    return Task(
        id="task-123",
        type=TaskType.IMPLEMENTATION,
        description="Test task",
        files=["test.py"],
        priority=1
    )


@pytest.fixture
def sample_result():
    """Create a sample task result for testing."""
    return TaskResult(
        task_id="task-123",
        status=TaskStatus.COMPLETED,
        files_modified=["test.py", "test2.py"],
        duration=10.5,
        follow_up_tasks=["task-456"]
    )


class TestProgressTrackerBasics:
    """Test basic ProgressTracker functionality."""
    
    @pytest.mark.asyncio
    async def test_initialization(self, progress_tracker):
        """Test ProgressTracker initializes correctly."""
        assert progress_tracker is not None
        
        # Check initial metrics
        metrics = await progress_tracker.get_metrics()
        assert metrics.tasks_started == 0
        assert metrics.tasks_completed == 0
        assert metrics.tasks_failed == 0
        assert len(metrics.files_modified) == 0
        assert metrics.total_duration == 0.0
    
    @pytest.mark.asyncio
    async def test_log_task_start(self, progress_tracker, sample_task):
        """Test logging task start updates metrics correctly."""
        await progress_tracker.log_task_start(sample_task, "subagent-1")
        
        metrics = await progress_tracker.get_metrics()
        assert metrics.tasks_started == 1
        assert metrics.tasks_by_subagent["subagent-1"]["started"] == 1
        
        # Check active task count
        active_count = await progress_tracker.get_active_task_count()
        assert active_count == 1
    
    @pytest.mark.asyncio
    async def test_log_task_completion(self, progress_tracker, sample_task, sample_result):
        """Test logging task completion updates metrics correctly."""
        # Start task first
        await progress_tracker.log_task_start(sample_task, "subagent-1")
        
        # Complete task
        await progress_tracker.log_task_completion(sample_task, sample_result, "subagent-1")
        
        metrics = await progress_tracker.get_metrics()
        assert metrics.tasks_completed == 1
        assert metrics.tasks_by_subagent["subagent-1"]["completed"] == 1
        assert "test.py" in metrics.files_modified
        assert "test2.py" in metrics.files_modified
        assert metrics.total_duration > 0
        
        # Check active task count (should be 0 after completion)
        active_count = await progress_tracker.get_active_task_count()
        assert active_count == 0
    
    @pytest.mark.asyncio
    async def test_log_task_failure(self, progress_tracker, sample_task):
        """Test logging task failure updates metrics correctly."""
        # Start task first
        await progress_tracker.log_task_start(sample_task, "subagent-1")
        
        # Fail task
        await progress_tracker.log_task_failure(
            sample_task,
            "Test error message",
            "subagent-1",
            error_type="validation"
        )
        
        metrics = await progress_tracker.get_metrics()
        assert metrics.tasks_failed == 1
        assert metrics.tasks_by_subagent["subagent-1"]["failed"] == 1
        assert metrics.errors_by_type["validation"] == 1
        
        # Check active task count (should be 0 after failure)
        active_count = await progress_tracker.get_active_task_count()
        assert active_count == 0
    
    @pytest.mark.asyncio
    async def test_log_progress_update(self, progress_tracker):
        """Test logging progress updates."""
        await progress_tracker.log_progress_update(
            "subagent-1",
            "task-123",
            "Processing files",
            0.5
        )
        
        # Get progress updates
        updates = await progress_tracker.get_progress_updates("task-123")
        assert len(updates) == 1
        assert updates[0].message == "Processing files"
        assert updates[0].progress == 0.5
        assert updates[0].subagent_id == "subagent-1"


class TestProgressTrackerMetrics:
    """Test metrics aggregation functionality."""
    
    @pytest.mark.asyncio
    async def test_multiple_task_metrics(self, progress_tracker):
        """Test metrics aggregation across multiple tasks."""
        # Create multiple tasks
        tasks = [
            Task(id=f"task-{i}", type=TaskType.IMPLEMENTATION, description=f"Task {i}", files=[f"file{i}.py"])
            for i in range(5)
        ]
        
        # Start all tasks
        for i, task in enumerate(tasks):
            await progress_tracker.log_task_start(task, f"subagent-{i % 2}")
        
        # Complete 3 tasks
        for i in range(3):
            result = TaskResult(
                task_id=tasks[i].id,
                status=TaskStatus.COMPLETED,
                files_modified=[f"file{i}.py"],
                duration=5.0
            )
            await progress_tracker.log_task_completion(tasks[i], result, f"subagent-{i % 2}")
        
        # Fail 2 tasks
        for i in range(3, 5):
            await progress_tracker.log_task_failure(
                tasks[i],
                "Test error",
                f"subagent-{i % 2}",
                error_type="timeout"
            )
        
        # Check metrics
        metrics = await progress_tracker.get_metrics()
        assert metrics.tasks_started == 5
        assert metrics.tasks_completed == 3
        assert metrics.tasks_failed == 2
        assert len(metrics.files_modified) == 3
        assert metrics.errors_by_type["timeout"] == 2
    
    @pytest.mark.asyncio
    async def test_subagent_metrics(self, progress_tracker):
        """Test per-subagent metrics tracking."""
        # Create tasks for different subagents
        task1 = Task(id="task-1", type=TaskType.IMPLEMENTATION, description="Task 1", files=["file1.py"])
        task2 = Task(id="task-2", type=TaskType.TESTING, description="Task 2", files=["file2.py"])
        task3 = Task(id="task-3", type=TaskType.DOCUMENTATION, description="Task 3", files=["file3.py"])
        
        # Subagent 1: start and complete task
        await progress_tracker.log_task_start(task1, "subagent-1")
        result1 = TaskResult(task_id="task-1", status=TaskStatus.COMPLETED, files_modified=["file1.py"], duration=5.0)
        await progress_tracker.log_task_completion(task1, result1, "subagent-1")
        
        # Subagent 2: start and fail task
        await progress_tracker.log_task_start(task2, "subagent-2")
        await progress_tracker.log_task_failure(task2, "Test error", "subagent-2")
        
        # Subagent 1: start another task
        await progress_tracker.log_task_start(task3, "subagent-1")
        
        # Check per-subagent metrics
        metrics = await progress_tracker.get_metrics()
        assert metrics.tasks_by_subagent["subagent-1"]["started"] == 2
        assert metrics.tasks_by_subagent["subagent-1"]["completed"] == 1
        assert metrics.tasks_by_subagent["subagent-1"]["failed"] == 0
        assert metrics.tasks_by_subagent["subagent-2"]["started"] == 1
        assert metrics.tasks_by_subagent["subagent-2"]["completed"] == 0
        assert metrics.tasks_by_subagent["subagent-2"]["failed"] == 1
    
    @pytest.mark.asyncio
    async def test_files_modified_aggregation(self, progress_tracker):
        """Test that files modified are aggregated correctly."""
        task1 = Task(id="task-1", type=TaskType.IMPLEMENTATION, description="Task 1", files=["file1.py"])
        task2 = Task(id="task-2", type=TaskType.IMPLEMENTATION, description="Task 2", files=["file2.py"])
        
        await progress_tracker.log_task_start(task1, "subagent-1")
        result1 = TaskResult(
            task_id="task-1",
            status=TaskStatus.COMPLETED,
            files_modified=["file1.py", "file2.py"],
            duration=5.0
        )
        await progress_tracker.log_task_completion(task1, result1, "subagent-1")
        
        await progress_tracker.log_task_start(task2, "subagent-1")
        result2 = TaskResult(
            task_id="task-2",
            status=TaskStatus.COMPLETED,
            files_modified=["file2.py", "file3.py"],
            duration=5.0
        )
        await progress_tracker.log_task_completion(task2, result2, "subagent-1")
        
        # Check that files are deduplicated
        metrics = await progress_tracker.get_metrics()
        assert len(metrics.files_modified) == 3
        assert "file1.py" in metrics.files_modified
        assert "file2.py" in metrics.files_modified
        assert "file3.py" in metrics.files_modified


class TestProgressTrackerUpdates:
    """Test progress update tracking."""
    
    @pytest.mark.asyncio
    async def test_progress_update_storage(self, progress_tracker):
        """Test that progress updates are stored correctly."""
        # Log multiple updates
        for i in range(5):
            await progress_tracker.log_progress_update(
                "subagent-1",
                "task-123",
                f"Step {i}",
                i * 0.2
            )
        
        # Get updates
        updates = await progress_tracker.get_progress_updates("task-123")
        assert len(updates) == 5
        
        # Check order (most recent first)
        assert updates[0].message == "Step 4"
        assert updates[4].message == "Step 0"
    
    @pytest.mark.asyncio
    async def test_progress_update_limit(self, progress_tracker):
        """Test that progress updates are limited to last 10."""
        # Log 15 updates
        for i in range(15):
            await progress_tracker.log_progress_update(
                "subagent-1",
                "task-123",
                f"Step {i}",
                i * 0.1
            )
        
        # Get updates (should only have last 10)
        updates = await progress_tracker.get_progress_updates("task-123")
        assert len(updates) == 10
        
        # Check that we have the most recent ones
        assert updates[0].message == "Step 14"
        assert updates[9].message == "Step 5"
    
    @pytest.mark.asyncio
    async def test_progress_update_with_limit_parameter(self, progress_tracker):
        """Test getting limited number of progress updates."""
        # Log 5 updates
        for i in range(5):
            await progress_tracker.log_progress_update(
                "subagent-1",
                "task-123",
                f"Step {i}",
                i * 0.2
            )
        
        # Get only 3 most recent updates
        updates = await progress_tracker.get_progress_updates("task-123", limit=3)
        assert len(updates) == 3
        assert updates[0].message == "Step 4"
        assert updates[2].message == "Step 2"


class TestProgressTrackerSummary:
    """Test summary and reporting functionality."""
    
    @pytest.mark.asyncio
    async def test_get_summary(self, progress_tracker):
        """Test getting progress summary."""
        # Create and complete some tasks
        for i in range(3):
            task = Task(id=f"task-{i}", type=TaskType.IMPLEMENTATION, description=f"Task {i}", files=[f"file{i}.py"])
            await progress_tracker.log_task_start(task, "subagent-1")
            result = TaskResult(
                task_id=f"task-{i}",
                status=TaskStatus.COMPLETED,
                files_modified=[f"file{i}.py"],
                duration=10.0
            )
            await progress_tracker.log_task_completion(task, result, "subagent-1")
        
        # Fail one task
        task4 = Task(id="task-4", type=TaskType.IMPLEMENTATION, description="Task 4", files=["file4.py"])
        await progress_tracker.log_task_start(task4, "subagent-1")
        await progress_tracker.log_task_failure(task4, "Test error", "subagent-1")
        
        # Get summary
        summary = await progress_tracker.get_summary()
        
        assert summary["tasks_started"] == 4
        assert summary["tasks_completed"] == 3
        assert summary["tasks_failed"] == 1
        assert summary["tasks_active"] == 0
        assert summary["success_rate"] == 0.75  # 3 completed out of 4 finished
        assert summary["files_modified_count"] == 3
        assert summary["total_duration"] == 30.0
        assert summary["average_duration"] == 10.0
    
    @pytest.mark.asyncio
    async def test_summary_with_active_tasks(self, progress_tracker):
        """Test summary includes active task count."""
        # Start some tasks without completing them
        for i in range(3):
            task = Task(id=f"task-{i}", type=TaskType.IMPLEMENTATION, description=f"Task {i}", files=[f"file{i}.py"])
            await progress_tracker.log_task_start(task, f"subagent-{i}")
        
        summary = await progress_tracker.get_summary()
        assert summary["tasks_active"] == 3
        assert summary["tasks_started"] == 3
        assert summary["tasks_completed"] == 0
    
    @pytest.mark.asyncio
    async def test_reset_metrics(self, progress_tracker):
        """Test resetting all metrics."""
        # Create some activity
        task = Task(id="task-1", type=TaskType.IMPLEMENTATION, description="Task 1", files=["file1.py"])
        await progress_tracker.log_task_start(task, "subagent-1")
        await progress_tracker.log_progress_update("subagent-1", "task-1", "Working", 0.5)
        
        # Reset metrics
        await progress_tracker.reset_metrics()
        
        # Check everything is cleared
        metrics = await progress_tracker.get_metrics()
        assert metrics.tasks_started == 0
        assert metrics.tasks_completed == 0
        assert metrics.tasks_failed == 0
        
        active_count = await progress_tracker.get_active_task_count()
        assert active_count == 0
        
        updates = await progress_tracker.get_progress_updates("task-1")
        assert len(updates) == 0


class TestProgressTrackerConcurrency:
    """Test thread-safety and concurrent operations."""
    
    @pytest.mark.asyncio
    async def test_concurrent_task_starts(self, progress_tracker):
        """Test that concurrent task starts are handled correctly."""
        tasks = [
            Task(id=f"task-{i}", type=TaskType.IMPLEMENTATION, description=f"Task {i}", files=[f"file{i}.py"])
            for i in range(10)
        ]
        
        # Start all tasks concurrently
        await asyncio.gather(*[
            progress_tracker.log_task_start(task, f"subagent-{i % 3}")
            for i, task in enumerate(tasks)
        ])
        
        metrics = await progress_tracker.get_metrics()
        assert metrics.tasks_started == 10
    
    @pytest.mark.asyncio
    async def test_concurrent_progress_updates(self, progress_tracker):
        """Test that concurrent progress updates are handled correctly."""
        # Log many concurrent updates
        await asyncio.gather(*[
            progress_tracker.log_progress_update(
                f"subagent-{i % 3}",
                f"task-{i % 5}",
                f"Update {i}",
                0.5
            )
            for i in range(20)
        ])
        
        # Check that updates were recorded
        # Each task should have some updates
        for task_id in range(5):
            updates = await progress_tracker.get_progress_updates(f"task-{task_id}")
            assert len(updates) > 0


class TestProgressTrackerLogging:
    """Test structured logging functionality."""
    
    @pytest.mark.asyncio
    async def test_logging_includes_structured_data(self, progress_tracker, sample_task):
        """Test that log entries include structured data."""
        with patch.object(progress_tracker._logger, 'info') as mock_info:
            await progress_tracker.log_task_start(sample_task, "subagent-1")
            
            # Check that logger was called
            assert mock_info.called
            
            # Check that extra data was included
            call_args = mock_info.call_args
            assert 'extra' in call_args.kwargs
            extra = call_args.kwargs['extra']
            assert extra['event'] == 'task_start'
            assert extra['task_id'] == 'task-123'
            assert extra['subagent_id'] == 'subagent-1'
    
    @pytest.mark.asyncio
    async def test_error_logging_for_failures(self, progress_tracker, sample_task):
        """Test that task failures use error-level logging."""
        await progress_tracker.log_task_start(sample_task, "subagent-1")
        
        with patch.object(progress_tracker._logger, 'error') as mock_error:
            await progress_tracker.log_task_failure(
                sample_task,
                "Test error",
                "subagent-1",
                error_type="validation"
            )
            
            # Check that error logger was called
            assert mock_error.called
            
            # Check structured data
            call_args = mock_error.call_args
            assert 'extra' in call_args.kwargs
            extra = call_args.kwargs['extra']
            assert extra['event'] == 'task_failure'
            assert extra['error_type'] == 'validation'
            assert extra['error_message'] == 'Test error'
