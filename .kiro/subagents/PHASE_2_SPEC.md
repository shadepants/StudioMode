# Phase 2 Specification: Agent Refactoring & Integration

**Version:** 1.0  
**Date:** January 29, 2026  
**Duration:** 3 days (parallel work)  
**Status:** READY TO START

---

## Overview

Phase 2 focuses on refactoring all agent implementations to use dependency injection with the adapter interfaces, and testing the Kiro plugin with real tools. Both teams continue working in parallel with minimal coordination.

**Goals:**
1. **Team Studio:** Refactor all agents to accept adapters via dependency injection
2. **Team Kiro:** Test plugin with real Kiro tools and fix integration issues
3. **Both:** Maintain 100% test coverage and interface compliance

---

## Phase 2A: Team Studio - Agent Refactoring

**Duration:** 3 days  
**Owner:** Team Studio (Gemini + Antigravity IDE)  
**Workspace:** `agents/`, `tests/`

### Day 1: Base Class Refactoring

#### Goals
- Update `SpecializedSubagent` base class to accept adapters
- Remove all hardcoded dependencies
- Update base class tests

#### Tasks

**1. Update SpecializedSubagent Constructor**

```python
# File: agents/specialized_subagent.py

from core.interfaces.context_provider import ContextProvider
from core.interfaces.filesystem_adapter import FileSystemAdapter
from core.interfaces.template_engine import TemplateEngine
from core.coordination.task_coordinator import TaskCoordinator
from core.coordination.conflict_resolver import ConflictResolver

class SpecializedSubagent:
    """
    Base class for specialized subagents with dependency injection.
    
    This class now accepts all dependencies via constructor, making it
    testable and adaptable to different environments (Kiro, Studio, etc.).
    """
    
    def __init__(
        self,
        subagent_id: str,
        specialization: str,
        coordinator: TaskCoordinator,
        conflict_resolver: ConflictResolver,
        context_provider: ContextProvider,
        filesystem: FileSystemAdapter,
        template_engine: Optional[TemplateEngine] = None
    ):
        """
        Initialize specialized subagent with injected dependencies.
        
        Args:
            subagent_id: Unique identifier for this subagent
            specialization: Type of tasks this subagent handles
            coordinator: Task coordinator for claiming/completing tasks
            conflict_resolver: Conflict resolver for file locking
            context_provider: Provider for project context and rules
            filesystem: Adapter for file system operations
            template_engine: Optional template engine for code generation
        """
        self.subagent_id = subagent_id
        self.specialization = specialization
        self.coordinator = coordinator
        self.conflict_resolver = conflict_resolver
        self.context_provider = context_provider
        self.filesystem = filesystem
        self.template_engine = template_engine
        
        # Load context on initialization
        self._context = None
        self._validation_rules = None
        self._template_config = None
    
    async def initialize(self):
        """Load context and configuration."""
        self._context = await self.context_provider.load_context()
        self._validation_rules = self.context_provider.get_validation_rules()
        self._template_config = self.context_provider.get_template_config()
```

**2. Remove Hardcoded Dependencies**

Search and remove:
- Direct file reads from `.kiro/steering/`
- Hardcoded `open()` calls
- Direct `subprocess` calls
- Any `os.path` or `pathlib` usage for file operations

Replace with:
- `await self.filesystem.read_file()`
- `await self.filesystem.write_file()`
- `await self.filesystem.execute_command()`

**3. Update Helper Methods**

```python
async def _load_project_context(self) -> Dict[str, str]:
    """Load project context using context provider."""
    return await self.context_provider.load_context()

async def _validate_code(self, code: str) -> tuple[bool, List[str]]:
    """Validate code using template engine."""
    if self.template_engine:
        return await self.template_engine.validate_generated_code(
            code,
            self._validation_rules
        )
    return True, []
```

