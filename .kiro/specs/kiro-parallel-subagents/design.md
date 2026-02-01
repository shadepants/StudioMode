# Design Document: Kiro Parallel Subagents

## Overview

This design specifies a parallel execution system for Kiro subagents that enables concurrent development work on the Studio Mode project. The system introduces specialized subagent types, a task coordination layer, and conflict prevention mechanisms to allow multiple AI agents to work simultaneously without interfering with each other.

The architecture extends Kiro's existing subagent infrastructure (general-task-execution, spec-task-execution, context-gatherer) with new specialized agents and a coordination layer that manages task distribution, file locking, and dependency resolution.

## Architecture

### High-Level Architecture

```mermaid
graph TD
    User[User/Kiro Main Agent] --> TC[Task Coordinator]
    TC --> TQ[Task Queue]
    TC --> CR[Conflict Resolver]
    
    TQ --> IA1[Implementation Agent 1]
    TQ --> IA2[Implementation Agent 2]
    TQ --> TA[Testing Agent]
    TQ --> DA[Documentation Agent]
    TQ --> RA[Refactoring Agent]
    
    IA1 --> FL[File Lock Manager]
    IA2 --> FL
    TA --> FL
    DA --> FL
    RA --> FL
    
    FL --> CR
    CR --> TC
    
    IA1 --> PT[Progress Tracker]
    IA2 --> PT
    TA --> PT
    DA --> PT
    RA --> PT
    
    PT --> User
```

### Component Responsibilities

**Task Coordinator**
- Receives task requests from the main Kiro agent
- Classifies tasks by type (implementation, testing, documentation, refactoring)
- Assigns tasks to appropriate specialized subagents
- Manages task dependencies and execution order
- Enforces concurrency limits (max 5 concurrent subagents)
- Handles task retries and failure escalation

**Conflict Resolver**
- Analyzes tasks to identify file dependencies
- Maintains file lock registry
- Prevents concurrent modifications to the same files
- Queues tasks that require locked files
- Releases locks when tasks complete

**File Lock Manager**
- Tracks which files are currently locked by which subagent
- Provides atomic lock acquisition and release operations
- Detects and reports potential deadlocks
- Implements timeout-based lock expiration

**Progress Tracker**
- Collects progress updates from all active subagents
- Aggregates metrics (tasks completed, files modified, errors encountered)
- Provides real-time status dashboard
- Logs all subagent activities for audit trail

**Specialized Subagents**
- Implementation Agent: Generates code following Studio Mode patterns
- Testing Agent: Writes unit tests and property-based tests
- Documentation Agent: Creates/updates documentation
- Refactoring Agent: Improves code quality without changing behavior

## Components and Interfaces

### Task Coordinator Interface

```python
class TaskCoordinator:
    """Coordinates task distribution to specialized subagents."""
    
    async def submit_task(
        self,
        task_type: TaskType,
        description: str,
        files: List[str],
        dependencies: List[str] = None,
        priority: int = 0
    ) -> TaskID:
        """
        Submit a new task to the coordination system.
        
        Args:
            task_type: Type of task (implementation, testing, documentation, refactoring)
            description: Detailed task description
            files: List of files that will be modified
            dependencies: List of task IDs that must complete first
            priority: Task priority (higher = more urgent)
            
        Returns:
            Unique task identifier
        """
        pass
    
    async def get_task_status(self, task_id: TaskID) -> TaskStatus:
        """Get current status of a task."""
        pass
    
    async def cancel_task(self, task_id: TaskID) -> bool:
        """Cancel a pending or in-progress task."""
        pass
    
    async def get_active_subagents(self) -> List[SubagentInfo]:
        """Get list of currently active subagents and their tasks."""
        pass
    
    async def set_concurrency_limit(self, max_concurrent: int) -> None:
        """Set maximum number of concurrent subagents."""
        pass
```

### Conflict Resolver Interface

