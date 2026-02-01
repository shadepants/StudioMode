"""
Unit tests for DocumentationAgent.

This test file validates the DocumentationAgent's ability to generate and
validate documentation including docstrings, README updates, and guides.
"""

import pytest
import asyncio
from pathlib import Path
from typing import Dict, Any
from unittest.mock import Mock, AsyncMock

# Import the agent and dependencies
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.documentation_agent import DocumentationAgent
from core.models import Task, TaskType, TaskStatus
from core.coordination.task_coordinator import TaskCoordinator
from core.coordination.conflict_resolver import ConflictResolver
from core.interfaces.context_provider import ContextProvider
from core.interfaces.filesystem_adapter import FileSystemAdapter
from core.interfaces.template_engine import TemplateEngine


@pytest.fixture
def mock_coordinator():
    """Create a mock TaskCoordinator."""
    return Mock(spec=TaskCoordinator)


@pytest.fixture
def mock_conflict_resolver():
    """Create a mock ConflictResolver."""
    return Mock(spec=ConflictResolver)


@pytest.fixture
def mock_context_provider():
    """Create a mock ContextProvider."""
    provider = Mock(spec=ContextProvider)
    provider.load_context = AsyncMock(return_value={
        "tech": "Tech Stack Context",
        "structure": "Structure Context"
    })
    provider.get_validation_rules = Mock(return_value={})
    return provider


@pytest.fixture
def mock_filesystem():
    """Create a mock FileSystemAdapter."""
    filesystem = Mock(spec=FileSystemAdapter)
    filesystem.write_file = AsyncMock()
    filesystem.modify_file = AsyncMock()
    # Default read_file behavior
    filesystem.read_file = AsyncMock(return_value="# Existing code")
    filesystem.file_exists = AsyncMock(return_value=True)
    return filesystem


@pytest.fixture
def mock_template_engine():
    """Create a mock TemplateEngine."""
    engine = Mock(spec=TemplateEngine)
    engine.generate_documentation = AsyncMock(return_value="Generated Documentation")
    return engine


@pytest.fixture
async def documentation_agent(
    mock_coordinator,
    mock_conflict_resolver,
    mock_context_provider,
    mock_filesystem,
    mock_template_engine
):
    """Create a DocumentationAgent instance for testing."""
    agent = DocumentationAgent(
        subagent_id="doc-agent-test",
        coordinator=mock_coordinator,
        conflict_resolver=mock_conflict_resolver,
        context_provider=mock_context_provider,
        filesystem=mock_filesystem,
        template_engine=mock_template_engine
    )
    
    return agent


@pytest.mark.asyncio
async def test_documentation_agent_initialization(documentation_agent):
    """Test that DocumentationAgent initializes correctly."""
    assert documentation_agent.subagent_id == "doc-agent-test"
    assert documentation_agent.specialization == "documentation"
    assert documentation_agent.coordinator is not None
    assert documentation_agent.conflict_resolver is not None
    assert documentation_agent.template_engine is not None


@pytest.mark.asyncio
async def test_analyze_documentation_needs_docstrings(documentation_agent, mock_filesystem):
    """Test analysis of docstring documentation needs."""
    task = Task(
        id="task-1",
        type=TaskType.DOCUMENTATION,
        description="Add docstrings to the authentication module",
        files=["auth.py"]
    )
    
    analysis = await documentation_agent._analyze_documentation_needs(task)
    
    assert 'docstrings' in analysis['doc_types']
    assert 'auth.py' in analysis['source_files']
    assert analysis['description'] == task.description
    mock_filesystem.read_file.assert_called_with("auth.py")


@pytest.mark.asyncio
async def test_analyze_documentation_needs_readme(documentation_agent, mock_filesystem):
    """Test analysis of README documentation needs."""
    task = Task(
        id="task-2",
        type=TaskType.DOCUMENTATION,
        description="Update README with new authentication features",
        files=["README.md"]
    )
    
    analysis = await documentation_agent._analyze_documentation_needs(task)
    
    assert 'readme' in analysis['doc_types']
    assert 'README.md' in analysis['readme_files']


@pytest.mark.asyncio
async def test_analyze_documentation_needs_guide(documentation_agent):
    """Test analysis of guide documentation needs."""
    task = Task(
        id="task-3",
        type=TaskType.DOCUMENTATION,
        description="Create user guide for authentication",
        files=["docs/auth-guide.md"]
    )
    
    analysis = await documentation_agent._analyze_documentation_needs(task)
    
    assert 'guide' in analysis['doc_types']
    assert 'docs/auth-guide.md' in analysis['guide_files']


@pytest.mark.asyncio
async def test_execute_task_logic_docstrings(
    documentation_agent,
    mock_filesystem,
    mock_template_engine
):
    """Test execution of docstring generation task."""
    task = Task(
        id="task-doc-1",
        type=TaskType.DOCUMENTATION,
        description="Generate docstrings for test module",
        files=["test_module.py"]
    )
    
    # Mock reading file
    mock_filesystem.read_file.return_value = "def test(): pass"
    
    # Mock generation to return valid code with docstrings
    valid_docstring_code = '''"""Module docstring."""

def test():
    """Test function docstring."""
    pass
'''
    mock_template_engine.generate_documentation.return_value = valid_docstring_code
    
    files_modified = await documentation_agent._execute_task_logic(task)
    
    # Should modify the file
    assert "test_module.py" in files_modified
    
    # Verify template engine called
    mock_template_engine.generate_documentation.assert_called()
    
    # Verify write (or modify if file exists)
    assert mock_filesystem.write_file.called or mock_filesystem.modify_file.called


@pytest.mark.asyncio
async def test_execute_task_logic_readme(
    documentation_agent,
    mock_filesystem,
    mock_template_engine
):
    """Test execution of README update task."""
    task = Task(
        id="task-doc-2",
        type=TaskType.DOCUMENTATION,
        description="Update README with new features",
        files=["README.md"]
    )
    
    # Mock generation to return valid markdown
    valid_readme = """# Project Title

Project description that is long enough to pass validation.
It needs to be at least 50 characters long to be considered valid.
This should be enough text now.
"""
    mock_template_engine.generate_documentation.return_value = valid_readme
    
    files_modified = await documentation_agent._execute_task_logic(task)
    
    # Should return the README file
    assert 'README.md' in files_modified
    
    # Verify template engine called for README
    mock_template_engine.generate_documentation.assert_called()


@pytest.mark.asyncio
async def test_validate_results_no_files_modified(documentation_agent):
    """Test validation fails when no files are modified."""
    task = Task(
        id="task-doc-4",
        type=TaskType.DOCUMENTATION,
        description="Document something",
        files=["test.py"]
    )
    
    errors = await documentation_agent._validate_results(task, [])
    
    assert any('No documentation files were generated' in error for error in errors)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
