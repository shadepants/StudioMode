"""
Integration tests for the full subagent workflow.

This test file validates that multiple agents can work together in a sequence,
sharing context and file state via the adapters.
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock

from agents.implementation_agent import ImplementationAgent
from agents.testing_agent import TestingAgent
from agents.documentation_agent import DocumentationAgent
from core.models import Task, TaskType, TaskStatus
from core.coordination.task_coordinator import TaskCoordinator
from core.coordination.conflict_resolver import ConflictResolver


@pytest.fixture
def mock_coordinator():
    """Create a mock TaskCoordinator."""
    coordinator = Mock(spec=TaskCoordinator)
    coordinator.register_subagent = AsyncMock(return_value=True)
    coordinator.claim_task = AsyncMock(return_value=None)
    coordinator.complete_task = AsyncMock()
    return coordinator


@pytest.fixture
def mock_conflict_resolver():
    """Create a mock ConflictResolver."""
    resolver = Mock(spec=ConflictResolver)
    resolver.analyze_file_dependencies = AsyncMock(return_value=set())
    resolver.acquire_locks = AsyncMock(return_value=True)
    resolver.release_locks = AsyncMock()
    return resolver


@pytest.mark.asyncio
async def test_full_workflow_with_adapters(
    mock_coordinator,
    mock_conflict_resolver,
    mock_context_provider,
    mock_filesystem,
    mock_template_engine
):
    """Test complete workflow: implementation -> testing -> documentation."""
    
    # Configure mock returns for specific calls
    
    # 1. Service Code (Implementation)
    mock_template_engine.generate_service.return_value = """
import asyncio
from .core.services.base_service import BaseAgentService
from .core.config.settings import MEMORY_SERVER_URL
from .core.lib.memory_client import AsyncMemoryClient

class AuthService(BaseAgentService):
    def __init__(self):
        super().__init__('auth')
        self.memory_client = AsyncMemoryClient()

    async def process_task(self, task):
        pass
"""

    # 2. Test Code (Testing)
    mock_template_engine.generate_test.return_value = """
import pytest
import asyncio
from auth_service import AuthService

@pytest.mark.asyncio
async def test_auth_service():
    service = AuthService()
    assert service is not None
"""

    # 3. Documentation (Docstrings)
    # This must return the full code with docstrings added
    mock_template_engine.generate_documentation.return_value = '''"""Auth Service module."""

import asyncio
from .core.services.base_service import BaseAgentService
from .core.config.settings import MEMORY_SERVER_URL
from .core.lib.memory_client import AsyncMemoryClient

class AuthService(BaseAgentService):
    """Auth Service class."""
    def __init__(self):
        """Initialize service."""
        super().__init__('auth')
        self.memory_client = AsyncMemoryClient()

    async def process_task(self, task):
        """Process a task."""
        pass
'''

    # 1. Create Agents
    impl_agent = ImplementationAgent(
        subagent_id="impl-1",
        coordinator=mock_coordinator,
        conflict_resolver=mock_conflict_resolver,
        context_provider=mock_context_provider,
        filesystem=mock_filesystem,
        template_engine=mock_template_engine
    )
    
    test_agent = TestingAgent(
        subagent_id="test-1",
        coordinator=mock_coordinator,
        conflict_resolver=mock_conflict_resolver,
        context_provider=mock_context_provider,
        filesystem=mock_filesystem,
        template_engine=mock_template_engine
    )
    
    doc_agent = DocumentationAgent(
        subagent_id="doc-1",
        coordinator=mock_coordinator,
        conflict_resolver=mock_conflict_resolver,
        context_provider=mock_context_provider,
        filesystem=mock_filesystem,
        template_engine=mock_template_engine
    )
    
    # 2. Execute Implementation Task
    impl_task = Task(
        id="task-1",
        type=TaskType.IMPLEMENTATION,
        description="Create auth service",
        files=["auth_service.py"]
    )
    
    impl_result = await impl_agent.execute_task(impl_task)
    
    assert impl_result.status == TaskStatus.COMPLETED
    assert "auth_service.py" in impl_result.files_modified
    
    # Verify implementation artifacts
    mock_template_engine.generate_service.assert_called()
    mock_filesystem.write_file.assert_called()
    
    # 3. Execute Testing Task
    # Mock reading the implementation file
    mock_filesystem.read_file.return_value = "class AuthService: pass"
    mock_filesystem.file_exists.return_value = True
    
    test_task = Task(
        id="task-2",
        type=TaskType.TESTING,
        description="Test auth service",
        files=["auth_service.py"] # TestingAgent derives test file name from source
    )
    
    test_result = await test_agent.execute_task(test_task)
    
    assert test_result.status == TaskStatus.COMPLETED
    # Should generate test_auth_service.py
    assert any("test_auth_service.py" in f for f in test_result.files_modified)
    
    # Verify testing artifacts
    mock_template_engine.generate_test.assert_called()
    
    # 4. Execute Documentation Task
    doc_task = Task(
        id="task-3",
        type=TaskType.DOCUMENTATION,
        description="Document auth service",
        files=["auth_service.py"]
    )
    
    # Mock filesystem reading the service file again (might have been overwritten by other calls)
    mock_filesystem.read_file.return_value = "class AuthService: pass"
    
    doc_result = await doc_agent.execute_task(doc_task)
    
    assert doc_result.status == TaskStatus.COMPLETED
    assert "auth_service.py" in doc_result.files_modified
    
    # Verify documentation artifacts
    mock_template_engine.generate_documentation.assert_called()
    
    # Final check: All adapters were used correctly across the workflow
    assert mock_context_provider.load_context.call_count >= 1
    assert mock_filesystem.write_file.call_count >= 2 # Impl + Test