**Success Criteria:**
- [ ] Base class accepts all adapters via constructor
- [ ] No hardcoded file paths in base class
- [ ] No direct file system operations
- [ ] All base class tests updated
- [ ] Tests pass with mock adapters

---

### Day 2: Agent Implementation Updates

#### Goals
- Update all four agent implementations
- Ensure each uses adapters correctly
- Update all agent tests

#### Tasks

**1. Update ImplementationAgent**

```python
# File: agents/implementation_agent.py

class ImplementationAgent(SpecializedSubagent):
    """
    Agent specialized in code implementation tasks.
    """
    
    def __init__(
        self,
        subagent_id: str,
        coordinator: TaskCoordinator,
        conflict_resolver: ConflictResolver,
        context_provider: ContextProvider,
        filesystem: FileSystemAdapter,
        template_engine: TemplateEngine
    ):
        super().__init__(
            subagent_id=subagent_id,
            specialization="implementation",
            coordinator=coordinator,
            conflict_resolver=conflict_resolver,
            context_provider=context_provider,
            filesystem=filesystem,
            template_engine=template_engine
        )
    
    async def execute_task(self, task: Task) -> TaskResult:
        """
        Execute implementation task using adapters.
        """
        # Load context
        await self.initialize()
        
        # Generate code using template engine
        code = await self.template_engine.generate_service(
            description=task.description,
            context=self._context
        )
        
        # Validate code
        is_valid, errors = await self._validate_code(code)
        if not is_valid:
            raise ValueError(f"Generated code validation failed: {errors}")
        
        # Write code using filesystem adapter
        for file_path in task.files:
            await self.filesystem.write_file(file_path, code)
        
        # Run tests
        test_output = await self.filesystem.execute_command(
            "pytest tests/ -v",
            cwd=".",
            timeout=60.0
        )
        
        return TaskResult(
            task_id=task.id,
            status="completed",
            files_modified=task.files,
            output=test_output
        )
```

**2. Update TestingAgent**

```python
# File: agents/testing_agent.py

class TestingAgent(SpecializedSubagent):
    """
    Agent specialized in test generation and execution.
    """
    
    async def execute_task(self, task: Task) -> TaskResult:
        """
        Execute testing task using adapters.
        """
        await self.initialize()
        
        # Read implementation code
        impl_code = await self.filesystem.read_file(task.files[0])
        
        # Generate tests
        test_code = await self.template_engine.generate_test(
            code=impl_code,
            context=self._context,
            test_type="unit"
        )
        
        # Write test file
        test_file = self._get_test_file_path(task.files[0])
        await self.filesystem.write_file(test_file, test_code)
        
        # Run tests
        output = await self.filesystem.execute_command(
            f"pytest {test_file} -v",
            timeout=30.0
        )
        
        return TaskResult(
            task_id=task.id,
            status="completed",
            files_modified=[test_file],
            output=output
        )
```

**3. Update DocumentationAgent**

```python
# File: agents/documentation_agent.py

class DocumentationAgent(SpecializedSubagent):
    """
    Agent specialized in documentation generation.
    """
    
    async def execute_task(self, task: Task) -> TaskResult:
        """
        Execute documentation task using adapters.
        """
        await self.initialize()
        
        # Read code to document
        code = await self.filesystem.read_file(task.files[0])
        
        # Generate documentation
        docs = await self.template_engine.generate_documentation(
            code=code,
            context=self._context,
            doc_type="docstring"
        )
        
        # Update file with documentation
        await self.filesystem.modify_file(
            path=task.files[0],
            old_content=code,
            new_content=docs
        )
        
        return TaskResult(
            task_id=task.id,
            status="completed",
            files_modified=task.files
        )
```

**4. Update RefactoringAgent**

