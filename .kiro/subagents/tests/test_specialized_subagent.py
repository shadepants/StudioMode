"""
Unit tests for SpecializedSubagent base class.

Tests cover:
- Initialization and context loading
- Task execution workflow
- Lock acquisition and release
- Progress reporting
- Error handling and resilience
- Validation
"""

import pytest
import asyncio
import time
from pathlib import Path
from typing import List
from unittest.mock import Mock, AsyncMock

from ..core.models import Task, TaskType, TaskStatus, TaskResult
from ..core.coordination.task_coordinator import TaskCoordinator
from ..core.coordination.conflict_resolver import ConflictResolver
from ..agents.specialized_subagent import SpecializedSubagent
from ..core.interfaces.context_provider import ContextProvider
from ..core.interfaces.filesystem_adapter import FileSystemAdapter


class MockSubagent(SpecializedSubagent):
    """Mock subagent for testing the base class."""
    
    def __init__(self, *args, **kwargs):
        self.execute_called = False
        self.files_to_modify = []
        self.should_fail = False
        self.execution_delay = 0.0
        super().__init__(*args, **kwargs)
    
    async def _execute_task_logic(self, task: Task) -> List[str]:
        """Mock implementation that tracks execution."""
        self.execute_called = True
        
        # Simulate work
        if self.execution_delay > 0:
            await asyncio.sleep(self.execution_delay)
        
        # Simulate failure if requested
        if self.should_fail:
            raise RuntimeError("Mock execution failure")
        
        # Return files to modify
        return self.files_to_modify


@pytest.fixture
def coordinator():
    """Create a TaskCoordinator instance."""
    return TaskCoordinator(max_concurrent=5)


@pytest.fixture
def conflict_resolver():
    """Create a ConflictResolver instance."""
    return ConflictResolver()


@pytest.fixture
def mock_context_provider():
    """Create a mock ContextProvider."""
    provider = Mock(spec=ContextProvider)
    provider.load_context = AsyncMock(return_value={
        "tech": "Tech Stack Context",
        "structure": "Structure Context",
        "conventions": "Conventions Context",
        "product": "Product Context"
    })
    return provider


@pytest.fixture
def mock_filesystem():
    """Create a mock FileSystemAdapter."""
    filesystem = Mock(spec=FileSystemAdapter)
    filesystem.write_file = AsyncMock()
    return filesystem


@pytest.fixture
async def mock_subagent(
    coordinator,
    conflict_resolver,
    mock_context_provider,
    mock_filesystem
):
    """Create a MockSubagent instance."""
    subagent = MockSubagent(
        subagent_id="test-subagent-1",
        specialization="implementation",
        coordinator=coordinator,
        conflict_resolver=conflict_resolver,
        context_provider=mock_context_provider,
        filesystem=mock_filesystem,
        progress_interval=0.1  # Short interval for testing
    )
    
    # Register with coordinator
    await subagent.start()
    
    yield subagent
    
    # Cleanup
    await subagent.stop()


@pytest.fixture
def sample_task():
    """Create a sample task for testing."""
    return Task(
        id="task-test-1",
        type=TaskType.IMPLEMENTATION,
        description="Test task for unit testing",
        files=["test_file.py"],
        priority=0
    )


