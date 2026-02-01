"""
Pytest configuration and fixtures for the parallel subagent test suite.

This module provides common fixtures and configuration for all tests,
including hypothesis settings and test utilities.
"""

import pytest
from hypothesis import settings, Verbosity, Phase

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