```python
# File: agents/refactoring_agent.py

class RefactoringAgent(SpecializedSubagent):
    """
    Agent specialized in code refactoring.
    """
    
    async def execute_task(self, task: Task) -> TaskResult:
        """
        Execute refactoring task using adapters.
        """
        await self.initialize()
        
        # Read existing code
        old_code = await self.filesystem.read_file(task.files[0])
        
        # Generate refactored code
        new_code = await self.template_engine.generate_function(
            description=f"Refactor: {task.description}",
            context=self._context,
            function_type="async"
        )
        
        # Validate refactored code
        is_valid, errors = await self._validate_code(new_code)
        if not is_valid:
            raise ValueError(f"Refactored code validation failed: {errors}")
        
        # Apply refactoring
        await self.filesystem.modify_file(
            path=task.files[0],
            old_content=old_code,
            new_content=new_code
        )
        
        # Run tests to verify refactoring
        output = await self.filesystem.execute_command(
            "pytest tests/ -v",
            timeout=60.0
        )
        
        return TaskResult(
            task_id=task.id,
            status="completed",
            files_modified=task.files,
            output=output
        )
```

**Success Criteria:**
- [ ] All four agents updated
- [ ] All agents use adapters (no direct file ops)
- [ ] All agent tests updated
- [ ] Tests pass with mock adapters

---

### Day 3: Test Updates & Verification

#### Goals
- Update all test files to use mock adapters
- Add integration tests
- Verify end-to-end workflows

#### Tasks

**1. Update Test Fixtures**

```python
# File: tests/conftest.py

import pytest
from unittest.mock import Mock, AsyncMock
from core.interfaces.context_provider import ContextProvider
from core.interfaces.filesystem_adapter import FileSystemAdapter
from core.interfaces.template_engine import TemplateEngine

@pytest.fixture
def mock_context_provider():
    """Mock context provider for testing."""
    provider = Mock(spec=ContextProvider)
    provider.load_context = AsyncMock(return_value={
        "tech": "Python 3.10+, FastAPI",
        "conventions": "Use async/await",
        "structure": "Core in .core/",
        "product": "Studio Mode"
    })
    provider.get_validation_rules = Mock(return_value={
        "required_imports": ["from .core.config.settings import"],
        "async_required": True
    })
    provider.get_template_config = Mock(return_value={
        "test_framework": "pytest",
        "doc_style": "google"
    })
    return provider

@pytest.fixture
def mock_filesystem():
    """Mock filesystem adapter for testing."""
    fs = Mock(spec=FileSystemAdapter)
    fs.write_file = AsyncMock()
    fs.modify_file = AsyncMock()
    fs.read_file = AsyncMock(return_value="mock code")
    fs.execute_command = AsyncMock(return_value="tests passed")
    fs.file_exists = AsyncMock(return_value=True)
    fs.list_files = AsyncMock(return_value=["file1.py", "file2.py"])
    fs.create_directory = AsyncMock()
    return fs

@pytest.fixture
def mock_template_engine():
    """Mock template engine for testing."""
    engine = Mock(spec=TemplateEngine)
    engine.generate_service = AsyncMock(return_value="generated service code")
    engine.generate_function = AsyncMock(return_value="generated function code")
    engine.generate_test = AsyncMock(return_value="generated test code")
    engine.generate_documentation = AsyncMock(return_value="generated docs")
    engine.validate_generated_code = AsyncMock(return_value=(True, []))
    return engine
```

**2. Update Agent Tests**

```python
# File: tests/test_implementation_agent.py

@pytest.mark.asyncio
async def test_implementation_agent_execute_task(
    mock_coordinator,
    mock_conflict_resolver,
    mock_context_provider,
    mock_filesystem,
    mock_template_engine
):
    """Test implementation agent with mock adapters."""
    agent = ImplementationAgent(
        subagent_id="impl-1",
        coordinator=mock_coordinator,
        conflict_resolver=mock_conflict_resolver,
        context_provider=mock_context_provider,
        filesystem=mock_filesystem,
        template_engine=mock_template_engine
    )
    
    task = Task(
        id="task-1",
        type=TaskType.IMPLEMENTATION,
        description="Create auth service",
        files=["auth_service.py"]
    )
    
    result = await agent.execute_task(task)
    
    # Verify adapters were used
    mock_context_provider.load_context.assert_called_once()
    mock_template_engine.generate_service.assert_called_once()
    mock_filesystem.write_file.assert_called_once()
    mock_filesystem.execute_command.assert_called_once()
    
    assert result.status == "completed"
    assert "auth_service.py" in result.files_modified
```