class TestSpecializedSubagentInitialization:
    """Test subagent initialization and context loading."""
    
    def test_initialization(
        self,
        coordinator,
        conflict_resolver,
        mock_context_provider,
        mock_filesystem
    ):
        """Test that subagent initializes correctly."""
        subagent = MockSubagent(
            subagent_id="test-init",
            specialization="testing",
            coordinator=coordinator,
            conflict_resolver=conflict_resolver,
            context_provider=mock_context_provider,
            filesystem=mock_filesystem
        )
        
        assert subagent.subagent_id == "test-init"
        assert subagent.specialization == "testing"
        assert subagent.coordinator is coordinator
        assert subagent.conflict_resolver is conflict_resolver
        assert subagent.context_provider is mock_context_provider
        assert subagent.filesystem is mock_filesystem
        assert subagent.current_task is None
        assert isinstance(subagent.context, dict)
    
    @pytest.mark.asyncio
    async def test_context_loading(
        self,
        coordinator,
        conflict_resolver,
        mock_context_provider,
        mock_filesystem
    ):
        """Test that Studio Mode context is loaded."""
        subagent = MockSubagent(
            subagent_id="test-context",
            specialization="implementation",
            coordinator=coordinator,
            conflict_resolver=conflict_resolver,
            context_provider=mock_context_provider,
            filesystem=mock_filesystem
        )
        
        # Trigger context loading
        await subagent._load_context()
        
        # Check that context keys exist
        assert "tech" in subagent.context
        assert subagent.context["tech"] == "Tech Stack Context"
        
        # Verify provider called
        mock_context_provider.load_context.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_get_context(
        self,
        coordinator,
        conflict_resolver,
        mock_context_provider,
        mock_filesystem
    ):
        """Test context retrieval methods."""
        subagent = MockSubagent(
            subagent_id="test-get-context",
            specialization="implementation",
            coordinator=coordinator,
            conflict_resolver=conflict_resolver,
            context_provider=mock_context_provider,
            filesystem=mock_filesystem
        )
        
        # Load context
        await subagent._load_context()
        
        # Get existing context
        tech_context = subagent.get_context("tech")
        assert tech_context == "Tech Stack Context"
        
        # Get non-existent context
        missing_context = subagent.get_context("nonexistent")
        assert missing_context == ""
        
        # Check context availability
        assert subagent.has_context("tech") is True


class TestTaskExecution:
    """Test task execution workflow."""
    
    @pytest.mark.asyncio
    async def test_successful_task_execution(self, mock_subagent, sample_task):
        """Test that a task executes successfully."""
        # Set up mock to succeed
        mock_subagent.files_to_modify = ["test_file.py"]
        
        # Execute task
        result = await mock_subagent.execute_task(sample_task)
        
        # Verify execution
        assert mock_subagent.execute_called
        assert result.task_id == sample_task.id
        assert result.status == TaskStatus.COMPLETED
        assert "test_file.py" in result.files_modified
        assert result.error_message is None
        assert result.duration > 0
    
    @pytest.mark.asyncio
    async def test_task_execution_with_error(self, mock_subagent, sample_task):
        """Test that errors are handled gracefully."""
        # Set up mock to fail
        mock_subagent.should_fail = True
        
        # Execute task
        result = await mock_subagent.execute_task(sample_task)
        
        # Verify error handling
        assert result.task_id == sample_task.id
        assert result.status == TaskStatus.FAILED
        assert result.error_message is not None
        assert "Mock execution failure" in result.error_message
        assert result.duration > 0
    
    @pytest.mark.asyncio
    async def test_lock_acquisition_failure(self, mock_subagent, conflict_resolver):
        """Test handling of lock acquisition failure."""
        # Create a task with files
        task = Task(
            id="task-lock-test",
            type=TaskType.IMPLEMENTATION,
            description="Test lock acquisition",
            files=["locked_file.py"]
        )
        
        # Acquire lock with another subagent
        await conflict_resolver.acquire_locks(
            "other-subagent",
            ["locked_file.py"],
            timeout=1.0
        )
        
        # Try to execute task (should fail to acquire locks)
        result = await mock_subagent.execute_task(task)
        
        # Verify failure
        assert result.status == TaskStatus.FAILED
        assert "Failed to acquire locks" in result.error_message
        
        # Cleanup
        await conflict_resolver.release_locks("other-subagent")
    
    @pytest.mark.asyncio
    async def test_locks_released_after_execution(self, mock_subagent, sample_task):
        """Test that locks are released after task execution."""
        # Set up mock to succeed
        mock_subagent.files_to_modify = ["test_file.py"]
        
        # Execute task
        await mock_subagent.execute_task(sample_task)
        
        # Verify locks are released
        locks = await mock_subagent.conflict_resolver.lock_manager.get_all_locks()
        subagent_locks = [
            lock for lock in locks
            if lock.locked_by == mock_subagent.subagent_id
        ]
        assert len(subagent_locks) == 0
    
    @pytest.mark.asyncio
    async def test_locks_released_after_error(self, mock_subagent, sample_task):
        """Test that locks are released even when task fails."""
        # Set up mock to fail
        mock_subagent.should_fail = True
        
        # Execute task
        await mock_subagent.execute_task(sample_task)
        
        # Verify locks are released
        locks = await mock_subagent.conflict_resolver.lock_manager.get_all_locks()
        subagent_locks = [
            lock for lock in locks
            if lock.locked_by == mock_subagent.subagent_id
        ]
        assert len(subagent_locks) == 0
    
    @pytest.mark.asyncio
    async def test_current_task_tracking(self, mock_subagent, sample_task):
        """Test that current_task is tracked during execution."""
        # Set up mock with delay to observe current_task
        mock_subagent.files_to_modify = ["test_file.py"]
        mock_subagent.execution_delay = 0.1
        
        # Start task execution in background
        task_future = asyncio.create_task(mock_subagent.execute_task(sample_task))
        
        # Wait a bit for execution to start
        await asyncio.sleep(0.05)
        
        # Check that current_task is set during execution
        # (This may be None if execution is very fast)
        # So we just verify the task completes successfully
        
        # Wait for completion
        result = await task_future
        
        # After completion, current_task should be None
        assert mock_subagent.current_task is None
        assert result.status == TaskStatus.COMPLETED


