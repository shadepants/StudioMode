"""
Unit tests for core data models.

This module tests the Pydantic models to ensure they validate data correctly
and provide the expected behavior.
"""

import pytest
import time
from hypothesis import given, strategies as st

from ..models import (
    Task,
    TaskType,
    TaskStatus,
    FileLock,
    SubagentInfo,
    TaskResult,
    DeadlockInfo,
)


class TestTaskModel:
    """Unit tests for the Task model."""

    def test_task_creation_with_defaults(self, sample_task_data):
        """Test creating a task with default values."""
        task = Task(**sample_task_data)
        
        assert task.id == "task-001"
        assert task.type == TaskType.IMPLEMENTATION
        assert task.description == "Add user authentication endpoint"
        assert task.files == [".core/services/auth_service.py"]
        assert task.dependencies == []
        assert task.priority == 0
        assert task.status == TaskStatus.PENDING
        assert task.assigned_to is None
        assert task.created_at > 0
        assert task.started_at is None
        assert task.completed_at is None
        assert task.retry_count == 0
        assert task.error_message is None

    def test_task_with_dependencies(self):
        """Test creating a task with dependencies."""
        task = Task(
            id="task-002",
            type=TaskType.TESTING,
            description="Write tests for auth endpoint",
            files=["tests/test_auth_service.py"],
            dependencies=["task-001"],
        )
        
        assert task.dependencies == ["task-001"]

    def test_task_status_transitions(self, sample_task_data):
        """Test task status can be updated."""
        task = Task(**sample_task_data)
        
        assert task.status == TaskStatus.PENDING
        
        task.status = TaskStatus.QUEUED
        assert task.status == TaskStatus.QUEUED
        
        task.status = TaskStatus.IN_PROGRESS
        assert task.status == TaskStatus.IN_PROGRESS
        
        task.status = TaskStatus.COMPLETED
        assert task.status == TaskStatus.COMPLETED

    def test_task_with_priority(self):
        """Test creating a task with custom priority."""
        task = Task(
            id="task-003",
            type=TaskType.IMPLEMENTATION,
            description="Critical bug fix",
            files=["buggy_file.py"],
            priority=10,
        )
        
        assert task.priority == 10

    @pytest.mark.property
    @given(
        task_id=st.text(min_size=1, max_size=50),
        task_type=st.sampled_from(TaskType),
        description=st.text(min_size=1, max_size=500),
        priority=st.integers(min_value=-100, max_value=100),
    )
    def test_task_creation_property(self, task_id, task_type, description, priority):
        """
        Feature: kiro-parallel-subagents
        Property: Task model should accept any valid combination of parameters.
        
        For any valid task parameters, the Task model should create a valid instance.
        """
        task = Task(
            id=task_id,
            type=task_type,
            description=description,
            priority=priority,
        )
        
        assert task.id == task_id
        assert task.type == task_type
        assert task.description == description
        assert task.priority == priority
        assert task.status == TaskStatus.PENDING


class TestFileLockModel:
    """Unit tests for the FileLock model."""

    def test_file_lock_creation(self, sample_file_lock_data):
        """Test creating a file lock."""
        lock = FileLock(**sample_file_lock_data)
        
        assert lock.file_path == "test.py"
        assert lock.locked_by == "subagent-1"
        assert lock.locked_at > 0
        assert lock.expires_at > lock.locked_at

    def test_file_lock_expiration(self):
        """Test file lock with expiration time."""
        now = time.time()
        lock = FileLock(
            file_path="test.py",
            locked_by="subagent-1",
            locked_at=now,
            expires_at=now + 30.0,
        )
        
        # Lock should not be expired yet
        assert time.time() < lock.expires_at

    @pytest.mark.property
    @given(
        file_path=st.text(min_size=1, max_size=200),
        subagent_id=st.text(min_size=1, max_size=50),
        timeout=st.floats(min_value=1.0, max_value=300.0),
    )
    def test_file_lock_creation_property(self, file_path, subagent_id, timeout):
        """
        Feature: kiro-parallel-subagents
        Property: FileLock model should accept any valid file path and subagent ID.
        
        For any valid file path and subagent ID, the FileLock model should create
        a valid instance with proper expiration time.
        """
        now = time.time()
        lock = FileLock(
            file_path=file_path,
            locked_by=subagent_id,
            locked_at=now,
            expires_at=now + timeout,
        )
        
        assert lock.file_path == file_path
        assert lock.locked_by == subagent_id
        assert lock.expires_at > lock.locked_at