```python
class ConflictResolver:
    """Prevents concurrent modifications to the same files."""
    
    async def acquire_locks(
        self,
        subagent_id: str,
        files: List[str],
        timeout: float = 30.0
    ) -> bool:
        """
        Attempt to acquire locks on specified files.
        
        Args:
            subagent_id: Identifier of the requesting subagent
            files: List of file paths to lock
            timeout: Maximum time to wait for locks (seconds)
            
        Returns:
            True if all locks acquired, False if timeout or conflict
        """
        pass
    
    async def release_locks(self, subagent_id: str) -> None:
        """Release all locks held by a subagent."""
        pass
    
    async def check_conflicts(
        self,
        files: List[str]
    ) -> Dict[str, str]:
        """
        Check which files are currently locked.
        
        Returns:
            Dictionary mapping locked files to subagent IDs
        """
        pass
    
    async def detect_deadlocks(self) -> List[DeadlockInfo]:
        """Detect circular lock dependencies."""
        pass
```

### Specialized Subagent Base Class

```python
class SpecializedSubagent:
    """Base class for all specialized subagents."""
    
    def __init__(
        self,
        subagent_id: str,
        specialization: str,
        coordinator: TaskCoordinator,
        conflict_resolver: ConflictResolver
    ):
        self.subagent_id = subagent_id
        self.specialization = specialization
        self.coordinator = coordinator
        self.conflict_resolver = conflict_resolver
        self.current_task = None
    
    async def execute_task(self, task: Task) -> TaskResult:
        """
        Execute a task with conflict prevention.
        
        Workflow:
        1. Acquire locks on all files to be modified
        2. Load Studio Mode context (steering files)
        3. Execute specialized task logic
        4. Validate results
        5. Release locks
        6. Report completion
        """
        pass
    
    async def report_progress(self, message: str, progress: float) -> None:
        """Report progress to the Progress Tracker."""
        pass
    
    async def handle_error(self, error: Exception) -> None:
        """Handle errors and report to coordinator."""
        pass
    
    def get_required_files(self, task: Task) -> List[str]:
        """Analyze task to determine which files will be modified."""
        pass
```

### Implementation Agent

```python
class ImplementationAgent(SpecializedSubagent):
    """Generates code following Studio Mode patterns."""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, specialization="implementation", **kwargs)
        self.context = self._load_studio_mode_context()
    
    def _load_studio_mode_context(self) -> Dict[str, str]:
        """Load Studio Mode steering files for context."""
        return {
            "tech": read_file(".kiro/steering/tech.md"),
            "structure": read_file(".kiro/steering/structure.md"),
            "conventions": read_file(".kiro/steering/Python-Conventions.md"),
            "product": read_file(".kiro/steering/product.md")
        }
    
    async def execute_task(self, task: Task) -> TaskResult:
        """
        Generate code following Studio Mode patterns.
        
        Steps:
        1. Acquire file locks
        2. Analyze task requirements
        3. Generate code using LLM with Studio Mode context
        4. Validate code (linting, type checking)
        5. Write files using Kiro tools (fsWrite, strReplace)
        6. Release locks
        7. Create follow-up testing task
        """
        pass
    
    def _validate_async_patterns(self, code: str) -> List[str]:
        """Ensure code follows async/await patterns."""
        pass
    
    def _validate_imports(self, code: str) -> List[str]:
        """Ensure imports follow conventions (from .core.config.settings)."""
        pass
    
    def _validate_service_structure(self, code: str) -> List[str]:
        """Ensure services inherit from BaseAgentService."""
        pass
```

### Testing Agent

