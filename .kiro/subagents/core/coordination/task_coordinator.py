"""
Task Coordinator for Kiro Parallel Subagents.

This module provides task distribution and coordination for specialized subagents.
It manages task submission, queueing with priority ordering, task assignment based
on specialization, and enforces concurrency limits to prevent resource exhaustion.

Requirements:
- 1.1: Task distribution based on specialization and workload
- 1.2: Automatic task progression after completion
- 1.3: Dependency resolution and ordering
- 1.4: Priority-based task queueing
- 1.5: Concurrency limit enforcement (max 5 subagents)
- 9.1: Configurable concurrency limits
"""

import asyncio
import time
import uuid
from typing import Dict, List, Optional, Set
from collections import defaultdict
import heapq
import logging

from ..models import Task, TaskType, TaskStatus, SubagentInfo, TaskResult
from .conflict_resolver import ConflictResolver

logger = logging.getLogger(__name__)


class TaskCoordinator:
    """
    Coordinates task distribution to specialized subagents.
    
    This class manages the task queue, assigns tasks to appropriate subagents based
    on specialization, enforces concurrency limits, and handles task dependencies.
    It uses a priority queue to ensure high-priority tasks are processed first when
    all subagents are busy.
    
    Attributes:
        _tasks: Dictionary mapping task IDs to Task objects
        _task_queue: Priority queue of pending tasks (priority, task_id)
        _active_subagents: Dictionary mapping subagent IDs to SubagentInfo
        _max_concurrent: Maximum number of concurrent subagents
        _conflict_resolver: ConflictResolver for file lock management
        _task_dependencies: Dictionary mapping task IDs to sets of dependency task IDs
        _dependent_tasks: Dictionary mapping task IDs to sets of tasks that depend on them
        _completed_tasks: Set of completed task IDs
        _failed_tasks: Set of failed task IDs
        _coordinator_lock: Asyncio lock for thread-safe operations
    """
    
    def __init__(
        self,
        max_concurrent: int = 5,
        conflict_resolver: Optional[ConflictResolver] = None
    ):
        """
        Initialize the TaskCoordinator.
        
        Args:
            max_concurrent: Maximum number of concurrent subagents (default: 5)
            conflict_resolver: ConflictResolver instance (creates new one if None)
        
        Validates:
            Requirements 1.5, 9.1 - Concurrency limit enforcement
        """
        self._tasks: Dict[str, Task] = {}
        self._task_queue: List[tuple] = []  # Priority queue: (-priority, created_at, task_id)
        self._active_subagents: Dict[str, SubagentInfo] = {}
        self._max_concurrent = max_concurrent
        self._conflict_resolver = conflict_resolver or ConflictResolver()
        
        # Dependency tracking
        self._task_dependencies: Dict[str, Set[str]] = {}  # task_id -> set of dependency task IDs
        self._dependent_tasks: Dict[str, Set[str]] = defaultdict(set)  # task_id -> set of tasks that depend on it
        self._completed_tasks: Set[str] = set()
        self._failed_tasks: Set[str] = set()
        
        # Thread safety
        self._coordinator_lock = asyncio.Lock()
    
    async def submit_task(
        self,
        task_type: TaskType,
        description: str,
        files: List[str],
        dependencies: Optional[List[str]] = None,
        priority: int = 0
    ) -> str:
        """
        Submit a new task to the coordination system.
        
        This method creates a new task and adds it to the queue. If the task has
        dependencies, it will not be assigned until all dependencies are satisfied.
        Tasks are queued in priority order when all subagents are busy.
        
        Args:
            task_type: Type of task (implementation, testing, documentation, refactoring)
            description: Detailed task description
            files: List of files that will be modified
            dependencies: List of task IDs that must complete first
            priority: Task priority (higher = more urgent, default: 0)
        
        Returns:
            Unique task identifier
        
        Validates:
            Requirements 1.1, 1.4 - Task submission and priority queueing
        """
        async with self._coordinator_lock:
            return await self._submit_task_unlocked(
                task_type,
                description,
                files,
                dependencies,
                priority
            )

    async def _submit_task_unlocked(
        self,
        task_type: TaskType,
        description: str,
        files: List[str],
        dependencies: Optional[List[str]] = None,
        priority: int = 0
    ) -> str:
        """Internal version of submit_task without lock acquisition."""
        # Generate unique task ID
        task_id = f"task-{uuid.uuid4().hex[:8]}"
        
        # Create task object
        task = Task(
            id=task_id,
            type=task_type,
            description=description,
            files=files,
            dependencies=dependencies or [],
            priority=priority,
            status=TaskStatus.PENDING,
            created_at=time.time()
        )
        
        # Store task
        self._tasks[task_id] = task
        
        # Track dependencies
        if dependencies:
            self._task_dependencies[task_id] = set(dependencies)
            for dep_id in dependencies:
                self._dependent_tasks[dep_id].add(task_id)
        
        # Check if task can be queued immediately
        if await self._can_queue_task(task):
            await self._queue_task(task)
        
        return task_id
    
    async def get_task_status(self, task_id: str) -> Optional[Task]:
        """
        Get current status of a task.
        
        Args:
            task_id: ID of the task to query
        
        Returns:
            Task object if found, None otherwise
        """
        async with self._coordinator_lock:
            return self._tasks.get(task_id)
    
    async def cancel_task(self, task_id: str) -> bool:
        """
        Cancel a pending or in-progress task.
        
        This method cancels a task if it's still pending or queued. Tasks that are
        already in progress cannot be cancelled (they must complete or fail).
        
        Args:
            task_id: ID of the task to cancel
        
        Returns:
            True if task was cancelled, False if task not found or cannot be cancelled
        """
        async with self._coordinator_lock:
            task = self._tasks.get(task_id)
            if not task:
                return False
            
            # Can only cancel pending or queued tasks
            if task.status not in [TaskStatus.PENDING, TaskStatus.QUEUED]:
                return False
            
            # Update task status
            task.status = TaskStatus.CANCELLED
            task.completed_at = time.time()
            
            # Remove from queue if present
            self._task_queue = [
                item for item in self._task_queue
                if item[2] != task_id
            ]
            heapq.heapify(self._task_queue)
            
            return True
    
    async def get_active_subagents(self) -> List[SubagentInfo]:
        """
        Get list of currently active subagents and their tasks.
        
        Returns:
            List of SubagentInfo objects for all active subagents
        """
        async with self._coordinator_lock:
            return list(self._active_subagents.values())
    
    async def set_concurrency_limit(self, max_concurrent: int) -> None:
        """
        Set maximum number of concurrent subagents.
        
        Args:
            max_concurrent: New maximum concurrent subagents limit
        
        Validates:
            Requirements 9.1 - Configurable concurrency limits
        """
        async with self._coordinator_lock:
            self._max_concurrent = max_concurrent
    
    async def get_concurrency_limit(self) -> int:
        """
        Get current maximum number of concurrent subagents.
        
        Returns:
            Current concurrency limit
        """
        return self._max_concurrent
    
    async def register_subagent(
        self,
        subagent_id: str,
        specialization: str
    ) -> bool:
        """
        Register a new subagent with the coordinator.
        
        This method adds a subagent to the active pool. If the concurrency limit
        is reached, the registration will fail.
        
        Args:
            subagent_id: Unique identifier for the subagent
            specialization: Type of tasks this subagent handles
        
        Returns:
            True if registration successful, False if concurrency limit reached
        
        Validates:
            Requirements 1.5 - Concurrency limit enforcement
        """
        async with self._coordinator_lock:
            # Check concurrency limit
            if len(self._active_subagents) >= self._max_concurrent:
                return False
            
            # Create subagent info
            subagent_info = SubagentInfo(
                subagent_id=subagent_id,
                specialization=specialization,
                status="idle",
                started_at=time.time()
            )
            
            self._active_subagents[subagent_id] = subagent_info
            
            return True
    
    async def unregister_subagent(self, subagent_id: str) -> bool:
        """
        Unregister a subagent from the coordinator.
        
        This method removes a subagent from the active pool and releases any
        locks it holds. If the subagent has a task in progress, the task is
        marked as failed and made available for retry.
        
        Args:
            subagent_id: ID of the subagent to unregister
        
        Returns:
            True if unregistration successful, False if subagent not found
        """
        async with self._coordinator_lock:
            subagent_info = self._active_subagents.get(subagent_id)
            if not subagent_info:
                return False
            
            # If subagent has a task in progress, mark it as failed
            if subagent_info.current_task:
                task = self._tasks.get(subagent_info.current_task)
                if task and task.status == TaskStatus.IN_PROGRESS:
                    task.status = TaskStatus.FAILED
                    task.error_message = "Subagent unregistered while task in progress"
                    task.completed_at = time.time()
                    task.retry_count += 1
                    self._failed_tasks.add(task.id)
                    
                    # Make task available for retry if under retry limit
                    if task.retry_count < 3:
                        await self._queue_task(task)
            
            # Release all locks held by this subagent
            await self._conflict_resolver.release_locks(subagent_id)
            
            # Remove from active subagents
            del self._active_subagents[subagent_id]
            
            return True
    
    async def claim_task(
        self,
        subagent_id: str,
        specialization: str
    ) -> Optional[Task]:
        """
        Claim the next available task for a subagent.
        
        This method finds the highest-priority task that matches the subagent's
        specialization and has no file conflicts. The task is atomically assigned
        to the subagent.
        
        Args:
            subagent_id: ID of the subagent claiming a task
            specialization: Type of tasks this subagent can handle
        
        Returns:
            Task object if a compatible task is available, None otherwise
        
        Validates:
            Requirements 1.1, 1.2 - Task assignment based on specialization
        """
        async with self._coordinator_lock:
            # Verify subagent is registered
            subagent_info = self._active_subagents.get(subagent_id)
            if not subagent_info:
                return None
            
            # Find highest-priority compatible task
            compatible_tasks = []
            
            for priority, created_at, task_id in self._task_queue:
                task = self._tasks.get(task_id)
                if not task or task.status != TaskStatus.QUEUED:
                    continue
                
                # Check specialization match
                if task.type.value != specialization:
                    continue
                
                # Check if task can be executed (no file conflicts)
                can_execute, reason = await self._conflict_resolver.can_execute_task(
                    task, subagent_id
                )
                
                if can_execute:
                    compatible_tasks.append((priority, created_at, task_id, task))
            
            if not compatible_tasks:
                return None
            
            # Get highest-priority task (most negative priority value = highest priority)
            compatible_tasks.sort()
            _, _, task_id, task = compatible_tasks[0]
            
            # Acquire locks on task files
            success = await self._conflict_resolver.acquire_locks(
                subagent_id,
                task.files,
                timeout=0.1  # Quick check, should succeed since we verified no conflicts
            )
            
            if not success:
                # Race condition - another subagent acquired locks
                return None
            
            # Assign task to subagent
            task.status = TaskStatus.IN_PROGRESS
            task.assigned_to = subagent_id
            task.started_at = time.time()
            
            # Update subagent info
            subagent_info.status = "working"
            subagent_info.current_task = task_id
            
            # Remove from queue
            self._task_queue = [
                item for item in self._task_queue
                if item[2] != task_id
            ]
            heapq.heapify(self._task_queue)
            
            return task
    
    async def complete_task(
        self,
        task_id: str,
        result: TaskResult
    ) -> bool:
        """
        Mark a task as completed and process follow-up actions.
        
        This method updates the task status, releases locks, updates subagent info,
        checks if any dependent tasks can now be queued, and automatically assigns
        the next compatible task to the now-idle subagent.
        
        Additionally, if the completed task is an implementation task, this method
        automatically creates a corresponding testing task for the Testing_Agent.
        
        Args:
            task_id: ID of the completed task
            result: TaskResult containing completion details
        
        Returns:
            True if task was marked complete, False if task not found or not in progress
        
        Validates:
            Requirements 1.2, 1.3, 6.3 - Automatic task progression, dependency resolution,
            and automatic testing task creation
        """
        async with self._coordinator_lock:
            task = self._tasks.get(task_id)
            if not task or task.status != TaskStatus.IN_PROGRESS:
                return False
            
            # Store subagent info before updating task
            subagent_id = task.assigned_to
            subagent_specialization = None
            
            # Update task status
            task.status = TaskStatus.COMPLETED
            task.completed_at = time.time()
            self._completed_tasks.add(task_id)
            
            # Release locks
            if subagent_id:
                await self._conflict_resolver.release_locks(subagent_id)
                
                # Update subagent info
                subagent_info = self._active_subagents.get(subagent_id)
                if subagent_info:
                    subagent_info.status = "idle"
                    subagent_info.current_task = None
                    subagent_info.tasks_completed += 1
                    subagent_specialization = subagent_info.specialization
            
            # Automatic testing task creation for implementation tasks
            # Implements Requirement 6.3 - automatic testing task creation
            if task.type == TaskType.IMPLEMENTATION:
                testing_task_id = await self._create_testing_task_for_implementation(task, result)
                if testing_task_id:
                    result.follow_up_tasks.append(testing_task_id)
            
            # Check if any dependent tasks can now be queued
            if task_id in self._dependent_tasks:
                for dependent_id in self._dependent_tasks[task_id]:
                    dependent_task = self._tasks.get(dependent_id)
                    if dependent_task and await self._can_queue_task(dependent_task):
                        await self._queue_task(dependent_task)
            
            # Submit follow-up tasks if any
            for follow_up_id in result.follow_up_tasks:
                # Follow-up tasks should already be submitted via submit_task
                # This is just for tracking
                pass
            
            # Automatic task progression: Try to assign next compatible task to this subagent
            # This implements Requirement 1.2 - automatic task assignment after completion
            if subagent_id and subagent_specialization:
                next_task = await self._find_next_compatible_task(
                    subagent_id, 
                    subagent_specialization
                )
                
                if next_task:
                    # Automatically assign the next task
                    await self._assign_task_to_subagent(
                        next_task,
                        subagent_id,
                        subagent_specialization
                    )
            
            return True
    
    async def fail_task(
        self,
        task_id: str,
        error_message: str
    ) -> bool:
        """
        Mark a task as failed and handle retry logic.
        
        This method updates the task status, releases locks, updates subagent info,
        queues the task for retry if under the retry limit (3 attempts), and
        automatically assigns the next compatible task to the now-idle subagent.
        
        Args:
            task_id: ID of the failed task
            error_message: Description of the failure
        
        Returns:
            True if task was marked failed, False if task not found or not in progress
        
        Validates:
            Requirements 1.2, 7.2, 7.3 - Automatic progression, task retry, and escalation
        """
        async with self._coordinator_lock:
            task = self._tasks.get(task_id)
            if not task or task.status != TaskStatus.IN_PROGRESS:
                return False
            
            # Store subagent info before updating task
            subagent_id = task.assigned_to
            subagent_specialization = None
            
            # Update task status
            task.status = TaskStatus.FAILED
            task.error_message = error_message
            task.completed_at = time.time()
            task.retry_count += 1
            self._failed_tasks.add(task_id)
            
            # Release locks
            if subagent_id:
                await self._conflict_resolver.release_locks(subagent_id)
                
                # Update subagent info
                subagent_info = self._active_subagents.get(subagent_id)
                if subagent_info:
                    subagent_info.status = "idle"
                    subagent_info.current_task = None
                    subagent_info.tasks_failed += 1
                    subagent_specialization = subagent_info.specialization
            
            # Queue for retry if under limit
            if task.retry_count < 3:
                # Reset status for retry
                task.status = TaskStatus.PENDING
                task.assigned_to = None
                task.started_at = None
                task.completed_at = None
                
                # Re-queue the task
                if await self._can_queue_task(task):
                    await self._queue_task(task)
            else:
                # Escalate to user after 3 failures
                # This would trigger a notification in a real system
                pass
            
            # Automatic task progression: Try to assign next compatible task to this subagent
            # This implements Requirement 1.2 - automatic task assignment after completion/failure
            if subagent_id and subagent_specialization:
                next_task = await self._find_next_compatible_task(
                    subagent_id, 
                    subagent_specialization
                )
                
                if next_task:
                    # Automatically assign the next task
                    await self._assign_task_to_subagent(
                        next_task,
                        subagent_id,
                        subagent_specialization
                    )
            
            return True
    
    async def get_pending_tasks(self) -> List[Task]:
        """
        Get all pending tasks (not yet queued due to dependencies).
        
        Returns:
            List of tasks with PENDING status
        """
        async with self._coordinator_lock:
            return [
                task for task in self._tasks.values()
                if task.status == TaskStatus.PENDING
            ]
    
    async def get_queued_tasks(self) -> List[Task]:
        """
        Get all queued tasks (ready for assignment).
        
        Returns:
            List of tasks with QUEUED status, sorted by priority
        """
        async with self._coordinator_lock:
            queued_task_ids = [item[2] for item in self._task_queue]
            tasks = [
                self._tasks[task_id] for task_id in queued_task_ids
                if task_id in self._tasks and self._tasks[task_id].status == TaskStatus.QUEUED
            ]
            # Sort by priority (descending) and creation time (ascending)
            tasks.sort(key=lambda t: (-t.priority, t.created_at))
            return tasks
    
    async def get_in_progress_tasks(self) -> List[Task]:
        """
        Get all tasks currently being executed.
        
        Returns:
            List of tasks with IN_PROGRESS status
        """
        async with self._coordinator_lock:
            return [
                task for task in self._tasks.values()
                if task.status == TaskStatus.IN_PROGRESS
            ]
    
    async def get_completed_tasks(self) -> List[Task]:
        """
        Get all completed tasks.
        
        Returns:
            List of tasks with COMPLETED status
        """
        async with self._coordinator_lock:
            return [
                task for task in self._tasks.values()
                if task.status == TaskStatus.COMPLETED
            ]
    
    async def get_failed_tasks(self) -> List[Task]:
        """
        Get all failed tasks (exceeded retry limit).
        
        Returns:
            List of tasks with FAILED status and retry_count >= 3
        """
        async with self._coordinator_lock:
            return [
                task for task in self._tasks.values()
                if task.status == TaskStatus.FAILED and task.retry_count >= 3
            ]
    
    async def has_pending_tasks(self) -> bool:
        """
        Check if there are any tasks pending or queued.
        
        Returns:
            True if there are pending or queued tasks
        """
        async with self._coordinator_lock:
            return any(
                task.status in [TaskStatus.PENDING, TaskStatus.QUEUED]
                for task in self._tasks.values()
            )
    
    async def get_task_count(self) -> Dict[str, int]:
        """
        Get count of tasks by status.
        
        Returns:
            Dictionary mapping status names to counts
        """
        async with self._coordinator_lock:
            counts = {
                "pending": 0,
                "queued": 0,
                "in_progress": 0,
                "completed": 0,
                "failed": 0,
                "cancelled": 0
            }
            
            for task in self._tasks.values():
                status_key = task.status.value
                if status_key in counts:
                    counts[status_key] += 1
            
            return counts
    
    async def _can_queue_task(self, task: Task) -> bool:
        """
        Check if a task can be queued (all dependencies satisfied).
        
        Args:
            task: Task to check
        
        Returns:
            True if task can be queued, False if dependencies not satisfied
        
        Validates:
            Requirements 1.3, 8.2 - Dependency resolution
        """
        # Check if task has dependencies
        if task.id not in self._task_dependencies:
            return True
        
        dependencies = self._task_dependencies[task.id]
        
        # Check if all dependencies are completed
        for dep_id in dependencies:
            if dep_id not in self._completed_tasks:
                return False
        
        return True
    
    async def _queue_task(self, task: Task) -> None:
        """
        Add a task to the priority queue.
        
        This method updates the task status to QUEUED and adds it to the priority
        queue. Tasks are ordered by priority (higher first) and creation time
        (earlier first) for tie-breaking.
        
        Args:
            task: Task to queue
        
        Validates:
            Requirements 1.4 - Priority-based queue ordering
        """
        task.status = TaskStatus.QUEUED
        
        # Add to priority queue
        # Use negative priority for max-heap behavior (higher priority first)
        # Use created_at for tie-breaking (earlier tasks first)
        heapq.heappush(
            self._task_queue,
            (-task.priority, task.created_at, task.id)
        )
    
    async def _find_next_compatible_task(
        self,
        subagent_id: str,
        specialization: str
    ) -> Optional[Task]:
        """
        Find the next compatible task for a subagent without claiming it.
        
        This method searches the task queue for the highest-priority task that:
        1. Matches the subagent's specialization
        2. Has no file conflicts with currently locked files
        
        Args:
            subagent_id: ID of the subagent looking for work
            specialization: Type of tasks this subagent can handle
        
        Returns:
            Task object if a compatible task is found, None otherwise
        
        Validates:
            Requirements 1.1, 1.2 - Specialization-based routing and automatic progression
        """
        # Find highest-priority compatible task
        for priority, created_at, task_id in self._task_queue:
            task = self._tasks.get(task_id)
            if not task or task.status != TaskStatus.QUEUED:
                continue
            
            # Check specialization match
            if task.type.value != specialization:
                continue
            
            # Check if task can be executed (no file conflicts)
            can_execute, reason = await self._conflict_resolver.can_execute_task(
                task, subagent_id
            )
            
            if can_execute:
                return task
        
        return None
    
    async def _assign_task_to_subagent(
        self,
        task: Task,
        subagent_id: str,
        specialization: str
    ) -> bool:
        """
        Assign a task to a specific subagent.
        
        This method handles the complete task assignment process:
        1. Acquire locks on task files
        2. Update task status to IN_PROGRESS
        3. Update subagent status to working
        4. Remove task from queue
        
        Args:
            task: Task to assign
            subagent_id: ID of the subagent to assign to
            specialization: Specialization of the subagent (for validation)
        
        Returns:
            True if assignment successful, False if lock acquisition failed
        
        Validates:
            Requirements 1.1, 1.2 - Task assignment and automatic progression
        """
        # Verify specialization match
        if task.type.value != specialization:
            return False
        
        # Acquire locks on task files
        success = await self._conflict_resolver.acquire_locks(
            subagent_id,
            task.files,
            timeout=0.1  # Quick check, should succeed since we verified no conflicts
        )
        
        if not success:
            # Race condition - another subagent acquired locks
            return False
        
        # Assign task to subagent
        task.status = TaskStatus.IN_PROGRESS
        task.assigned_to = subagent_id
        task.started_at = time.time()
        
        # Update subagent info
        subagent_info = self._active_subagents.get(subagent_id)
        if subagent_info:
            subagent_info.status = "working"
            subagent_info.current_task = task.id
        
        # Remove from queue
        self._task_queue = [
            item for item in self._task_queue
            if item[2] != task.id
        ]
        heapq.heapify(self._task_queue)
        
        return True
    
    async def _create_testing_task_for_implementation(
        self,
        implementation_task: Task,
        result: TaskResult
    ) -> Optional[str]:
        """
        Create a testing task for a completed implementation task.
        
        This method automatically generates a testing task when an implementation
        task completes successfully. The testing task will:
        - Test the code generated by the implementation task
        - Have the implementation task as a dependency (already completed)
        - Target the same files (test files derived from implementation files)
        - Have the same priority as the implementation task
        
        Args:
            implementation_task: The completed implementation task
            result: TaskResult containing files modified by implementation
        
        Returns:
            Task ID of the created testing task, or None if creation failed
        
        Validates:
            Requirement 6.3 - Automatic testing task creation after implementation
        """
        try:
            # Generate test file paths from implementation files
            test_files = []
            for file_path in result.files_modified:
                if file_path.endswith('.py'):
                    # Convert implementation file to test file path
                    # e.g., core/services/auth_service.py -> tests/test_auth_service.py
                    
                    from pathlib import Path
                    path = Path(file_path)
                    
                    # Determine test directory based on file location
                    # Generic heuristic: if in a 'core' or '.core' directory, tests are in root 'tests'
                    if 'core' in path.parts or '.core' in path.parts:
                        test_dir = 'tests'
                    else:
                        # Default to tests/ in same directory
                        test_dir = str(path.parent / 'tests')
                    
                    # Generate test file name
                    test_file_name = f"test_{path.name}"
                    test_file_path = f"{test_dir}/{test_file_name}"
                    test_files.append(test_file_path)
            
            if not test_files:
                # No Python files to test
                return None
            
            # Create testing task description
            description = (
                f"Write tests for implementation task: {implementation_task.description}\n\n"
                f"Files to test: {', '.join(result.files_modified)}\n"
                f"Test files to create: {', '.join(test_files)}\n\n"
                f"Requirements:\n"
                f"- Write unit tests for specific examples and edge cases\n"
                f"- Write property-based tests for universal properties\n"
                f"- Ensure all tests pass before completing the task\n"
                f"- Follow Studio Mode testing conventions"
            )
            
            # Submit testing task
            testing_task_id = await self._submit_task_unlocked(
                task_type=TaskType.TESTING,
                description=description,
                files=test_files,
                dependencies=[implementation_task.id],  # Depends on completed implementation
                priority=implementation_task.priority  # Same priority as implementation
            )
            
            return testing_task_id
        
        except Exception as e:
            # Log error but don't fail the implementation task completion
            import logging
            logger = logging.getLogger(__name__)
            logger.error(
                f"Failed to create testing task for implementation {implementation_task.id}: {e}",
                exc_info=True
            )
            return None
    
    @property
    def conflict_resolver(self) -> ConflictResolver:
        """Get the underlying ConflictResolver instance."""
        return self._conflict_resolver
