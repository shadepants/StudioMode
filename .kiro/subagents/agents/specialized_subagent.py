"""
Specialized Subagent Base Class for Kiro Parallel Subagents.

This module provides the base class for all specialized subagents. It implements
the core task execution workflow including lock acquisition, progress reporting,
error handling, and Studio Mode context loading via adapters.

Requirements:
- 4.1: Studio Mode context awareness (via ContextProvider)
- 5.2: Progress reporting at regular intervals
- 7.1: Error resilience (graceful error handling without crashing)
"""

import asyncio
import time
import logging
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any
from pathlib import Path

try:
    from ..core.models import Task, TaskResult, TaskStatus
    from ..core.coordination.task_coordinator import TaskCoordinator
    from ..core.coordination.conflict_resolver import ConflictResolver
    from ..core.interfaces.context_provider import ContextProvider
    from ..core.interfaces.filesystem_adapter import FileSystemAdapter
    from ..core.interfaces.template_engine import TemplateEngine
except ImportError:
    # Fallback for direct execution
    import sys
    from pathlib import Path as PathLib
    sys.path.insert(0, str(PathLib(__file__).parent.parent))
    from core.models import Task, TaskResult, TaskStatus
    from core.coordination.task_coordinator import TaskCoordinator
    from core.coordination.conflict_resolver import ConflictResolver
    from core.interfaces.context_provider import ContextProvider
    from core.interfaces.filesystem_adapter import FileSystemAdapter
    from core.interfaces.template_engine import TemplateEngine


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)


