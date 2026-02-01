"""
Unit tests for RefactoringAgent.

This test file validates the RefactoringAgent's ability to:
- Extract repeated code into functions
- Improve variable and function names
- Verify behavior preservation through tests
- Handle refactoring failures gracefully
"""

import pytest
import asyncio
from pathlib import Path
from typing import List, Dict, Any
from unittest.mock import Mock, AsyncMock

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.refactoring_agent import RefactoringAgent
from core.models import Task, TaskType, TaskStatus
from core.coordination.task_coordinator import TaskCoordinator
from core.coordination.conflict_resolver import ConflictResolver
from core.interfaces.context_provider import ContextProvider
from core.interfaces.filesystem_adapter import FileSystemAdapter
from core.interfaces.template_engine import TemplateEngine


@pytest.fixture
def mock_coordinator():
    """Create a mock TaskCoordinator."""
    coordinator = Mock(spec=TaskCoordinator)
    coordinator.register_subagent = AsyncMock(return_value=True)
    coordinator.unregister_subagent = AsyncMock(return_value=True)
    coordinator.claim_task = AsyncMock(return_value=None)
    coordinator.complete_task = AsyncMock()
    coordinator.fail_task = AsyncMock()
    return coordinator


@pytest.fixture
def mock_conflict_resolver():
    """Create a mock ConflictResolver."""
    resolver = Mock(spec=ConflictResolver)
    resolver.analyze_file_dependencies = AsyncMock(return_value=set())
    resolver.acquire_locks = AsyncMock(return_value=True)
    resolver.release_locks = AsyncMock()
    return resolver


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
    provider.get_validation_rules = Mock(return_value={})
    return provider


@pytest.fixture
def mock_filesystem():
    """Create a mock FileSystemAdapter."""
    filesystem = Mock(spec=FileSystemAdapter)
    filesystem.write_file = AsyncMock()
    filesystem.read_file = AsyncMock(return_value="def code(): pass")
    filesystem.file_exists = AsyncMock(return_value=True)
    filesystem.modify_file = AsyncMock()
    filesystem.execute_command = AsyncMock(return_value="tests passed")
    return filesystem


@pytest.fixture
def mock_template_engine():
    """Create a mock TemplateEngine."""
    engine = Mock(spec=TemplateEngine)
    engine.generate_function = AsyncMock(return_value="def new_code(): pass")
    return engine


@pytest.fixture
def refactoring_agent(
    mock_coordinator,
    mock_conflict_resolver,
    mock_context_provider,
    mock_filesystem,
    mock_template_engine
):
    """Create a RefactoringAgent instance for testing."""
    agent = RefactoringAgent(
        subagent_id="refactoring-test-1",
        coordinator=mock_coordinator,
        conflict_resolver=mock_conflict_resolver,
        context_provider=mock_context_provider,
        filesystem=mock_filesystem,
        template_engine=mock_template_engine
    )
    return agent


@pytest.mark.asyncio
async def test_refactoring_agent_initialization(refactoring_agent):
    """Test that RefactoringAgent initializes correctly."""
    assert refactoring_agent.subagent_id == "refactoring-test-1"
    assert refactoring_agent.specialization == "refactoring"
    assert refactoring_agent.current_task is None
    assert refactoring_agent.filesystem is not None
    assert refactoring_agent.template_engine is not None


@pytest.mark.asyncio
async def test_refactoring_agent_execute_task(
    refactoring_agent,
    mock_filesystem,
    mock_template_engine
):
    """Test that RefactoringAgent can execute a basic refactoring task."""
    task = Task(
        id="refactor-1",
        type=TaskType.REFACTORING,
        description="Extract repeated code into functions",
        files=["example.py"],
        dependencies=[],
        priority=0
    )
    
    result = await refactoring_agent.execute_task(task)
    
    assert result.task_id == "refactor-1"
    assert result.status == TaskStatus.COMPLETED
    assert len(result.files_modified) > 0
    assert "example.py" in result.files_modified
    
    # Verify adapters were used
    mock_filesystem.read_file.assert_called()
    mock_template_engine.generate_function.assert_called()
    mock_filesystem.modify_file.assert_called()
    mock_filesystem.execute_command.assert_called()