```python
class TestingAgent(SpecializedSubagent):
    """Writes unit tests and property-based tests."""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, specialization="testing", **kwargs)
    
    async def execute_task(self, task: Task) -> TaskResult:
        """
        Write tests for specified functionality.
        
        Steps:
        1. Acquire file locks on test files
        2. Analyze code to be tested
        3. Generate unit tests for specific examples
        4. Generate property tests for universal properties
        5. Run tests to verify they pass
        6. Release locks
        """
        pass
    
    def _identify_testable_functions(self, code: str) -> List[str]:
        """Parse code to find functions that need tests."""
        pass
    
    def _generate_unit_tests(self, function: str) -> str:
        """Generate unit tests for specific examples."""
        pass
    
    def _generate_property_tests(self, function: str) -> str:
        """Generate property-based tests for universal properties."""
        pass
```

### Documentation Agent

```python
class DocumentationAgent(SpecializedSubagent):
    """Creates and updates documentation."""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, specialization="documentation", **kwargs)
    
    async def execute_task(self, task: Task) -> TaskResult:
        """
        Create or update documentation.
        
        Steps:
        1. Acquire file locks on documentation files
        2. Analyze code to document
        3. Generate docstrings, README updates, or guides
        4. Validate documentation format
        5. Release locks
        """
        pass
    
    def _generate_docstrings(self, code: str) -> str:
        """Generate Python docstrings following Google style."""
        pass
    
    def _update_readme(self, changes: List[str]) -> str:
        """Update README with new features or changes."""
        pass
```

### Refactoring Agent

```python
class RefactoringAgent(SpecializedSubagent):
    """Improves code quality without changing behavior."""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, specialization="refactoring", **kwargs)
    
    async def execute_task(self, task: Task) -> TaskResult:
        """
        Refactor code while preserving behavior.
        
        Steps:
        1. Acquire file locks
        2. Run existing tests to establish baseline
        3. Perform refactoring (extract functions, improve naming, etc.)
        4. Run tests again to verify behavior unchanged
        5. Release locks
        """
        pass
    
    def _extract_functions(self, code: str) -> str:
        """Extract repeated code into functions."""
        pass
    
    def _improve_naming(self, code: str) -> str:
        """Improve variable and function names."""
        pass
```

## Data Models

### Task Model

```python
from enum import Enum
from typing import List, Optional
from pydantic import BaseModel

class TaskType(str, Enum):
    IMPLEMENTATION = "implementation"
    TESTING = "testing"
    DOCUMENTATION = "documentation"
    REFACTORING = "refactoring"

class TaskStatus(str, Enum):
    PENDING = "pending"
    QUEUED = "queued"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class Task(BaseModel):
    id: str
    type: TaskType
    description: str
    files: List[str]
    dependencies: List[str] = []
    priority: int = 0
    status: TaskStatus = TaskStatus.PENDING
    assigned_to: Optional[str] = None
    created_at: float
    started_at: Optional[float] = None
    completed_at: Optional[float] = None
    retry_count: int = 0
    error_message: Optional[str] = None
```

### File Lock Model

```python
class FileLock(BaseModel):
    file_path: str
    locked_by: str  # subagent_id
    locked_at: float
    expires_at: float
```

### Subagent Info Model

```python
class SubagentInfo(BaseModel):
    subagent_id: str
    specialization: str
    status: str  # "idle", "working", "error"
    current_task: Optional[str] = None
    tasks_completed: int = 0
    tasks_failed: int = 0
    started_at: float
```

### Task Result Model

