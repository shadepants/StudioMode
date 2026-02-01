"""
Progress Tracker for Kiro Parallel Subagents.

This module provides progress tracking and reporting for specialized subagents.
It collects progress updates, aggregates metrics (tasks completed, files modified,
errors), and implements structured logging for audit trails and monitoring.

Requirements:
- 5.1: Log task assignments with timestamp and subagent identifier
- 5.2: Report progress updates at regular intervals
- 5.3: Log task completion status, duration, and files modified
- 5.4: Log error details and mark tasks as failed
"""

import asyncio
import logging
import time
from typing import Dict, List, Optional, Set
from collections import defaultdict
from dataclasses import dataclass, field

from ..models import Task, TaskStatus, TaskResult, SubagentInfo


@dataclass
class ProgressMetrics:
    """
    Aggregated metrics for progress tracking.
    
    Attributes:
        tasks_started: Total number of tasks started
        tasks_completed: Total number of tasks completed successfully
        tasks_failed: Total number of tasks that failed
        files_modified: Set of all file paths that have been modified
        total_duration: Total execution time across all completed tasks (seconds)
        errors_by_type: Dictionary mapping error types to counts
        tasks_by_subagent: Dictionary mapping subagent IDs to task counts
        last_update: Unix timestamp of last metrics update
    """
    tasks_started: int = 0
    tasks_completed: int = 0
    tasks_failed: int = 0
    files_modified: Set[str] = field(default_factory=set)
    total_duration: float = 0.0
    errors_by_type: Dict[str, int] = field(default_factory=lambda: defaultdict(int))
    tasks_by_subagent: Dict[str, Dict[str, int]] = field(
        default_factory=lambda: defaultdict(lambda: {"started": 0, "completed": 0, "failed": 0})
    )
    last_update: float = field(default_factory=time.time)


@dataclass
class ProgressUpdate:
    """
    Individual progress update from a subagent.
    
    Attributes:
        subagent_id: ID of the subagent reporting progress
        task_id: ID of the task being worked on
        message: Progress message
        progress: Progress percentage (0.0 to 1.0)
        timestamp: Unix timestamp when update was created
    """
    subagent_id: str
    task_id: str
    message: str
    progress: float
    timestamp: float = field(default_factory=time.time)