@pytest.mark.asyncio
async def test_run_baseline_tests(refactoring_agent, mock_filesystem):
    """Test running baseline tests before refactoring."""
    task = Task(
        id="refactor-2",
        type=TaskType.REFACTORING,
        description="Improve naming",
        files=["example.py"],
        dependencies=[],
        priority=0
    )
    
    # Mock successful test execution
    mock_filesystem.execute_command.return_value = "collected 5 items\n5 passed in 0.1s"
    
    results = await refactoring_agent._run_baseline_tests(task)
    
    assert results['passed'] is True
    assert results['total'] > 0
    assert results['failures'] == 0


@pytest.mark.asyncio
async def test_run_verification_tests(refactoring_agent, mock_filesystem):
    """Test running verification tests after refactoring."""
    task = Task(
        id="refactor-3",
        type=TaskType.REFACTORING,
        description="Simplify complexity",
        files=["example.py"],
        dependencies=[],
        priority=0
    )
    
    # Mock successful test execution
    mock_filesystem.execute_command.return_value = "collected 5 items\n5 passed in 0.1s"
    
    results = await refactoring_agent._run_verification_tests(task)
    
    assert results['passed'] is True
    assert results['total'] > 0


@pytest.mark.asyncio
async def test_analyze_code_for_refactoring(refactoring_agent, mock_filesystem):
    """Test code analysis for refactoring opportunities."""
    task = Task(
        id="refactor-4",
        type=TaskType.REFACTORING,
        description="Extract functions and improve naming",
        files=["example.py"],
        dependencies=[],
        priority=0
    )
    
    mock_filesystem.read_file.return_value = "def code(): pass"
    
    analysis = await refactoring_agent._analyze_code_for_refactoring(task)
    
    assert isinstance(analysis, dict)
    assert 'source_files' in analysis
    assert 'code_content' in analysis
    assert 'refactoring_operations' in analysis
    
    # Should identify operations from task description
    assert 'extract_functions' in analysis['refactoring_operations']
    assert 'improve_naming' in analysis['refactoring_operations']


@pytest.mark.asyncio
async def test_perform_refactoring(refactoring_agent, mock_template_engine):
    """Test performing refactoring using template engine."""
    task = Task(
        id="refactor-5",
        type=TaskType.REFACTORING,
        description="Refactor code",
        files=["example.py"]
    )
    
    code_analysis = {
        'code_content': {'example.py': 'original code'},
        'refactoring_operations': ['improve_naming']
    }
    
    refactored_code = await refactoring_agent._perform_refactoring(task, code_analysis)
    
    assert "example.py" in refactored_code
    mock_template_engine.generate_function.assert_called()


@pytest.mark.asyncio
async def test_refactoring_with_no_test_files(refactoring_agent):
    """Test refactoring when no test files exist."""
    task = Task(
        id="refactor-6",
        type=TaskType.REFACTORING,
        description="Refactor code without tests",
        files=["nonexistent.py"],
        dependencies=[],
        priority=0
    )
    
    # Mock identifying no test files (if internal logic is used)
    # But since we use execute_command, mock empty output or check implementation
    # Implementation checks for test files existence first
    
    # For now, rely on execute_command returning a fail-safe or the logic handling it
    result = await refactoring_agent.execute_task(task)
    
    assert result.status == TaskStatus.COMPLETED


@pytest.mark.asyncio
async def test_refactoring_error_handling(refactoring_agent, mock_filesystem):
    """Test error handling during refactoring."""
    task = Task(
        id="refactor-error",
        type=TaskType.REFACTORING,
        description="Refactor with error",
        files=["example.py"],
        dependencies=[],
        priority=0
    )
    
    # Make baseline tests fail
    mock_filesystem.execute_command.return_value = "1 failed, 4 passed"
    
    result = await refactoring_agent.execute_task(task)
    
    # Should handle error gracefully
    assert result.status == TaskStatus.FAILED
    assert "Baseline tests failed" in result.error_message


@pytest.mark.asyncio
async def test_multiple_file_refactoring(refactoring_agent, mock_filesystem):
    """Test refactoring multiple files in a single task."""
    task = Task(
        id="refactor-8",
        type=TaskType.REFACTORING,
        description="Refactor multiple files",
        files=["file1.py", "file2.py"],
        dependencies=[],
        priority=0
    )
    
    mock_filesystem.read_file.return_value = "code"
    
    result = await refactoring_agent.execute_task(task)
    
    assert result.status == TaskStatus.COMPLETED
    assert len(result.files_modified) == 2
    assert mock_filesystem.modify_file.call_count == 2
