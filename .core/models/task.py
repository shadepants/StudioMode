"""
Core Task Models
================
Shared models for task management.
"""

from enum import Enum
from dataclasses import dataclass, field
from typing import Optional, Dict, Any


class TaskStatus(str, Enum):
    """Status of a task in the lifecycle."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    TIMEOUT = "timeout"
    REVIEW = "review"


@dataclass
class Task:
    """Represents a task in the system."""
    id: str
    task_type: str
    description: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    status: TaskStatus = TaskStatus.PENDING
    timeout: Optional[int] = None

