"""
Unit tests for ImplementationAgent.

This module tests the ImplementationAgent class to ensure it correctly:
- Generates code following Studio Mode patterns
- Validates async/await patterns
- Validates imports from .core/config/settings
- Validates service structure
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch

from agents.implementation_agent import ImplementationAgent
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
    provider.get_validation_rules = Mock(return_value={})
    return provider


@pytest.fixture
def mock_filesystem():
    """Create a mock FileSystemAdapter."""
    filesystem = Mock(spec=FileSystemAdapter)
    filesystem.write_file = AsyncMock()
    filesystem.read_file = AsyncMock(return_value="")
    return filesystem


@pytest.fixture
def implementation_agent(
    mock_coordinator,
    mock_conflict_resolver,
    mock_context_provider,
    mock_filesystem
):
    """Create an ImplementationAgent instance for testing."""
    agent = ImplementationAgent(
        subagent_id="test-impl-agent",
        coordinator=mock_coordinator,
        conflict_resolver=mock_conflict_resolver,
        context_provider=mock_context_provider,
        filesystem=mock_filesystem
    )
    return agent


class TestImplementationAgentInitialization:
    """Test ImplementationAgent initialization."""
    
    def test_initialization(self, implementation_agent):
        """Test that ImplementationAgent initializes correctly."""
        assert implementation_agent.subagent_id == "test-impl-agent"
        assert implementation_agent.specialization == "implementation"
        assert implementation_agent.current_task is None
        assert implementation_agent.context_provider is not None
        assert implementation_agent.filesystem is not None
    
    @pytest.mark.asyncio
    async def test_context_loading(self, implementation_agent):
        """Test that Studio Mode context is loaded."""
        # Trigger context loading manually since it's lazy loaded
        await implementation_agent._load_context()
        
        # Verify provider was called
        implementation_agent.context_provider.load_context.assert_called_once()
        
        # Verify context is stored
        assert isinstance(implementation_agent.context, dict)
        assert implementation_agent.context["tech"] == "Tech Stack Context"


class TestCodeGeneration:
    """Test code generation functionality."""
    
    @pytest.mark.asyncio
    async def test_generate_service_code(self, implementation_agent):
        """Test service code generation."""
        code = implementation_agent._generate_service_code(
            ".core/services/test_service.py",
            "Test service for unit testing"
        )
        
        # Verify service code follows patterns
        assert "BaseAgentService" in code
        assert "async def process_task" in code
        assert "from .core.config.settings import" in code
        assert "AsyncMemoryClient" in code
    
    @pytest.mark.asyncio
    async def test_generate_agent_code(self, implementation_agent):
        """Test agent code generation."""
        code = implementation_agent._generate_agent_code(
            ".core/agents/test_agent.py",
            "Test agent for unit testing"
        )
        
        # Verify agent code follows patterns
        assert "async def execute" in code
        assert "from .core.config.settings import" in code
        assert "AsyncMemoryClient" in code
    
    @pytest.mark.asyncio
    async def test_generate_generic_code(self, implementation_agent):
        """Test generic code generation."""
        code = implementation_agent._generate_generic_code(
            ".core/lib/test_module.py",
            "Test module for unit testing"
        )
        
        # Verify generic code follows patterns
        assert "async def main" in code
        assert "from .core.config.settings import" in code
        assert "asyncio.run(main())" in code


class TestCodeValidation:
    """Test code validation functionality."""
    
    def test_validate_async_patterns_success(self, implementation_agent):
        """Test async pattern validation with valid code."""
        code = """
import asyncio

async def fetch_data():
    await asyncio.sleep(1)
    return "data"
"""
        errors = implementation_agent._validate_async_patterns(code)
        assert len(errors) == 0
    
    def test_validate_async_patterns_blocking_sleep(self, implementation_agent):
        """Test async pattern validation detects time.sleep."""
        code = """
import time

def fetch_data():
    time.sleep(1)
    return "data"
"""
        errors = implementation_agent._validate_async_patterns(code)
        assert any("asyncio.sleep()" in e for e in errors)
    
    def test_validate_async_patterns_blocking_requests(self, implementation_agent):
        """Test async pattern validation detects requests library."""
        code = """
import requests

def fetch_data():
    response = requests.get("http://example.com")
    return response.json()
"""
        errors = implementation_agent._validate_async_patterns(code)
        assert any("httpx.AsyncClient" in e for e in errors)
    
    def test_validate_imports_success(self, implementation_agent):
        """Test import validation with valid code."""
        code = """
from .core.config.settings import MEMORY_SERVER_URL, AGENT_TIMEOUT
from .core.lib.memory_client import AsyncMemoryClient

async def connect():
    client = AsyncMemoryClient()
    return client
"""
        errors = implementation_agent._validate_imports(code)
        assert len(errors) == 0
    
    def test_validate_imports_hardcoded_url(self, implementation_agent):
        """Test import validation detects hardcoded URLs."""
        code = """
def connect():
    url = "http://localhost:8000"
    return url
"""
        errors = implementation_agent._validate_imports(code)
        assert any("Hardcoded URL" in e for e in errors)
    
    def test_validate_imports_missing_config_import(self, implementation_agent):
        """Test import validation detects missing config imports."""
        code = """
def connect():
    url = MEMORY_SERVER_URL
    return url
"""
        errors = implementation_agent._validate_imports(code)
        assert any("not imported from .core/config/settings" in e for e in errors)
    
    def test_validate_service_structure_success(self, implementation_agent):
        """Test service structure validation with valid code."""
        code = """
from .core.services.base_service import BaseAgentService

class TestService(BaseAgentService):
    async def process_task(self, task):
        return result