**3. Add Integration Tests**

```python
# File: tests/test_agent_integration.py

@pytest.mark.asyncio
async def test_full_workflow_with_adapters(
    mock_coordinator,
    mock_conflict_resolver,
    mock_context_provider,
    mock_filesystem,
    mock_template_engine
):
    """Test complete workflow: implementation -> testing -> documentation."""
    
    # Create agents
    impl_agent = ImplementationAgent(...)
    test_agent = TestingAgent(...)
    doc_agent = DocumentationAgent(...)
    
    # Execute implementation task
    impl_task = Task(...)
    impl_result = await impl_agent.execute_task(impl_task)
    assert impl_result.status == "completed"
    
    # Execute testing task
    test_task = Task(...)
    test_result = await test_agent.execute_task(test_task)
    assert test_result.status == "completed"
    
    # Execute documentation task
    doc_task = Task(...)
    doc_result = await doc_agent.execute_task(doc_task)
    assert doc_result.status == "completed"
```

**Success Criteria:**
- [ ] All test fixtures updated
- [ ] All agent tests pass
- [ ] Integration tests added
- [ ] 100% test coverage maintained

---

## Phase 2B: Team Kiro - Plugin Integration Testing

**Duration:** 3 days  
**Owner:** Team Kiro (Kiro IDE + Kiro Agent)  
**Workspace:** `plugins/kiro/`

### Day 1: Real Tool Integration

#### Goals
- Test plugin with real Kiro tools
- Identify integration issues
- Document any tool limitations

#### Tasks

**1. Create Integration Test Script**

```python
# File: plugins/kiro/tests/test_integration_real_tools.py

import pytest
from plugins.kiro import (
    KiroContextProvider,
    KiroFileSystemAdapter,
    KiroTemplateEngine
)

# Mark as integration test (skip in CI)
pytestmark = pytest.mark.integration

@pytest.mark.asyncio
async def test_context_provider_with_real_tools(kiro_tools):
    """Test context provider with real Kiro tools."""
    provider = KiroContextProvider(kiro_tools)
    
    # Load real steering files
    context = await provider.load_context()
    
    # Verify context was loaded
    assert "tech" in context
    assert len(context["tech"]) > 0
    
    # Verify rules
    rules = provider.get_validation_rules()
    assert "required_imports" in rules

@pytest.mark.asyncio
async def test_filesystem_adapter_with_real_tools(kiro_tools, tmp_path):
    """Test filesystem adapter with real Kiro tools."""
    adapter = KiroFileSystemAdapter(kiro_tools)
    
    # Test write
    test_file = tmp_path / "test.py"
    await adapter.write_file(str(test_file), "print('hello')")
    
    # Test read
    content = await adapter.read_file(str(test_file))
    assert "hello" in content
    
    # Test modify
    await adapter.modify_file(
        str(test_file),
        "hello",
        "world"
    )
    
    # Test execute
    output = await adapter.execute_command("echo test")
    assert "test" in output

@pytest.mark.asyncio
async def test_template_engine_with_real_llm(llm_client):
    """Test template engine with real LLM."""
    engine = KiroTemplateEngine(llm_client)
    
    context = {
        "tech": "Python 3.10+",
        "conventions": "Use async/await"
    }
    
    # Generate service
    code = await engine.generate_service(
        "Create a simple calculator service",
        context
    )
    
    # Verify code was generated
    assert len(code) > 0
    assert "class" in code or "def" in code
```