class TestSubagentInfoModel:
    """Unit tests for the SubagentInfo model."""

    def test_subagent_info_creation(self, sample_subagent_info_data):
        """Test creating subagent info."""
        info = SubagentInfo(**sample_subagent_info_data)
        
        assert info.subagent_id == "impl-agent-1"
        assert info.specialization == "implementation"
        assert info.status == "idle"
        assert info.current_task is None
        assert info.tasks_completed == 0
        assert info.tasks_failed == 0
        assert info.started_at > 0

    def test_subagent_info_with_current_task(self):
        """Test subagent info with current task."""
        info = SubagentInfo(
            subagent_id="impl-agent-1",
            specialization="implementation",
            status="working",
            current_task="task-001",
        )
        
        assert info.status == "working"
        assert info.current_task == "task-001"

    def test_subagent_info_task_counters(self):
        """Test subagent info task counters."""
        info = SubagentInfo(
            subagent_id="impl-agent-1",
            specialization="implementation",
            tasks_completed=5,
            tasks_failed=2,
        )
        
        assert info.tasks_completed == 5
        assert info.tasks_failed == 2


class TestTaskResultModel:
    """Unit tests for the TaskResult model."""

    def test_task_result_creation(self, sample_task_result_data):
        """Test creating a task result."""
        result = TaskResult(**sample_task_result_data)
        
        assert result.task_id == "task-001"
        assert result.status == TaskStatus.COMPLETED
        assert result.files_modified == [".core/services/auth_service.py"]
        assert result.duration == 45.5
        assert result.error_message is None
        assert result.follow_up_tasks == ["task-002"]

    def test_task_result_with_error(self):
        """Test creating a failed task result."""
        result = TaskResult(
            task_id="task-001",
            status=TaskStatus.FAILED,
            files_modified=[],
            duration=10.0,
            error_message="LLM API timeout",
        )
        
        assert result.status == TaskStatus.FAILED
        assert result.error_message == "LLM API timeout"
        assert result.files_modified == []

    def test_task_result_with_follow_up_tasks(self):
        """Test task result with follow-up tasks."""
        result = TaskResult(
            task_id="task-001",
            status=TaskStatus.COMPLETED,
            files_modified=[".core/services/auth_service.py"],
            duration=45.5,
            follow_up_tasks=["task-002", "task-003"],
        )
        
        assert len(result.follow_up_tasks) == 2
        assert "task-002" in result.follow_up_tasks
        assert "task-003" in result.follow_up_tasks


class TestDeadlockInfoModel:
    """Unit tests for the DeadlockInfo model."""

    def test_deadlock_info_creation(self):
        """Test creating deadlock info."""
        info = DeadlockInfo(
            subagent_ids=["subagent-1", "subagent-2"],
            file_paths=["file1.py", "file2.py"],
        )
        
        assert info.subagent_ids == ["subagent-1", "subagent-2"]
        assert info.file_paths == ["file1.py", "file2.py"]
        assert info.detected_at > 0

    def test_deadlock_info_with_multiple_agents(self):
        """Test deadlock info with multiple agents."""
        info = DeadlockInfo(
            subagent_ids=["agent-1", "agent-2", "agent-3"],
            file_paths=["a.py", "b.py", "c.py"],
        )
        
        assert len(info.subagent_ids) == 3
        assert len(info.file_paths) == 3


class TestTaskTypeEnum:
    """Unit tests for TaskType enum."""

    def test_task_type_values(self):
        """Test all task type enum values."""
        assert TaskType.IMPLEMENTATION == "implementation"
        assert TaskType.TESTING == "testing"
        assert TaskType.DOCUMENTATION == "documentation"
        assert TaskType.REFACTORING == "refactoring"

    def test_task_type_iteration(self):
        """Test iterating over task types."""
        types = list(TaskType)
        assert len(types) == 4
        assert TaskType.IMPLEMENTATION in types
        assert TaskType.TESTING in types
        assert TaskType.DOCUMENTATION in types
        assert TaskType.REFACTORING in types


class TestTaskStatusEnum:
    """Unit tests for TaskStatus enum."""

    def test_task_status_values(self):
        """Test all task status enum values."""
        assert TaskStatus.PENDING == "pending"
        assert TaskStatus.QUEUED == "queued"
        assert TaskStatus.IN_PROGRESS == "in_progress"
        assert TaskStatus.COMPLETED == "completed"
        assert TaskStatus.FAILED == "failed"
        assert TaskStatus.CANCELLED == "cancelled"

    def test_task_status_iteration(self):
        """Test iterating over task statuses."""
        statuses = list(TaskStatus)
        assert len(statuses) == 6
        assert TaskStatus.PENDING in statuses
        assert TaskStatus.COMPLETED in statuses
        assert TaskStatus.FAILED in statuses