```python
class TaskResult(BaseModel):
    task_id: str
    status: TaskStatus
    files_modified: List[str]
    duration: float
    error_message: Optional[str] = None
    follow_up_tasks: List[str] = []  # IDs of tasks created as follow-up
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*


### Property 1: Concurrency Limit Invariant
*For any* sequence of task submissions and completions, the number of concurrently active subagents should never exceed the configured maximum (default: 5).
**Validates: Requirements 1.5, 9.1**

### Property 2: Task Assignment Specialization
*For any* task in the queue and any available subagent, when the Task_Coordinator assigns the task, the subagent's specialization should match the task type (implementation tasks to Implementation_Agent, testing tasks to Testing_Agent, etc.).
**Validates: Requirements 1.1, 3.2**

### Property 3: Automatic Task Progression
*For any* task completion event, if compatible tasks exist in the queue and the subagent is available, the Task_Coordinator should automatically assign the next compatible task to that subagent.
**Validates: Requirements 1.2**

### Property 4: Dependency Ordering
*For any* task with dependencies, the task should not be assigned to any subagent until all prerequisite tasks have completed successfully.
**Validates: Requirements 1.3, 8.2**

### Property 5: Priority Queue Ordering
*For any* state where all subagents are busy, incoming tasks should be queued in descending priority order (higher priority tasks first).
**Validates: Requirements 1.4**

### Property 6: File Identification Completeness
*For any* task, when a subagent begins working, the Conflict_Resolver should identify all files that will be modified, and this set should match the actual files modified during execution.
**Validates: Requirements 2.1**

### Property 7: Mutual Exclusion on Files
*For any* two subagents and any file, at no point in time should both subagents hold a lock on the same file simultaneously.
**Validates: Requirements 2.2**

### Property 8: Lock Release on Completion
*For any* subagent that completes a task, after completion the subagent should hold zero file locks.
**Validates: Requirements 2.3**

### Property 9: Conflict-Based Queueing
*For any* task that requires files currently locked by another subagent, the task should remain in the queue rather than being assigned until the files become available.
**Validates: Requirements 2.4**

### Property 10: Conflict Notification
*For any* detected file conflict, the Conflict_Resolver should generate a notification to the user with details about the conflicting subagents and files.
**Validates: Requirements 2.5**

### Property 11: Studio Mode Pattern Compliance
*For any* code generated by any subagent, the code should follow all Studio Mode conventions: async/await patterns, imports from .core/config/settings, service inheritance from BaseAgentService, AsyncMemoryClient usage, and no hardcoded configuration values.
**Validates: Requirements 4.2, 4.3, 4.4, 4.5**

### Property 12: Implementation Agent Code Quality
*For any* implementation task, the generated code should pass async pattern validation, import validation, and service structure validation.
**Validates: Requirements 3.3**

### Property 13: Testing Agent Test Coverage
*For any* testing task, the Testing_Agent should generate tests that actually test the specified functionality, and these tests should execute successfully.
**Validates: Requirements 3.4**

### Property 14: Documentation Agent Convention Compliance
*For any* documentation task, the generated documentation should follow project conventions for format, structure, and completeness.
**Validates: Requirements 3.5**

### Property 15: Comprehensive Event Logging
*For any* significant event (task start, task completion, task failure, error), the system should create a log entry containing all required fields (timestamp, subagent identifier, task ID, status, duration, files modified, error details as applicable).
**Validates: Requirements 5.1, 5.3, 5.4**

### Property 16: Progress Reporting Frequency
*For any* subagent working on a task, progress updates should be reported at regular intervals (every 30 seconds or at significant milestones).
**Validates: Requirements 5.2**

### Property 17: Validation Enforcement
*For any* completed task, the generated code should pass linting and type checking before the task is marked as complete.
**Validates: Requirements 6.1, 6.5**

### Property 18: Validation Failure Reporting
*For any* validation failure, the system should generate a specific error report identifying which validation checks failed and why.
**Validates: Requirements 6.2**

### Property 19: Automatic Testing Task Creation
*For any* implementation task completed by an Implementation_Agent, the system should automatically create a corresponding testing task for the Testing_Agent.
**Validates: Requirements 6.3**

### Property 20: Test Execution Verification
*For any* testing task, after tests are written, the system should execute the tests and verify they pass before marking the task complete.
**Validates: Requirements 6.4**

### Property 21: Error Resilience
*For any* error encountered by a subagent, the subagent should log the error, mark the task as failed, and continue running (not crash).
**Validates: Requirements 7.1**

### Property 22: Task Retry with Different Subagent
*For any* failed task, the Task_Coordinator should make the task available for retry and assign it to a different subagent instance than the one that failed.
**Validates: Requirements 7.2**

### Property 23: Escalation After Three Failures
*For any* task that fails three times, the system should escalate to the user for manual intervention rather than attempting further automatic retries.
**Validates: Requirements 7.3**

### Property 24: Timeout Detection and Reassignment
*For any* subagent that becomes unresponsive (no progress updates for timeout period), the Task_Coordinator should detect the timeout, mark the task as failed, and reassign it to another subagent.
**Validates: Requirements 7.4**

### Property 25: State Consistency After Errors
*For any* error scenario, after recovery the system state should be consistent: all file locks should be properly released or held, task queue should be valid, and no orphaned tasks should exist.
**Validates: Requirements 7.5**

### Property 26: Dependency Satisfaction Detection
*For any* task with dependencies, when all prerequisite tasks complete successfully, the task should become available for assignment within one polling cycle.
**Validates: Requirements 8.3**

### Property 27: Circular Dependency Detection
*For any* set of tasks with dependencies, if a circular dependency exists (A depends on B, B depends on C, C depends on A), the system should detect the cycle and report it as an error.
**Validates: Requirements 8.4**

### Property 28: Resource-Based Throttling
*For any* resource constraint (LLM rate limit approached, memory usage exceeds 80%, quota exceeded), the system should throttle task assignment by queueing new tasks until resources become available.
**Validates: Requirements 9.2, 9.3, 9.5**

### Property 29: Token Usage Tracking
*For any* sequence of subagent activities involving LLM calls, the system should accurately track and report the total token usage across all subagents.
**Validates: Requirements 9.4**

### Property 30: Parallel Execution of Independent Tasks
*For any* set of independent tasks (no shared file dependencies, no task dependencies), the system should execute them in parallel up to the concurrency limit.
**Validates: Requirements 10.1**

### Property 31: Task Status Tool Integration
*For any* task completion by a subagent, the system should call the taskStatus tool with the correct task ID and status.
**Validates: Requirements 10.3**

### Property 32: Kiro Tool Usage
*For any* code generation operation, the subagent should use existing Kiro tools (fsWrite for new files, strReplace for modifications, executePwsh for commands) rather than implementing custom file operations.
**Validates: Requirements 10.5**

## Error Handling

### Error Categories

**Subagent Errors**
- LLM API failures (timeout, rate limit, invalid response)
- Code generation errors (syntax errors, validation failures)
- File operation errors (permission denied, file not found)
- Handled by: Subagent catches exception, logs error, marks task as failed, reports to coordinator

**Coordination Errors**
- Deadlock detection (circular lock dependencies)
- Task dependency cycles
- Invalid task specifications
- Handled by: Coordinator detects error, notifies user, cancels affected tasks

**Resource Errors**
- Memory exhaustion
- LLM quota exceeded
- Too many concurrent subagents
- Handled by: Governor throttles new task assignment, queues tasks, notifies user

**System Errors**
- File lock corruption
- Task queue corruption
- Subagent crash
- Handled by: System detects inconsistency, attempts recovery, escalates to user if recovery fails

### Error Recovery Strategies

**Retry with Backoff**
```python
async def retry_with_backoff(
    operation: Callable,
    max_retries: int = 3,
    base_delay: float = 1.0
) -> Any:
    """Retry operation with exponential backoff."""
    for attempt in range(max_retries):
        try:
            return await operation()
        except Exception as e:
            if attempt == max_retries - 1:
                raise
            delay = base_delay * (2 ** attempt)
            await asyncio.sleep(delay)
