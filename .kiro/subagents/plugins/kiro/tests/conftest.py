"""
Pytest configuration and fixtures for Kiro plugin tests.

This module provides shared fixtures for testing the Kiro plugin adapters
with mocked Kiro tools.
"""

import pytest
from unittest.mock import Mock, AsyncMock


@pytest.fixture
def mock_kiro_tools():
    """
    Create a mock Kiro tools object for testing.
    
    This fixture provides a mock object with all Kiro tool methods
    configured as AsyncMock objects. Tests can configure return values
    and verify method calls.
    
    Returns:
        Mock object with Kiro tool methods
    """
    tools = Mock()
    
    # File operations
    tools.fsWrite = AsyncMock()
    tools.strReplace = AsyncMock()
    tools.readFile = AsyncMock(return_value="mock file content")
    tools.deleteFile = AsyncMock()
    
    # Command execution
    tools.executePwsh = AsyncMock(return_value="mock command output")
    
    # Directory operations
    tools.listDirectory = AsyncMock(return_value="""Directory: test/
- test/file1.py
- test/file2.py
d test/subdir/
""")
    
    # File search
    tools.fileSearch = AsyncMock(return_value=["file1.py", "file2.py"])
    tools.grepSearch = AsyncMock(return_value="mock search results")
    
    return tools


@pytest.fixture
def mock_llm_client():
    """
    Create a mock LLM client for testing template engine.
    
    This fixture provides a mock LLM client with a generate method
    that returns mock generated code.
    
    Returns:
        Mock LLM client
    """
    client = Mock()
    client.generate = AsyncMock(return_value="""
async def generated_function():
    '''Generated function.'''
    pass
""")
    return client


@pytest.fixture
def sample_context():
    """
    Provide sample context data for testing.
    
    Returns:
        Dictionary with sample context data
    """
    return {
        "tech": "Python 3.10+, FastAPI, AsyncMemoryClient",
        "structure": "Core modules in .core/, services in .core/services/",
        "conventions": "Use async/await, import from .core.config.settings",
        "product": "Studio Mode autonomous multi-agent system"
    }


@pytest.fixture
def sample_validation_rules():
    """
    Provide sample validation rules for testing.
    
    Returns:
        Dictionary with sample validation rules
    """
    return {
        "required_imports": [
            "from .core.config.settings import",
            "from .core.services.base_service import BaseAgentService"
        ],
        "forbidden_imports": ["import os.environ"],
        "required_base_class": "BaseAgentService",
        "async_required": True,
        "memory_client_pattern": "AsyncMemoryClient",
        "config_import_pattern": "from .core.config.settings"
    }


@pytest.fixture
def sample_template_config():
    """
    Provide sample template configuration for testing.
    
    Returns:
        Dictionary with sample template configuration
    """
    return {
        "service_template": "studio_mode",
        "function_template": "async_first",
        "test_framework": "pytest",
        "test_style": "property_based",
        "doc_style": "google",
        "import_style": "absolute_from_core"
    }
