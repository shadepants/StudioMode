"""
Unit tests for TestingAgent.

This test file validates that the TestingAgent correctly:
- Analyzes code to identify testable functions
- Generates unit tests following pytest conventions
- Generates property tests when requested
- Validates test syntax
- Executes tests and verifies they pass

Requirements:
- 3.4: Testing_Agent writes tests that validate the specified functionality
- 6.4: Tests are executed and verified to pass
"""

import pytest
import asyncio
from pathlib import Path
from typing import List, Dict, Any
from unittest.mock import Mock, AsyncMock

try:
    from ..agents.testing_agent import TestingAgent
    from ..core.models import Task, TaskType, TaskStatus, TaskResult
    from ..core.coordination.task_coordinator import TaskCoordinator
    from ..core.coordination.conflict_resolver import ConflictResolver
    from ..core.interfaces.context_provider import ContextProvider
    from ..core.interfaces.filesystem_adapter import FileSystemAdapter
    from ..core.interfaces.template_engine import TemplateEngine
except ImportError:
    # Fallback for direct execution
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from agents.testing_agent import TestingAgent
    from core.models import Task, TaskType, TaskStatus, TaskResult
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
    return provider


@pytest.fixture
def mock_filesystem():
    """Create a mock FileSystemAdapter."""
    filesystem = Mock(spec=FileSystemAdapter)
    filesystem.write_file = AsyncMock()
    filesystem.read_file = AsyncMock(return_value="def example(): pass")
    filesystem.file_exists = AsyncMock(return_value=True)
    filesystem.execute_command = AsyncMock(return_value="tests passed")
    return filesystem


@pytest.fixture
def mock_template_engine():
    """Create a mock TemplateEngine."""
    engine = Mock(spec=TemplateEngine)
    engine.generate_test = AsyncMock(return_value="import pytest\ndef test_example(): pass")
    return engine


@pytest.fixture
async def testing_agent(
    mock_coordinator,
    mock_conflict_resolver,
    mock_context_provider,
    mock_filesystem,
    mock_template_engine
):
    """Create a TestingAgent instance for testing."""
    agent = TestingAgent(
        subagent_id="test-agent-1",
        coordinator=mock_coordinator,
        conflict_resolver=mock_conflict_resolver,
        context_provider=mock_context_provider,
        filesystem=mock_filesystem,
        template_engine=mock_template_engine
    )
    yield agent


class TestTestingAgentInitialization:
    """Test TestingAgent initialization."""
    
    @pytest.mark.asyncio
    async def test_initialization(self, testing_agent):
        """Test that TestingAgent initializes correctly."""
        assert testing_agent.subagent_id == "test-agent-1"
        assert testing_agent.specialization == "testing"
        assert testing_agent.current_task is None
        assert testing_agent.template_engine is not None
    
    @pytest.mark.asyncio
    async def test_context_loading(self, testing_agent):
        """Test that Studio Mode context is loaded."""
        # Trigger context loading
        await testing_agent._load_context()
        assert isinstance(testing_agent.context, dict)
        assert testing_agent.context['tech'] == "Tech Stack Context"


class TestCodeAnalysis:
    """Test code analysis functionality."""
    
    @pytest.mark.asyncio
    async def test_analyze_code_to_test(self, testing_agent, mock_filesystem):
        """Test analyzing code to determine what needs testing."""
        task = Task(
            id="task-1",
            type=TaskType.TESTING,
            description="Write tests for example module",
            files=["example.py", "test_example.py"]
        )
        
        analysis = await testing_agent._analyze_code_to_test(task)
        
        assert 'description' in analysis
        assert 'source_files' in analysis
        assert 'test_files' in analysis
        assert 'code_content' in analysis
        assert 'needs_property_tests' in analysis
        
        # Should separate source and test files
        assert "example.py" in analysis['source_files']
        assert "test_example.py" in analysis['test_files']
        
        # Verify filesystem read
        mock_filesystem.read_file.assert_called_with("example.py")
    
    @pytest.mark.asyncio
    async def test_property_test_detection(self, testing_agent):
        """Test detection of property test requirements."""
        task = Task(
            id="task-1",
            type=TaskType.TESTING,
            description="Write property tests using hypothesis",
            files=["example.py"]
        )
        
        analysis = await testing_agent._analyze_code_to_test(task)
        
        assert analysis['needs_property_tests'] is True


class TestTaskExecution:
    """Test complete task execution."""
    
    @pytest.mark.asyncio
    async def test_execute_task_logic(
        self,
        testing_agent,
        mock_filesystem,
        mock_template_engine
    ):
        """Test executing a complete testing task."""
        # Create a simple task
        task = Task(
            id="task-1",
            type=TaskType.TESTING,
            description="Write tests for example module",
            files=["example.py"]
        )
        
        # Execute task logic
        files_modified = await testing_agent._execute_task_logic(task)
        
        # Should generate at least one test file
        assert len(files_modified) > 0
        assert "test_example.py" in files_modified[0]
        
        # Verify template engine was used
        mock_template_engine.generate_test.assert_called()
        
        # Verify filesystem write
        mock_filesystem.write_file.assert_called()
        
        # Verify tests run
        mock_filesystem.execute_command.assert_called()


class TestHelperMethods:
    """Test helper methods."""
    
    def test_get_test_file_path(self, testing_agent):
        """Test generating test file paths."""
        # Test for regular file
        test_path = testing_agent._get_test_file_path('example.py')
        assert 'test_example.py' in test_path
        
        # Test for .core file
        test_path = testing_agent._get_test_file_path('.core/services/example_service.py')
        assert 'test_example_service.py' in test_path
        assert 'tests' in test_path
    
    def test_get_property_test_file_path(self, testing_agent):
        """Test generating property test file paths."""
        test_path = testing_agent._get_property_test_file_path('example.py')
        assert 'test_example_property.py' in test_path


class TestValidation:
    """Test result validation."""
    
    @pytest.mark.asyncio
    async def test_validate_results_success(self, testing_agent):
        """Test validation of successful results."""
        task = Task(
            id="task-1",
            type=TaskType.TESTING,
            description="Write tests",
            files=["example.py"]
        )
        
        files_modified = ["test_example.py"]
        
        errors = await testing_agent._validate_results(task, files_modified)
        
        assert len(errors) == 0
    
    @pytest.mark.asyncio
    async def test_validate_results_no_files(self, testing_agent):
        """Test validation catches when no files are modified."""
        task = Task(
            id="task-1",
            type=TaskType.TESTING,
            description="Write tests",
            files=["example.py"]
        )
        
        files_modified = []
        
        errors = await testing_agent._validate_results(task, files_modified)
        
        # Debug output
        if not errors:
            print("Errors list is empty!")
        else:
            print(f"Errors found: {errors}")
            
        assert len(errors) > 0
        assert "No test files were generated" in errors
    
    @pytest.mark.asyncio
    async def test_validate_results_bad_naming(self, testing_agent):
        """Test validation catches incorrect test file naming."""
        task = Task(
            id="task-1",
            type=TaskType.TESTING,
            description="Write tests",
            files=["example.py"]
        )
        
        files_modified = ["example_tests.py"]  # Wrong naming convention
        
        errors = await testing_agent._validate_results(task, files_modified)
        
        # Debug output
        if not errors:
            print("Errors list is empty! Expected naming convention error.")
            
        assert len(errors) > 0
        assert any("Test file doesn't follow naming convention" in e for e in errors)


# Run tests if executed directly
if __name__ == "__main__":
    pytest.main([__file__, "-v"])