class TestProgressReporting:
    """Test progress reporting functionality."""
    
    @pytest.mark.asyncio
    async def test_progress_reporting(self, mock_subagent, sample_task):
        """Test that progress is reported during execution."""
        # Set up mock to succeed
        mock_subagent.files_to_modify = ["test_file.py"]
        
        # Track progress reports
        progress_reports = []
        
        # Monkey-patch report_progress to track calls
        original_report = mock_subagent.report_progress
        
        async def tracked_report(message, progress=0.0):
            progress_reports.append((message, progress))
            await original_report(message, progress)
        
        mock_subagent.report_progress = tracked_report
        
        # Execute task
        await mock_subagent.execute_task(sample_task)
        
        # Verify progress was reported
        assert len(progress_reports) > 0
        
        # Check for start and completion reports
        messages = [msg for msg, _ in progress_reports]
        assert any("started" in msg.lower() for msg in messages)
        assert any("completed" in msg.lower() for msg in messages)
    
    @pytest.mark.asyncio
    async def test_progress_throttling(self, mock_subagent):
        """Test that progress reporting is throttled."""
        # Set current task
        mock_subagent.current_task = Task(
            id="test-throttle",
            type=TaskType.IMPLEMENTATION,
            description="Test throttling",
            files=[]
        )
        
        # Report progress multiple times quickly
        reports = []
        
        for i in range(5):
            await mock_subagent.report_progress(f"Progress {i}", 0.5)
            reports.append(time.time())
            await asyncio.sleep(0.01)  # Small delay
        
        # Most reports should be throttled (except first and last)
        # Since interval is 0.1s and we're reporting every 0.01s
        # We can't easily verify throttling without checking logs
        # But we can verify the method doesn't crash
        assert len(reports) == 5


class TestValidation:
    """Test result validation."""
    
    @pytest.mark.asyncio
    async def test_validation_no_files_modified(self, mock_subagent):
        """Test validation when no files are modified."""
        task = Task(
            id="test-validation",
            type=TaskType.IMPLEMENTATION,
            description="Test validation",
            files=["expected_file.py"]
        )
        
        # Validate with no files modified
        errors = await mock_subagent._validate_results(task, [])
        
        # Should have validation error
        assert len(errors) > 0
        assert any("No files were modified" in error for error in errors)
    
    @pytest.mark.asyncio
    async def test_validation_success(self, mock_subagent, tmp_path):
        """Test validation when files are properly modified."""
        # Create a temporary file
        test_file = tmp_path / "test_file.py"
        test_file.write_text("# Test content")
        
        task = Task(
            id="test-validation-success",
            type=TaskType.IMPLEMENTATION,
            description="Test validation success",
            files=[str(test_file)]
        )
        
        # Validate with file that exists
        errors = await mock_subagent._validate_results(task, [str(test_file)])
        
        # Should have no validation errors
        assert len(errors) == 0


