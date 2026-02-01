"""
Pytest configuration and fixtures for the parallel subagent test suite.

This module provides common fixtures and configuration for all tests,
including hypothesis settings and test utilities.
"""

import pytest
from unittest.mock import Mock, AsyncMock
from hypothesis import settings, Verbosity, Phase

from core.interfaces.context_provider import ContextProvider
from core.interfaces.filesystem_adapter import FileSystemAdapter
from core.interfaces.template_engine import TemplateEngine

# Configure hypothesis for property-based testing
settings.register_profile(
    "default",
    max_examples=100,  # Minimum 100 iterations per property test
    verbosity=Verbosity.normal,
    phases=[Phase.explicit, Phase.reuse, Phase.generate, Phase.target, Phase.shrink],
    deadline=None,  # Disable deadline for async tests
)

settings.register_profile(
    "ci",
    max_examples=200,  # More thorough testing in CI
    verbosity=Verbosity.verbose,
    deadline=None,
)

settings.register_profile(
    "dev",
    max_examples=50,  # Faster feedback during development
    verbosity=Verbosity.normal,
    deadline=None,
)

# Load the default profile
settings.load_profile("default")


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
    
    # Default read_file behavior returns valid python code
    fs.read_file = AsyncMock(return_value="""
import asyncio
from .core.config.settings import MEMORY_SERVER_URL

async def example_function():
    pass
""")
    fs.execute_command = AsyncMock(return_value="tests passed")
    fs.file_exists = AsyncMock(return_value=True)
    fs.list_files = AsyncMock(return_value=["file1.py", "file2.py"])
    fs.create_directory = AsyncMock()
    return fs


@pytest.fixture
def mock_template_engine():
    """Mock template engine for testing."""
    engine = Mock(spec=TemplateEngine)
    
    # Return valid Python code for services that passes ImplementationAgent validation
    valid_service_code = """
import asyncio
from .core.services.base_service import BaseAgentService
from .core.config.settings import MEMORY_SERVER_URL
from .core.lib.memory_client import AsyncMemoryClient

class ExampleService(BaseAgentService):
    def __init__(self):
        super().__init__('example')
        self.memory_client = AsyncMemoryClient()

    async def process_task(self, task):
        pass
"""
    engine.generate_service = AsyncMock(return_value=valid_service_code)
    engine.generate_function = AsyncMock(return_value="async def example(): pass")
    engine.generate_test = AsyncMock(return_value="import pytest\n@pytest.mark.asyncio\nasync def test_example(): pass")
    engine.generate_documentation = AsyncMock(return_value="# Documentation")
    engine.validate_generated_code = AsyncMock(return_value=(True, []))
    return engine


@pytest.fixture
def sample_task_data():
    """Provide sample task data for testing."""
    return {
        "id": "task-001",
        "type": "implementation",
        "description": "Add user authentication endpoint",
        "files": [".core/services/auth_service.py"],
        "dependencies": [],
        "priority": 0,
    }


@pytest.fixture
def sample_file_lock_data():
    """Provide sample file lock data for testing."""
    import time
    return {
        "file_path": "test.py",
        "locked_by": "subagent-1",
        "locked_at": time.time(),
        "expires_at": time.time() + 30.0,
    }


@pytest.fixture
def sample_subagent_info_data():
    """Provide sample subagent info data for testing."""
    return {
        "subagent_id": "impl-agent-1",
        "specialization": "implementation",
        "status": "idle",
        "current_task": None,
        "tasks_completed": 0,
        "tasks_failed": 0,
    }


@pytest.fixture
def sample_task_result_data():
    """Provide sample task result data for testing."""
    return {
        "task_id": "task-001",
        "status": "completed",
        "files_modified": [".core/services/auth_service.py"],
        "duration": 45.5,
        "error_message": None,
        "follow_up_tasks": ["task-002"],
    }