**2. Run Integration Tests**

```bash
# Run with real tools
pytest plugins/kiro/tests/test_integration_real_tools.py -v -m integration
```

**3. Document Issues**

Create `plugins/kiro/INTEGRATION_ISSUES.md` documenting:
- Tool behavior differences from mocks
- Performance issues
- Error cases
- Workarounds needed

**Success Criteria:**
- [ ] Integration tests created
- [ ] Tests run with real tools
- [ ] Issues documented
- [ ] Workarounds identified

---

### Day 2: Bug Fixes & Optimization

#### Goals
- Fix issues discovered in Day 1
- Optimize performance
- Improve error handling

#### Tasks

**1. Fix Integration Issues**

Common issues to address:
- Timeout handling
- Error message parsing
- Path normalization
- Async operation timing

**2. Add Retry Logic**

```python
# File: plugins/kiro/utils/retry.py

import asyncio
from typing import TypeVar, Callable

T = TypeVar('T')

async def retry_async(
    func: Callable[..., T],
    max_attempts: int = 3,
    delay: float = 1.0,
    backoff: float = 2.0
) -> T:
    """
    Retry async function with exponential backoff.
    
    Args:
        func: Async function to retry
        max_attempts: Maximum number of attempts
        delay: Initial delay between retries (seconds)
        backoff: Backoff multiplier
    
    Returns:
        Result from successful function call
    
    Raises:
        Last exception if all attempts fail
    """
    last_exception = None
    current_delay = delay
    
    for attempt in range(max_attempts):
        try:
            return await func()
        except Exception as e:
            last_exception = e
            if attempt < max_attempts - 1:
                await asyncio.sleep(current_delay)
                current_delay *= backoff
    
    raise last_exception
```

**3. Add Performance Monitoring**

```python
# File: plugins/kiro/utils/performance.py

import time
from contextlib import asynccontextmanager

@asynccontextmanager
async def measure_time(operation: str):
    """Measure and log operation time."""
    start = time.time()
    try:
        yield
    finally:
        duration = time.time() - start
        print(f"{operation} took {duration:.2f}s")
```

**Success Criteria:**
- [ ] All integration issues fixed
- [ ] Retry logic added
- [ ] Performance optimized
- [ ] Error handling improved

---

### Day 3: Documentation & Examples

#### Goals
- Document plugin usage
- Create usage examples
- Write integration guide

#### Tasks

**1. Create Usage Guide**

```markdown
# File: plugins/kiro/USAGE.md

# Kiro Plugin Usage Guide

## Installation

No installation needed - plugin is part of the subagents package.

## Basic Usage

### 1. Create Adapters

```python
from plugins.kiro import (
    KiroContextProvider,
    KiroFileSystemAdapter,
    KiroTemplateEngine
)

# Initialize with Kiro tools
context_provider = KiroContextProvider(kiro_tools)
filesystem = KiroFileSystemAdapter(kiro_tools)
template_engine = KiroTemplateEngine(llm_client)
```

### 2. Create Agent

```python
from agents import ImplementationAgent

agent = ImplementationAgent(
    subagent_id="impl-1",
    coordinator=coordinator,
    conflict_resolver=resolver,
    context_provider=context_provider,
    filesystem=filesystem,
    template_engine=template_engine
)
```

### 3. Execute Task

```python
await agent.initialize()
result = await agent.execute_task(task)
```

## Configuration

Edit `plugins/kiro/kiro_config.py` to customize:
- Steering file paths
- Validation rules
- Template settings
```

**2. Create Examples**