```

**Lock Timeout and Recovery**
```python
async def acquire_locks_with_timeout(
    files: List[str],
    timeout: float = 30.0
) -> bool:
    """Acquire locks with timeout, release all on failure."""
    acquired = []
    try:
        for file in files:
            if not await lock_manager.acquire(file, timeout):
                # Timeout - release all acquired locks
                for acquired_file in acquired:
                    await lock_manager.release(acquired_file)
                return False
            acquired.append(file)
        return True
    except Exception:
        # Error - release all acquired locks
        for acquired_file in acquired:
            await lock_manager.release(acquired_file)
        raise
```

**State Consistency Check**
```python
async def verify_system_consistency() -> List[str]:
    """Verify system state is consistent, return list of issues."""
    issues = []
    
    # Check for orphaned locks
    locks = await lock_manager.get_all_locks()
    active_subagents = await coordinator.get_active_subagents()
    for lock in locks:
        if lock.locked_by not in [s.subagent_id for s in active_subagents]:
            issues.append(f"Orphaned lock on {lock.file_path} by {lock.locked_by}")
    
    # Check for tasks assigned to non-existent subagents
    tasks = await coordinator.get_in_progress_tasks()
    for task in tasks:
        if task.assigned_to not in [s.subagent_id for s in active_subagents]:
            issues.append(f"Task {task.id} assigned to non-existent subagent {task.assigned_to}")
    
    return issues