class ProgressTracker:
    """
    Tracks and reports progress for all subagent activities.
    
    This class collects progress updates from subagents, aggregates metrics
    across all activities, and provides structured logging for monitoring
    and audit trails. It maintains real-time statistics on task execution,
    file modifications, and error patterns.
    
    Attributes:
        _logger: Structured logger for progress events
        _metrics: Aggregated metrics across all subagent activities
        _progress_updates: Recent progress updates by task ID
        _active_tasks: Dictionary mapping task IDs to start times
        _tracker_lock: Asyncio lock for thread-safe operations
    """
    
    def __init__(self, logger_name: str = "kiro.subagents.progress"):
        """
        Initialize the ProgressTracker.
        
        Args:
            logger_name: Name for the structured logger (default: "kiro.subagents.progress")
        
        Validates:
            Requirements 5.1, 5.2, 5.3, 5.4 - Structured logging and progress tracking
        """
        # Set up structured logging
        self._logger = logging.getLogger(logger_name)
        if not self._logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
            handler.setFormatter(formatter)
            self._logger.addHandler(handler)
            self._logger.setLevel(logging.INFO)
        
        # Initialize metrics
        self._metrics = ProgressMetrics()
        
        # Track progress updates
        self._progress_updates: Dict[str, List[ProgressUpdate]] = defaultdict(list)
        
        # Track active tasks
        self._active_tasks: Dict[str, float] = {}  # task_id -> start_time
        
        # Thread safety
        self._tracker_lock = asyncio.Lock()
    
    async def log_task_start(
        self,
        task: Task,
        subagent_id: str
    ) -> None:
        """
        Log the start of a task assignment.
        
        This method records when a task is assigned to a subagent, including
        timestamp, subagent identifier, task ID, and task type. It updates
        metrics and creates a structured log entry.
        
        Args:
            task: Task being started
            subagent_id: ID of the subagent assigned to the task
        
        Validates:
            Requirement 5.1 - Log task assignments with timestamp and subagent identifier
        """
        async with self._tracker_lock:
            # Record start time
            self._active_tasks[task.id] = time.time()
            
            # Update metrics
            self._metrics.tasks_started += 1
            self._metrics.tasks_by_subagent[subagent_id]["started"] += 1
            self._metrics.last_update = time.time()
            
            # Structured logging
            self._logger.info(
                f"Task started: {task.id}",
                extra={
                    "event": "task_start",
                    "task_id": task.id,
                    "task_type": task.type.value,
                    "subagent_id": subagent_id,
                    "timestamp": time.time(),
                    "description": task.description,
                    "files": task.files,
                    "priority": task.priority
                }
            )
    
    async def log_progress_update(
        self,
        subagent_id: str,
        task_id: str,
        message: str,
        progress: float
    ) -> None:
        """
        Log a progress update from a subagent.
        
        This method records progress updates during task execution. Updates
        are stored for monitoring and logged with structured format.
        
        Args:
            subagent_id: ID of the subagent reporting progress
            task_id: ID of the task being worked on
            message: Progress message describing current activity
            progress: Progress percentage (0.0 to 1.0)
        
        Validates:
            Requirement 5.2 - Report progress updates at regular intervals
        """
        async with self._tracker_lock:
            # Create progress update
            update = ProgressUpdate(
                subagent_id=subagent_id,
                task_id=task_id,
                message=message,
                progress=progress
            )
            
            # Store update (keep last 10 updates per task)
            self._progress_updates[task_id].append(update)
            if len(self._progress_updates[task_id]) > 10:
                self._progress_updates[task_id].pop(0)
            
            # Update metrics
            self._metrics.last_update = time.time()
            
            # Structured logging
            self._logger.info(
                f"Progress update: {task_id} - {message}",
                extra={
                    "event": "progress_update",
                    "task_id": task_id,
                    "subagent_id": subagent_id,
                    "progress_message": message,
                    "progress": progress,
                    "timestamp": time.time()
                }
            )
    
    async def log_task_completion(
        self,
        task: Task,
        result: TaskResult,
        subagent_id: str
    ) -> None:
        """
        Log the completion of a task.
        
        This method records when a task completes successfully, including
        completion status, duration, files modified, and any follow-up tasks.
        It updates metrics and creates a structured log entry.
        
        Args:
            task: Completed task
            result: TaskResult containing completion details
            subagent_id: ID of the subagent that completed the task
        
        Validates:
            Requirement 5.3 - Log task completion status, duration, and files modified
        """
        async with self._tracker_lock:
            # Calculate duration
            start_time = self._active_tasks.get(task.id, time.time())
            duration = time.time() - start_time
            
            # Update metrics
            self._metrics.tasks_completed += 1
            self._metrics.tasks_by_subagent[subagent_id]["completed"] += 1
            self._metrics.total_duration += duration
            self._metrics.files_modified.update(result.files_modified)
            self._metrics.last_update = time.time()
            
            # Remove from active tasks
            if task.id in self._active_tasks:
                del self._active_tasks[task.id]
            
            # Structured logging
            self._logger.info(
                f"Task completed: {task.id}",
                extra={
                    "event": "task_completion",
                    "task_id": task.id,
                    "task_type": task.type.value,
                    "subagent_id": subagent_id,
                    "status": "completed",
                    "duration": duration,
                    "files_modified": result.files_modified,
                    "follow_up_tasks": result.follow_up_tasks,
                    "timestamp": time.time()
                }
            )
    
    async def log_task_failure(
        self,
        task: Task,
        error_message: str,
        subagent_id: str,
        error_type: Optional[str] = None
    ) -> None:
        """
        Log the failure of a task.
        
        This method records when a task fails, including error details,
        duration, and retry count. It updates metrics and creates a
        structured log entry.
        
        Args:
            task: Failed task
            error_message: Description of the failure
            subagent_id: ID of the subagent that encountered the failure
            error_type: Optional classification of the error (e.g., "timeout", "validation")
        
        Validates:
            Requirement 5.4 - Log error details and mark tasks as failed
        """
        async with self._tracker_lock:
            # Calculate duration
            start_time = self._active_tasks.get(task.id, time.time())
            duration = time.time() - start_time
            
            # Update metrics
            self._metrics.tasks_failed += 1
            self._metrics.tasks_by_subagent[subagent_id]["failed"] += 1
            
            # Track error type
            if error_type:
                self._metrics.errors_by_type[error_type] += 1
            else:
                self._metrics.errors_by_type["unknown"] += 1
            
            self._metrics.last_update = time.time()
            
            # Remove from active tasks
            if task.id in self._active_tasks:
                del self._active_tasks[task.id]
            
            # Structured logging
            self._logger.error(
                f"Task failed: {task.id} - {error_message}",
                extra={
                    "event": "task_failure",
                    "task_id": task.id,
                    "task_type": task.type.value,
                    "subagent_id": subagent_id,
                    "status": "failed",
                    "error_message": error_message,
                    "error_type": error_type or "unknown",
                    "retry_count": task.retry_count,
                    "duration": duration,
                    "timestamp": time.time()
                }
            )
    
    async def get_metrics(self) -> ProgressMetrics:
        """
        Get current aggregated metrics.
        
        Returns:
            ProgressMetrics object with current statistics
        """
        async with self._tracker_lock:
            # Return a copy to prevent external modification
            return ProgressMetrics(
                tasks_started=self._metrics.tasks_started,
                tasks_completed=self._metrics.tasks_completed,
                tasks_failed=self._metrics.tasks_failed,
                files_modified=self._metrics.files_modified.copy(),
                total_duration=self._metrics.total_duration,
                errors_by_type=dict(self._metrics.errors_by_type),
                tasks_by_subagent={
                    k: dict(v) for k, v in self._metrics.tasks_by_subagent.items()
                },
                last_update=self._metrics.last_update
            )
    
    async def get_progress_updates(
        self,
        task_id: str,
        limit: Optional[int] = None
    ) -> List[ProgressUpdate]:
        """
        Get progress updates for a specific task.
        
        Args:
            task_id: ID of the task to get updates for
            limit: Maximum number of updates to return (most recent first)
        
        Returns:
            List of ProgressUpdate objects, most recent first
        """
        async with self._tracker_lock:
            updates = self._progress_updates.get(task_id, [])
            
            # Return most recent updates first
            updates = list(reversed(updates))
            
            if limit:
                updates = updates[:limit]
            
            return updates
    
    async def get_active_task_count(self) -> int:
        """
        Get the number of currently active tasks.
        
        Returns:
            Count of tasks currently in progress
        """
        async with self._tracker_lock:
            return len(self._active_tasks)
    
    async def get_summary(self) -> Dict[str, any]:
        """
        Get a summary of all progress tracking data.
        
        Returns:
            Dictionary containing metrics summary, active task count, and statistics
        """
        async with self._tracker_lock:
            metrics = await self.get_metrics()
            
            # Calculate success rate
            total_finished = metrics.tasks_completed + metrics.tasks_failed
            success_rate = (
                metrics.tasks_completed / total_finished
                if total_finished > 0
                else 0.0
            )
            
            # Calculate average duration
            avg_duration = (
                metrics.total_duration / metrics.tasks_completed
                if metrics.tasks_completed > 0
                else 0.0
            )
            
            return {
                "tasks_started": metrics.tasks_started,
                "tasks_completed": metrics.tasks_completed,
                "tasks_failed": metrics.tasks_failed,
                "tasks_active": len(self._active_tasks),
                "success_rate": success_rate,
                "total_duration": metrics.total_duration,
                "average_duration": avg_duration,
                "files_modified_count": len(metrics.files_modified),
                "errors_by_type": dict(metrics.errors_by_type),
                "tasks_by_subagent": {
                    k: dict(v) for k, v in metrics.tasks_by_subagent.items()
                },
                "last_update": metrics.last_update
            }
    
    async def reset_metrics(self) -> None:
        """
        Reset all metrics and progress tracking data.
        
        This method clears all accumulated metrics and progress updates.
        Use with caution - typically only needed for testing or system restart.
        """
        async with self._tracker_lock:
            self._metrics = ProgressMetrics()
            self._progress_updates.clear()
            self._active_tasks.clear()
            
            self._logger.info(
                "Metrics reset",
                extra={
                    "event": "metrics_reset",
                    "timestamp": time.time()
                }
            )
