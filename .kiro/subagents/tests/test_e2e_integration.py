"""
End-to-End Integration Tests.

This module tests the complete system with real plugin factories and adapters,
verifying that plugins can be switched and used effectively by agents.
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock

from factory.plugin_factory import get_plugin_factory, register_plugin
from plugins.kiro.kiro_factory import KiroPluginFactory
from plugins.studio.studio_factory import StudioPluginFactory
from agents.implementation_agent import ImplementationAgent
from core.models import Task, TaskType, TaskStatus
from core.coordination.task_coordinator import TaskCoordinator
from core.coordination.conflict_resolver import ConflictResolver

# Ensure plugins are registered
register_plugin("kiro", KiroPluginFactory)
register_plugin("studio", StudioPluginFactory)

@pytest.fixture
def mock_kiro_tools():
    """Mock Kiro tools object."""
    tools = Mock()
    tools.readFile = AsyncMock(return_value="content must be long enough for context")
    tools.fsWrite = AsyncMock()
    tools.strReplace = AsyncMock()
    tools.executePwsh = AsyncMock(return_value="success")
    tools.listDirectory = AsyncMock(return_value="- file.py")
    return tools

@pytest.fixture
def mock_llm_client():
    """Mock LLM client."""
    client = Mock()
    # Return valid python code that passes ImplementationAgent validation
    valid_code = """
import asyncio
from typing import Any
from .core.services.base_service import BaseAgentService
from .core.config.settings import MEMORY_SERVER_URL
from .core.lib.memory_client import AsyncMemoryClient

class Service(BaseAgentService):
    def __init__(self):
        super().__init__('service')
        self.memory_client = AsyncMemoryClient()

    async def process_task(self, task) -> Any:
        pass
"""
    client.generate = AsyncMock(return_value=valid_code)
    return client

@pytest.fixture
def coordinator():
    """Create coordinator."""
    return Mock(spec=TaskCoordinator)

@pytest.fixture
def resolver():
    """Create conflict resolver."""
    res = Mock(spec=ConflictResolver)
    res.analyze_file_dependencies = AsyncMock(return_value=set())
    res.acquire_locks = AsyncMock(return_value=True)
    res.release_locks = AsyncMock()
    return res

@pytest.mark.asyncio
async def test_kiro_plugin_e2e(mock_kiro_tools, mock_llm_client, coordinator, resolver):
    """Test complete workflow with Kiro plugin."""
    # Get Kiro factory
    factory = get_plugin_factory("kiro")
    assert factory.get_plugin_name() == "kiro"
    
    # Create adapters
    context = factory.create_context_provider(kiro_tools=mock_kiro_tools)
    filesystem = factory.create_filesystem_adapter(kiro_tools=mock_kiro_tools)
    template = factory.create_template_engine(llm_client=mock_llm_client)
    
    # Create agent
    agent = ImplementationAgent(
        subagent_id="impl-kiro",
        coordinator=coordinator,
        conflict_resolver=resolver,
        context_provider=context,
        filesystem=filesystem,
        template_engine=template
    )
    
    # Execute task
    task = Task(
        id="task-kiro",
        type=TaskType.IMPLEMENTATION,
        description="Create service",
        files=["service.py"]
    )
    
    # Mock context loading
    # We need to ensure context is loaded so template engine has data
    # KiroContextProvider uses tools.readFile, which we mocked
    
    result = await agent.execute_task(task)
    
    assert result.status == TaskStatus.COMPLETED
    assert "service.py" in result.files_modified
    
    # Verify Kiro tools were used
    mock_kiro_tools.fsWrite.assert_called()

@pytest.mark.asyncio
async def test_studio_plugin_e2e(mock_llm_client, coordinator, resolver, tmp_path):
    """Test complete workflow with Studio plugin."""
    # Get Studio factory
    factory = get_plugin_factory("studio")
    assert factory.get_plugin_name() == "studio"
    
    # Create adapters
    # For filesystem, we want to use the real one but in a temp dir if possible
    # But StudioFileSystemAdapter uses aiofiles which might fail if not installed
    # So we'll mock the internal file ops or just let it fail gracefully?
    # Actually, StudioFileSystemAdapter has a fallback to standard open().
    # Let's try to use it with a tmp path.
    
    context = factory.create_context_provider()
    filesystem = factory.create_filesystem_adapter()
    template = factory.create_template_engine(llm_client=mock_llm_client)
    
    # We need to monkeypatch the filesystem adapter to use tmp_path
    # or just let it write to a file we control
    test_file = tmp_path / "studio_service.py"
    task_file = str(test_file)
    
    # Create agent
    agent = ImplementationAgent(
        subagent_id="impl-studio",
        coordinator=coordinator,
        conflict_resolver=resolver,
        context_provider=context,
        filesystem=filesystem,
        template_engine=template
    )
    
    # Execute task
    task = Task(
        id="task-studio",
        type=TaskType.IMPLEMENTATION,
        description="Create service",
        files=[task_file]
    )
    
    # We need to mock execute_command since we don't want to run real pytest
    filesystem.execute_command = AsyncMock(return_value="tests passed")
    
    result = await agent.execute_task(task)
    
    assert result.status == TaskStatus.COMPLETED
    assert task_file in result.files_modified
    
    # Verify file was written
    assert test_file.exists()
    content = test_file.read_text(encoding='utf-8')
    assert "class Service" in content

@pytest.mark.asyncio
async def test_plugin_switching(mock_kiro_tools, mock_llm_client, coordinator, resolver, tmp_path):
    """Test switching between plugins."""
    
    # 1. Use Kiro Plugin
    kiro_factory = get_plugin_factory("kiro")
    kiro_fs = kiro_factory.create_filesystem_adapter(kiro_tools=mock_kiro_tools)
    
    # 2. Use Studio Plugin
    studio_factory = get_plugin_factory("studio")
    studio_fs = studio_factory.create_filesystem_adapter()
    
    # Verify they are different
    assert kiro_fs.__class__.__name__ == "KiroFileSystemAdapter"
    assert studio_fs.__class__.__name__ == "StudioFileSystemAdapter"
    
    # Verify both can be created from the same registry
    assert get_plugin_factory("kiro") is not get_plugin_factory("studio")