```

## Testing Strategy

### Dual Testing Approach

This system requires both unit tests and property-based tests for comprehensive coverage:

**Unit Tests** focus on:
- Specific examples of task coordination scenarios
- Edge cases (empty queue, single subagent, maximum concurrency)
- Error conditions (lock timeout, validation failure, subagent crash)
- Integration points (Kiro tool usage, taskStatus updates)

**Property Tests** focus on:
- Universal properties that hold across all inputs (concurrency limits, mutual exclusion, dependency ordering)
- Comprehensive input coverage through randomization (random task graphs, random file sets, random failure scenarios)
- Invariants that must always hold (state consistency, lock correctness)

### Property-Based Testing Configuration

**Testing Library**: Use `hypothesis` for Python property-based testing

**Test Configuration**:
- Minimum 100 iterations per property test
- Each test tagged with feature name and property number
- Tag format: `# Feature: kiro-parallel-subagents, Property N: [property text]`

**Example Property Test**:
```python
from hypothesis import given, strategies as st
import pytest

@given(
    tasks=st.lists(
        st.builds(Task, type=st.sampled_from(TaskType), ...),
        min_size=1,
        max_size=20
    ),
    max_concurrent=st.integers(min_value=1, max_value=10)
)
@pytest.mark.property_test
def test_concurrency_limit_invariant(tasks, max_concurrent):
    """
    Feature: kiro-parallel-subagents, Property 1: Concurrency Limit Invariant
    
    For any sequence of task submissions and completions, the number of
    concurrently active subagents should never exceed the configured maximum.
    """
    coordinator = TaskCoordinator(max_concurrent=max_concurrent)
    
    # Submit all tasks
    for task in tasks:
        await coordinator.submit_task(task)
    
    # Simulate execution with random completions
    while coordinator.has_pending_tasks():
        active = await coordinator.get_active_subagents()
        assert len(active) <= max_concurrent, \
            f"Concurrency limit violated: {len(active)} > {max_concurrent}"
        
        # Randomly complete some tasks
        if active and random.random() < 0.5:
            subagent = random.choice(active)
            await coordinator.complete_task(subagent.current_task)
```

### Unit Test Examples

**Task Assignment Test**:
```python
async def test_task_assignment_to_specialized_subagent():
    """Test that implementation tasks are assigned to Implementation_Agent."""
    coordinator = TaskCoordinator()
    impl_agent = ImplementationAgent(...)
    test_agent = TestingAgent(...)
    
    await coordinator.register_subagent(impl_agent)
    await coordinator.register_subagent(test_agent)
    
    task = Task(type=TaskType.IMPLEMENTATION, description="Add new endpoint")
    task_id = await coordinator.submit_task(task)
    
    # Wait for assignment
    await asyncio.sleep(0.1)
    
    assigned_task = await coordinator.get_task_status(task_id)
    assert assigned_task.assigned_to == impl_agent.subagent_id
```

