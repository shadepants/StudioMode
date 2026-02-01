"""
Core data models for the Kiro Parallel Subagents system.

This module defines all data structures used throughout the parallel subagent system,
including tasks, file locks, subagent information, and task results.
"""

from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field
import time


class TaskType(str, Enum):
    """Types of tasks that can be assigned to specialized subagents."""
    IMPLEMENTATION = "implementation"
    TESTING = "testing"
    DOCUMENTATION = "documentation"
    REFACTORING = "refactoring"


class TaskStatus(str, Enum):
    """Status values for task lifecycle."""
    PENDING = "pending"
    QUEUED = "queued"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class Task(BaseModel):
    """
    Represents a development task to be executed by a specialized subagent.
    
    Attributes:
        id: Unique task identifier
        type: Type of task (implementation, testing, documentation, refactoring)
        description: Detailed task description
        files: List of file paths that will be modified
        dependencies: List of task IDs that must complete before this task
        priority: Task priority (higher = more urgent)
        status: Current task status
        assigned_to: Subagent ID currently assigned to this task
        created_at: Unix timestamp when task was created
        started_at: Unix timestamp when task execution started
        completed_at: Unix timestamp when task completed
        retry_count: Number of times this task has been retried
        error_message: Error message if task failed
    """
    id: str
    type: TaskType
    description: str
    files: List[str] = Field(default_factory=list)
    dependencies: List[str] = Field(default_factory=list)
    priority: int = 0
    status: TaskStatus = TaskStatus.PENDING
    assigned_to: Optional[str] = None
    created_at: float = Field(default_factory=time.time)
    started_at: Optional[float] = None
    completed_at: Optional[float] = None
    retry_count: int = 0
    error_message: Optional[str] = None


class FileLock(BaseModel):
    """
    Represents a lock on a file to prevent concurrent modifications.
    
    Attributes:
        file_path: Path to the locked file
        locked_by: Subagent ID that holds the lock
        locked_at: Unix timestamp when lock was acquired
        expires_at: Unix timestamp when lock expires (for timeout-based expiration)
    """
    file_path: str
    locked_by: str
    locked_at: float = Field(default_factory=time.time)
    expires_at: float


class SubagentInfo(BaseModel):
    """
    Information about an active subagent.
    
    Attributes:
        subagent_id: Unique subagent identifier
        specialization: Type of tasks this subagent handles
        status: Current subagent status (idle, working, error)
        current_task: ID of task currently being executed
        tasks_completed: Number of tasks successfully completed
        tasks_failed: Number of tasks that failed
        started_at: Unix timestamp when subagent started
    """
    subagent_id: str
    specialization: str
    status: str = "idle"  # idle, working, error
    current_task: Optional[str] = None
    tasks_completed: int = 0
    tasks_failed: int = 0
    started_at: float = Field(default_factory=time.time)


class TaskResult(BaseModel):
    """
    Result of a completed task execution.
    
    Attributes:
        task_id: ID of the completed task
        status: Final task status (completed or failed)
        files_modified: List of file paths that were modified
        duration: Task execution duration in seconds
        error_message: Error message if task failed
        follow_up_tasks: IDs of tasks created as follow-up work
    """
    task_id: str
    status: TaskStatus
    files_modified: List[str] = Field(default_factory=list)
    duration: float
    error_message: Optional[str] = None
    follow_up_tasks: List[str] = Field(default_factory=list)


class DeadlockInfo(BaseModel):
    """
    Information about a detected deadlock situation.
    
    Attributes:
        subagent_ids: List of subagent IDs involved in the deadlock
        file_paths: List of file paths involved in the deadlock
        detected_at: Unix timestamp when deadlock was detected
    """
    subagent_ids: List[str]
    file_paths: List[str]
    detected_at: float = Field(default_factory=time.time)