```python
# File: plugins/kiro/examples/basic_usage.py

"""
Basic usage example for Kiro plugin.
"""

import asyncio
from plugins.kiro import KiroContextProvider, KiroFileSystemAdapter

async def main():
    # Mock Kiro tools for example
    class MockKiroTools:
        async def readFile(self, path, explanation):
            return f"Content of {path}"
    
    tools = MockKiroTools()
    
    # Create adapters
    context = KiroContextProvider(tools)
    filesystem = KiroFileSystemAdapter(tools)
    
    # Load context
    project_context = await context.load_context()
    print("Context loaded:", list(project_context.keys()))
    
    # Get validation rules
    rules = context.get_validation_rules()
    print("Validation rules:", list(rules.keys()))

if __name__ == "__main__":
    asyncio.run(main())
```

**Success Criteria:**
- [ ] Usage guide created
- [ ] Examples added
- [ ] Integration guide written
- [ ] Documentation complete

---

## Coordination Points

### Day 4: Phase 2 Sync Meeting

**Duration:** 30 minutes  
**Attendees:** Both teams

**Agenda:**
1. **Team Studio Report (10 min)**
   - Agent refactoring status
   - Test results
   - Issues encountered

2. **Team Kiro Report (10 min)**
   - Integration testing results
   - Bug fixes completed
   - Performance metrics

3. **Discussion (10 min)**
   - Interface issues (if any)
   - Integration challenges
   - Phase 3 planning

**Decisions:**
- Proceed to Phase 3?
- Any interface changes needed?
- Integration approach for Phase 3

---

## Success Criteria

### Team Studio Success

- [ ] Base class refactored with DI
- [ ] All four agents updated
- [ ] All tests pass with mock adapters
- [ ] Integration tests added
- [ ] 100% test coverage maintained
- [ ] No hardcoded dependencies remain

### Team Kiro Success

- [ ] Plugin tested with real tools
- [ ] Integration issues fixed
- [ ] Performance optimized
- [ ] Documentation complete
- [ ] Examples created
- [ ] Usage guide written

### Overall Success

- [ ] Both teams complete independently
- [ ] No interface changes needed
- [ ] All tests passing
- [ ] Ready for Phase 3 integration

---

## Deliverables

### Team Studio
1. Refactored `SpecializedSubagent` base class
2. Updated `ImplementationAgent`
3. Updated `TestingAgent`
4. Updated `DocumentationAgent`
5. Updated `RefactoringAgent`
6. Updated test fixtures
7. Integration tests
8. Test results report

### Team Kiro
1. Integration test suite
2. Bug fixes
3. Performance optimizations
4. Usage guide
5. Examples
6. Integration issues document
7. Test results report

---

## Timeline

| Day | Team Studio | Team Kiro |
|-----|-------------|-----------|
| **Day 1** | Base class refactoring | Real tool integration |
| **Day 2** | Agent updates | Bug fixes & optimization |
| **Day 3** | Test updates | Documentation & examples |
| **Day 4** | Sync meeting (30 min) | Sync meeting (30 min) |

**Total Time:** 3 days parallel work + 30 min sync

---

## Risks & Mitigation

### Risk 1: Integration Issues with Real Tools
**Mitigation:** Comprehensive error handling, retry logic, fallback mechanisms

### Risk 2: Performance Problems
**Mitigation:** Performance monitoring, optimization, caching where appropriate

### Risk 3: Interface Incompatibilities
**Mitigation:** Early testing, clear communication, interface versioning

### Risk 4: Test Coverage Gaps
**Mitigation:** Integration tests, end-to-end tests, continuous monitoring

---

## Next Phase Preview

**Phase 3 (Days 8-10):**
- Factory pattern implementation
- End-to-end integration testing
- Plugin switching mechanism
- Production deployment preparation

---

## Questions?

- **Technical Questions:** GitHub Issues with `phase-2` label
- **Blockers:** Slack/Discord with `@team-studio` or `@team-kiro`
- **General Questions:** Async communication (24-hour response time)

---

**Status:** 📋 SPEC COMPLETE - READY TO START  
**Next Action:** Both teams begin Phase 2 Day 1 tasks

**Good luck with Phase 2!**