class SpecializedSubagent(ABC):
    """
    Base class for all specialized subagents.
    
    This class provides the core infrastructure for executing tasks with conflict
    prevention, progress reporting, error handling, and Studio Mode context awareness.
    Subclasses must implement the _execute_task_logic method to provide specialized
    task execution behavior.
    
    Attributes:
        subagent_id: Unique identifier for this subagent instance
        specialization: Type of tasks this subagent handles
        coordinator: TaskCoordinator for task management
        conflict_resolver: ConflictResolver for file lock management
        context_provider: Adapter for loading context
        filesystem: Adapter for file operations
        template_engine: Adapter for code generation (optional)
        current_task: Task currently being executed (None if idle)
        context: Context loaded from provider
        logger: Logger instance for this subagent
        _progress_interval: Interval in seconds between progress reports (default: 30)
        _last_progress_time: Timestamp of last progress report
    """
    
    def __init__(
        self,
        subagent_id: str,
        specialization: str,
        coordinator: TaskCoordinator,
        conflict_resolver: ConflictResolver,
        context_provider: ContextProvider,
        filesystem: FileSystemAdapter,
        template_engine: Optional[TemplateEngine] = None,
        progress_interval: float = 30.0
    ):
        """
        Initialize the SpecializedSubagent.
        
        Args:
            subagent_id: Unique identifier for this subagent
            specialization: Type of tasks this subagent handles
            coordinator: TaskCoordinator instance for task management
            conflict_resolver: ConflictResolver instance for file locking
            context_provider: Adapter for loading context
            filesystem: Adapter for file operations
            template_engine: Adapter for code generation (optional)
            progress_interval: Seconds between progress reports (default: 30)
        
        Validates:
            Requirements 4.1, 5.2, 7.1 - Context loading, progress reporting, error handling
        """
        self.subagent_id = subagent_id
        self.specialization = specialization
        self.coordinator = coordinator
        self.conflict_resolver = conflict_resolver
        self.context_provider = context_provider
        self.filesystem = filesystem
        self.template_engine = template_engine
        
        self.current_task: Optional[Task] = None
        self.context: Dict[str, str] = {}
        self.logger = logging.getLogger(f"{__name__}.{subagent_id}")
        
        # Progress reporting
        self._progress_interval = progress_interval
        self._last_progress_time = 0.0
        
        self.logger.info(
            f"Initialized {specialization} subagent: {subagent_id}"
        )
    
    async def _load_context(self) -> None:
        """
        Load context from provider.
        
        This method loads the key steering files and other context using
        the injected ContextProvider.
        
        Validates:
            Requirements 4.1 - Studio Mode context awareness
        """
        try:
            self.context = await self.context_provider.load_context()
            self.logger.debug(f"Loaded context keys: {list(self.context.keys())}")
        except Exception as e:
            self.logger.error(f"Error loading context: {e}")
            self.context = {}
    
    async def execute_task(self, task: Task) -> TaskResult:
        """
        Execute a task with conflict prevention and error handling.
        
        This method implements the complete task execution workflow:
        1. Acquire locks on all files to be modified
        2. Load context (if not loaded)
        3. Execute specialized task logic (implemented by subclass)
        4. Validate results
        5. Release locks
        6. Report completion
        
        The method handles errors gracefully and ensures locks are always released,
        even if the task fails.
        
        Args:
            task: Task to execute
        
        Returns:
            TaskResult containing execution details
        
        Validates:
            Requirements 4.1, 5.2, 7.1 - Context awareness, progress reporting, error resilience
        """
        self.current_task = task
        start_time = time.time()
        files_modified: List[str] = []
        error_message: Optional[str] = None
        
        self.logger.info(
            f"Starting task {task.id}: {task.type.value} - {task.description[:50]}..."
        )
        
        try:
            # Step 1: Acquire locks on all files to be modified
            self.logger.debug(f"Acquiring locks on {len(task.files)} file(s)")
            
            # Analyze file dependencies to get complete list of files
            required_files = await self.conflict_resolver.analyze_file_dependencies(task)
            
            # Acquire locks with timeout
            locks_acquired = await self.conflict_resolver.acquire_locks(
                self.subagent_id,
                list(required_files),
                timeout=30.0
            )
            
            if not locks_acquired:
                error_message = f"Failed to acquire locks on required files: {list(required_files)}"
                self.logger.error(error_message)
                
                return TaskResult(
                    task_id=task.id,
                    status=TaskStatus.FAILED,
                    files_modified=[],
                    duration=time.time() - start_time,
                    error_message=error_message
                )
            
            self.logger.debug("Locks acquired successfully")
            
            # Step 2: Load context if needed
            if not self.context:
                await self._load_context()
            
            # Step 3: Report initial progress
            await self.report_progress("Task started, locks acquired", 0.1)
            
            # Step 4: Execute specialized task logic (implemented by subclass)
            self.logger.info("Executing task logic")
            files_modified = await self._execute_task_logic(task)
            
            # Step 5: Validate results (can be overridden by subclass)
            self.logger.debug("Validating results")
            validation_errors = await self._validate_results(task, files_modified)
            
            if validation_errors:
                error_message = f"Validation failed: {'; '.join(validation_errors)}"
                self.logger.error(error_message)
                
                return TaskResult(
                    task_id=task.id,
                    status=TaskStatus.FAILED,
                    files_modified=files_modified,
                    duration=time.time() - start_time,
                    error_message=error_message
                )
            
            # Step 6: Report completion progress
            await self.report_progress("Task completed successfully", 1.0)
            
            # Step 7: Create result
            duration = time.time() - start_time
            self.logger.info(
                f"Task {task.id} completed successfully in {duration:.2f}s, "
                f"modified {len(files_modified)} file(s)"
            )
            
            return TaskResult(
                task_id=task.id,
                status=TaskStatus.COMPLETED,
                files_modified=files_modified,
                duration=duration
            )
        
        except Exception as e:
            # Handle errors gracefully without crashing
            error_message = f"Task execution failed: {type(e).__name__}: {str(e)}"
            self.logger.exception(error_message)
            
            return TaskResult(
                task_id=task.id,
                status=TaskStatus.FAILED,
                files_modified=files_modified,
                duration=time.time() - start_time,
                error_message=error_message
            )
        
        finally:
            # Step 8: Always release locks, even if task failed
            try:
                await self.conflict_resolver.release_locks(self.subagent_id)
                self.logger.debug("Locks released")
            except Exception as e:
                self.logger.error(f"Error releasing locks: {e}")
            
            # Clear current task
            self.current_task = None
    
    @abstractmethod
    async def _execute_task_logic(self, task: Task) -> List[str]:
        """
        Execute the specialized task logic.
        
        This method must be implemented by subclasses to provide specialized
        behavior for different task types (implementation, testing, documentation, etc.).
        
        Args:
            task: Task to execute
        
        Returns:
            List of file paths that were modified
        
        Raises:
            Exception: If task execution fails
        """
        pass
    
    async def _validate_results(
        self,
        task: Task,
        files_modified: List[str]
    ) -> List[str]:
        """
        Validate task results.
        
        This method can be overridden by subclasses to provide specialized
        validation logic. The default implementation performs basic checks.
        
        Args:
            task: Task that was executed
            files_modified: List of files that were modified
        
        Returns:
            List of validation error messages (empty if validation passes)
        """
        errors = []
        
        # Check that at least some files were modified (unless task explicitly has no files)
        if task.files and not files_modified:
            errors.append("No files were modified, but task specified files to modify")
        
        # Note: We don't validate file existence here because:
        # 1. Files might be created in memory/buffers and not yet written
        # 2. Subclasses may handle file operations differently
        # 3. This allows for more flexible testing
        # Subclasses can override this method to add stricter validation
        
        return errors
    
    async def report_progress(
        self,
        message: str,
        progress: float = 0.0
    ) -> None:
        """
        Report progress to the system.
        
        This method reports progress updates at regular intervals to provide
        visibility into subagent activities. Progress is throttled to avoid
        excessive logging.
        
        Args:
            message: Progress message describing current activity
            progress: Progress value between 0.0 and 1.0 (0 = started, 1 = completed)
        
        Validates:
            Requirements 5.2 - Progress reporting at regular intervals
        """
        current_time = time.time()
        
        # Always report start (progress = 0) and completion (progress = 1)
        # For intermediate progress, throttle based on interval
        should_report = (
            progress == 0.0 or
            progress == 1.0 or
            (current_time - self._last_progress_time) >= self._progress_interval
        )
        
        if should_report:
            task_id = self.current_task.id if self.current_task else "none"
            
            self.logger.info(
                f"[Progress {progress*100:.0f}%] Task {task_id}: {message}"
            )
            
            self._last_progress_time = current_time
    
    async def handle_error(self, error: Exception) -> None:
        """
        Handle errors that occur during task execution.
        
        This method provides a centralized error handling mechanism. It logs
        the error and can be extended by subclasses to provide specialized
        error handling behavior.
        
        Args:
            error: Exception that occurred
        
        Validates:
            Requirements 7.1 - Error resilience
        """
        task_id = self.current_task.id if self.current_task else "none"
        
        self.logger.error(
            f"Error in task {task_id}: {type(error).__name__}: {str(error)}",
            exc_info=True
        )
        
        # Subclasses can override this method to provide specialized error handling
    
    def get_required_files(self, task: Task) -> List[str]:
        """
        Analyze task to determine which files will be modified.
        
        This method provides a simple implementation that returns the files
        explicitly specified in the task. Subclasses can override this to
        provide more sophisticated file dependency analysis.
        
        Args:
            task: Task to analyze
        
        Returns:
            List of file paths that will be modified
        """
        # Default implementation: return files specified in task
        # Subclasses can override to add implicit dependencies
        return list(task.files)
    
    def get_context(self, key: str) -> str:
        """
        Get Studio Mode context by key.
        
        Args:
            key: Context key (tech, structure, conventions, product)
        
        Returns:
            Context content as string, or empty string if key not found
        """
        return self.context.get(key, "")
    
    def has_context(self, key: str) -> bool:
        """
        Check if a context key is available.
        
        Args:
            key: Context key to check
        
        Returns:
            True if context is available, False otherwise
        """
        return key in self.context and bool(self.context[key])
    
    async def start(self) -> bool:
        """
        Start the subagent and register with the coordinator.
        
        Returns:
            True if registration successful, False if concurrency limit reached
        """
        success = await self.coordinator.register_subagent(
            self.subagent_id,
            self.specialization
        )
        
        if success:
            self.logger.info(f"Subagent {self.subagent_id} registered successfully")
        else:
            self.logger.warning(
                f"Failed to register subagent {self.subagent_id}: "
                "concurrency limit reached"
            )
        
        return success
    
    async def stop(self) -> bool:
        """
        Stop the subagent and unregister from the coordinator.
        
        Returns:
            True if unregistration successful, False if subagent not found
        """
        success = await self.coordinator.unregister_subagent(self.subagent_id)
        
        if success:
            self.logger.info(f"Subagent {self.subagent_id} unregistered successfully")
        else:
            self.logger.warning(f"Failed to unregister subagent {self.subagent_id}")
        
        return success
    
    async def run(self, poll_interval: float = 1.0) -> None:
        """
        Run the subagent in a polling loop.
        
        This method continuously polls the coordinator for tasks, executes them,
        and reports results. It runs until stopped externally.
        
        Args:
            poll_interval: Seconds to wait between polling attempts (default: 1.0)
        """
        self.logger.info(f"Starting polling loop with interval {poll_interval}s")
        
        while True:
            try:
                # Claim next available task
                task = await self.coordinator.claim_task(
                    self.subagent_id,
                    self.specialization
                )
                
                if task:
                    # Execute task
                    result = await self.execute_task(task)
                    
                    # Report result to coordinator
                    if result.status == TaskStatus.COMPLETED:
                        await self.coordinator.complete_task(task.id, result)
                    else:
                        await self.coordinator.fail_task(
                            task.id,
                            result.error_message or "Unknown error"
                        )
                else:
                    # No tasks available, wait before polling again
                    await asyncio.sleep(poll_interval)
            
            except asyncio.CancelledError:
                # Graceful shutdown
                self.logger.info("Polling loop cancelled, shutting down")
                break
            
            except Exception as e:
                # Handle errors gracefully without crashing
                self.logger.exception(f"Error in polling loop: {e}")
                await asyncio.sleep(poll_interval)
    
    def __repr__(self) -> str:
        """Return string representation of the subagent."""
        return (
            f"<{self.__class__.__name__} "
            f"id={self.subagent_id} "
            f"specialization={self.specialization} "
            f"current_task={self.current_task.id if self.current_task else None}>"
        )