"""
        errors = implementation_agent._validate_service_structure(code)
        assert len(errors) == 0
    
    def test_validate_service_structure_missing_inheritance(self, implementation_agent):
        """Test service structure validation detects missing inheritance."""
        code = """
class TestService:
    async def process_task(self, task):
        return result
"""
        errors = implementation_agent._validate_service_structure(code)
        assert any("inherit from BaseAgentService" in e for e in errors)
    
    def test_validate_service_structure_missing_method(self, implementation_agent):
        """Test service structure validation detects missing process_task."""
        code = """
from .core.services.base_service import BaseAgentService

class TestService(BaseAgentService):
    async def execute(self, task):
        return result
"""
        errors = implementation_agent._validate_service_structure(code)
        assert any("implement process_task method" in e for e in errors)


class TestTaskExecution:
    """Test task execution workflow."""
    
    @pytest.mark.asyncio
    async def test_execute_task_success(
        self,
        implementation_agent,
        mock_conflict_resolver
    ):
        """Test successful task execution."""
        task = Task(
            id="test-task-1",
            type=TaskType.IMPLEMENTATION,
            description="Create a new service",
            files=[".core/services/new_service.py"]
        )
        
        # Mock file dependencies
        mock_conflict_resolver.analyze_file_dependencies.return_value = set(task.files)
        
        # Execute task
        result = await implementation_agent.execute_task(task)
        
        # Verify result
        assert result.status == TaskStatus.COMPLETED
        assert len(result.files_modified) > 0
        assert result.error_message is None
        assert result.duration > 0
        
        # Verify locks were acquired and released
        mock_conflict_resolver.acquire_locks.assert_called_once()
        mock_conflict_resolver.release_locks.assert_called_once()
        
        # Verify filesystem write was called
        implementation_agent.filesystem.write_file.assert_called()
    
    @pytest.mark.asyncio
    async def test_execute_task_lock_failure(
        self,
        implementation_agent,
        mock_conflict_resolver
    ):
        """Test task execution when lock acquisition fails."""
        task = Task(
            id="test-task-2",
            type=TaskType.IMPLEMENTATION,
            description="Create a new service",
            files=[".core/services/new_service.py"]
        )
        
        # Mock lock acquisition failure
        mock_conflict_resolver.analyze_file_dependencies.return_value = set(task.files)
        mock_conflict_resolver.acquire_locks.return_value = False
        
        # Execute task
        result = await implementation_agent.execute_task(task)
        
        # Verify result
        assert result.status == TaskStatus.FAILED
        assert "Failed to acquire locks" in result.error_message
        assert len(result.files_modified) == 0
    
    @pytest.mark.asyncio
    async def test_execute_task_validation_failure(
        self,
        implementation_agent,
        mock_conflict_resolver
    ):
        """Test task execution when code validation fails."""
        task = Task(
            id="test-task-3",
            type=TaskType.IMPLEMENTATION,
            description="Create invalid code",
            files=[".core/services/invalid_service.py"]
        )
        
        # Mock file dependencies
        mock_conflict_resolver.analyze_file_dependencies.return_value = set(task.files)
        
        # Patch code generation to produce invalid code
        with patch.object(
            implementation_agent,
            '_generate_code',
            return_value={
                ".core/services/invalid_service.py": "import time\ntime.sleep(1)"
            }
        ):
            # Execute task
            result = await implementation_agent.execute_task(task)
        
        # Verify result
        assert result.status == TaskStatus.FAILED
        assert "validation failed" in result.error_message.lower()
        
        # Verify locks were released even after failure
        mock_conflict_resolver.release_locks.assert_called_once()


class TestAnalyzeTaskRequirements:
    """Test task requirement analysis."""
    
    def test_analyze_service_task(self, implementation_agent):
        """Test analyzing a service implementation task."""
        task = Task(
            id="test-task",
            type=TaskType.IMPLEMENTATION,
            description="Create authentication service",
            files=[".core/services/auth_service.py"]
        )
        
        requirements = implementation_agent._analyze_task_requirements(task)
        
        assert requirements['is_service'] is True
        assert requirements['needs_async'] is True
        assert requirements['needs_config'] is True
    
    def test_analyze_agent_task(self, implementation_agent):
        """Test analyzing an agent implementation task."""
        task = Task(
            id="test-task",
            type=TaskType.IMPLEMENTATION,
            description="Create monitoring agent",
            files=[".core/agents/monitor_agent.py"]
        )
        
        requirements = implementation_agent._analyze_task_requirements(task)
        
        assert requirements['is_agent'] is True
        assert requirements['needs_async'] is True
    
    def test_analyze_memory_task(self, implementation_agent):
        """Test analyzing a task that needs Memory Server integration."""
        task = Task(
            id="test-task",
            type=TaskType.IMPLEMENTATION,
            description="Add memory server integration",
            files=[".core/lib/memory_helper.py"]
        )
        
        requirements = implementation_agent._analyze_task_requirements(task)
        
        assert requirements['needs_memory_client'] is True


class TestProgressReporting:
    """Test progress reporting functionality."""
    
    @pytest.mark.asyncio
    async def test_progress_reporting(self, implementation_agent):
        """Test that progress is reported during task execution."""
        task = Task(
            id="test-task",
            type=TaskType.IMPLEMENTATION,
            description="Test progress reporting",
            files=[".core/test.py"]
        )
        
        # Track progress reports
        progress_reports = []
        
        original_report = implementation_agent.report_progress
        async def track_progress(message, progress=0.0):
            progress_reports.append((message, progress))
            await original_report(message, progress)
        
        implementation_agent.report_progress = track_progress
        
        # Execute task
        await implementation_agent.execute_task(task)
        
        # Verify progress was reported
        assert len(progress_reports) > 0
        
        # Verify progress values are in range [0, 1]
        for message, progress in progress_reports:
            assert 0.0 <= progress <= 1.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