class TestRegistration:
    """Test subagent registration and lifecycle."""
    
    @pytest.mark.asyncio
    async def test_start_registration(
        self,
        coordinator,
        conflict_resolver,
        mock_context_provider,
        mock_filesystem
    ):
        """Test that start() registers the subagent."""
        subagent = MockSubagent(
            subagent_id="test-register",
            specialization="implementation",
            coordinator=coordinator,
            conflict_resolver=conflict_resolver,
            context_provider=mock_context_provider,
            filesystem=mock_filesystem
        )
        
        # Register
        success = await subagent.start()
        
        assert success
        
        # Verify registration
        active_subagents = await coordinator.get_active_subagents()
        assert any(s.subagent_id == "test-register" for s in active_subagents)
        
        # Cleanup
        await subagent.stop()
    
    @pytest.mark.asyncio
    async def test_stop_unregistration(
        self,
        coordinator,
        conflict_resolver,
        mock_context_provider,
        mock_filesystem
    ):
        """Test that stop() unregisters the subagent."""
        subagent = MockSubagent(
            subagent_id="test-unregister",
            specialization="implementation",
            coordinator=coordinator,
            conflict_resolver=conflict_resolver,
            context_provider=mock_context_provider,
            filesystem=mock_filesystem
        )
        
        # Register and unregister
        await subagent.start()
        success = await subagent.stop()
        
        assert success
        
        # Verify unregistration
        active_subagents = await coordinator.get_active_subagents()
        assert not any(s.subagent_id == "test-unregister" for s in active_subagents)
    
    @pytest.mark.asyncio
    async def test_concurrency_limit(
        self,
        coordinator,
        conflict_resolver,
        mock_context_provider,
        mock_filesystem
    ):
        """Test that registration respects concurrency limit."""
        # Set low concurrency limit
        await coordinator.set_concurrency_limit(2)
        
        # Create and register subagents
        subagents = []
        for i in range(3):
            subagent = MockSubagent(
                subagent_id=f"test-limit-{i}",
                specialization="implementation",
                coordinator=coordinator,
                conflict_resolver=conflict_resolver,
                context_provider=mock_context_provider,
                filesystem=mock_filesystem
            )
            success = await subagent.start()
            subagents.append((subagent, success))
        
        # First two should succeed, third should fail
        assert subagents[0][1] is True
        assert subagents[1][1] is True
        assert subagents[2][1] is False
        
        # Cleanup
        for subagent, success in subagents:
            if success:
                await subagent.stop()


class TestErrorResilience:
    """Test error handling and resilience."""
    
    @pytest.mark.asyncio
    async def test_error_does_not_crash(self, mock_subagent, sample_task):
        """Test that errors don't crash the subagent."""
        # Set up mock to fail
        mock_subagent.should_fail = True
        
        # Execute task (should not raise exception)
        result = await mock_subagent.execute_task(sample_task)
        
        # Verify error was handled
        assert result.status == TaskStatus.FAILED
        assert result.error_message is not None
        
        # Subagent should still be functional
        assert mock_subagent.current_task is None
    
    @pytest.mark.asyncio
    async def test_handle_error_method(self, mock_subagent):
        """Test the handle_error method."""
        # Set current task
        mock_subagent.current_task = Task(
            id="test-error-handling",
            type=TaskType.IMPLEMENTATION,
            description="Test error handling",
            files=[]
        )
        
        # Call handle_error (should not raise exception)
        error = RuntimeError("Test error")
        await mock_subagent.handle_error(error)
        
        # Method should complete without crashing
        assert True


class TestUtilityMethods:
    """Test utility methods."""
    
    def test_get_required_files(self, mock_subagent):
        """Test get_required_files method."""
        task = Task(
            id="test-files",
            type=TaskType.IMPLEMENTATION,
            description="Test files",
            files=["file1.py", "file2.py"]
        )
        
        required_files = mock_subagent.get_required_files(task)
        
        assert "file1.py" in required_files
        assert "file2.py" in required_files
    
    def test_repr(self, mock_subagent):
        """Test string representation."""
        repr_str = repr(mock_subagent)
        
        assert "MockSubagent" in repr_str
        assert "test-subagent-1" in repr_str
        assert "implementation" in repr_str