**File Lock Test**:
```python
async def test_file_lock_mutual_exclusion():
    """Test that two subagents cannot lock the same file simultaneously."""
    lock_manager = FileLockManager()
    
    # Subagent 1 acquires lock
    success1 = await lock_manager.acquire("test.py", "subagent-1")
    assert success1 is True
    
    # Subagent 2 attempts to acquire same lock
    success2 = await lock_manager.acquire("test.py", "subagent-2", timeout=0.1)
    assert success2 is False
    
    # Subagent 1 releases lock
    await lock_manager.release("test.py", "subagent-1")
    
    # Subagent 2 can now acquire lock
    success3 = await lock_manager.acquire("test.py", "subagent-2")
    assert success3 is True
```

**Dependency Test**:
```python
async def test_dependency_ordering():
    """Test that dependent tasks wait for prerequisites."""
    coordinator = TaskCoordinator()
    
    task1 = Task(id="task-1", type=TaskType.IMPLEMENTATION)
    task2 = Task(id="task-2", type=TaskType.TESTING, dependencies=["task-1"])
    
    await coordinator.submit_task(task1)
    await coordinator.submit_task(task2)
    
    # Task 2 should not be assigned yet
    status2 = await coordinator.get_task_status("task-2")
    assert status2.status == TaskStatus.PENDING
    
    # Complete task 1
    await coordinator.complete_task("task-1")
    
    # Task 2 should now be available for assignment
    await asyncio.sleep(0.1)
    status2 = await coordinator.get_task_status("task-2")
    assert status2.status in [TaskStatus.QUEUED, TaskStatus.IN_PROGRESS]
```

### Integration Testing

**End-to-End Workflow Test**:
```python
async def test_parallel_implementation_and_testing():
    """Test complete workflow: implementation → testing → completion."""
    system = ParallelSubagentSystem()
    
    # Submit implementation task
    impl_task_id = await system.submit_task(
        type=TaskType.IMPLEMENTATION,
        description="Add user authentication endpoint",
        files=[".core/services/auth_service.py"]
    )
    
    # Wait for implementation to complete
    impl_result = await system.wait_for_task(impl_task_id, timeout=60.0)
    assert impl_result.status == TaskStatus.COMPLETED
    
    # Verify testing task was automatically created
    testing_tasks = await system.get_tasks_by_type(TaskType.TESTING)
    assert len(testing_tasks) > 0
    
    # Wait for testing to complete
    test_task_id = testing_tasks[0].id
    test_result = await system.wait_for_task(test_task_id, timeout=60.0)
    assert test_result.status == TaskStatus.COMPLETED
    
    # Verify files were created
    assert os.path.exists(".core/services/auth_service.py")
    assert os.path.exists("tests/test_auth_service.py")
```

### Performance Testing

**Concurrency Performance Test**:
```python
async def test_parallel_execution_performance():
    """Test that parallel execution is faster than sequential."""
    system = ParallelSubagentSystem(max_concurrent=5)
    
    # Create 10 independent tasks
    tasks = [
        Task(type=TaskType.IMPLEMENTATION, files=[f"file_{i}.py"])
        for i in range(10)
    ]
    
    # Measure parallel execution time
    start = time.time()
    task_ids = [await system.submit_task(t) for t in tasks]
    await asyncio.gather(*[system.wait_for_task(tid) for tid in task_ids])
    parallel_time = time.time() - start
    
    # Parallel execution should be significantly faster than sequential
    # (10 tasks / 5 concurrent ≈ 2x sequential time, not 10x)
    expected_max_time = (10 / 5) * 30  # Assume 30s per task
    assert parallel_time < expected_max_time
```
