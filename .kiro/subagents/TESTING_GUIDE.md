# Subagents Testing Guide

**Version:** 1.0  
**Date:** January 29, 2026  
**Purpose:** Comprehensive guide for testing the subagents system

---

## Table of Contents

1. [Testing Philosophy](#testing-philosophy)
2. [Test Structure](#test-structure)
3. [Running Tests](#running-tests)
4. [Writing Tests](#writing-tests)
5. [Mock Fixtures](#mock-fixtures)
6. [Integration Testing](#integration-testing)
7. [Troubleshooting](#troubleshooting)

---

## Testing Philosophy

The subagents system uses a layered testing approach:

1. **Unit Tests** - Test individual components in isolation
2. **Integration Tests** - Test adapter integration with real tools
3. **End-to-End Tests** - Test complete workflows across plugins
4. **Interface Compliance Tests** - Verify adapters implement interfaces correctly

**Key Principles:**
- Tests should be fast and reliable
- Use mocks for external dependencies
- Integration tests should be marked and skippable
- All adapters must pass interface compliance tests

---

## Test Structure

```
.kiro/subagents/
├── core/
│   └── tests/
│       ├── test_coordination.py
│       ├── test_utils.py
│       └── test_interfaces_compliance.py
├── agents/
│   └── tests/
│       ├── conftest.py
│       ├── test_specialized_subagent.py
│       ├── test_implementation_agent.py
│       ├── test_testing_agent.py
│       ├── test_documentation_agent.py
│       └── test_refactoring_agent.py
├── plugins/
│   ├── kiro/
│   │   └── tests/
│   │       ├── conftest.py
│   │       ├── test_kiro_context_provider.py
│   │       ├── test_kiro_filesystem_adapter.py
│   │       ├── test_kiro_template_engine.py
│   │       ├── test_utils.py
│   │       └── test_integration_real_tools.py
│   └── studio/
│       └── tests/
│           └── (similar structure)
└── tests/
    ├── conftest.py
    └── test_e2e_integration.py
```

---

## Running Tests

### Run All Tests

```bash
cd .kiro/subagents
pytest -v
```

### Run Specific Test Suite

```bash
# Core tests
pytest core/tests/ -v

# Agent tests
pytest agents/tests/ -v

# Kiro plugin tests
pytest plugins/kiro/tests/ -v

# Studio plugin tests
pytest plugins/studio/tests/ -v

# E2E tests
pytest tests/ -v
```

### Run Specific Test File

```bash
pytest plugins/kiro/tests/test_kiro_context_provider.py -v
```

### Run Specific Test

```bash
pytest plugins/kiro/tests/test_kiro_context_provider.py::test_load_context -v
```

### Run with Coverage

```bash
pytest --cov=plugins/kiro --cov-report=html
```

### Run Integration Tests Only

```bash
pytest -v -m integration
```

### Skip Integration Tests

```bash
pytest -v -m "not integration"
```

---

## Writing Tests

### Unit Test Template

```python
import pytest
from unittest.mock import Mock, AsyncMock
from plugins.kiro import KiroContextProvider

@pytest.mark.asyncio
async def test_context_provider_load_context(mock_kiro_tools):
    """Test that context provider loads context correctly."""
    # Arrange
    provider = KiroContextProvider(mock_kiro_tools)
    
    # Act
    context = await provider.load_context()
    
    # Assert
    assert "tech" in context
    assert "conventions" in context
    assert len(context["tech"]) > 0
    
    # Verify mock was called
    mock_kiro_tools.readFile.assert_called()
```

### Integration Test Template

```python
import pytest

# Mark as integration test
pytestmark = pytest.mark.integration

@pytest.mark.asyncio
async def test_filesystem_adapter_with_real_tools(kiro_tools, tmp_path):
    """Test filesystem adapter with real Kiro tools."""
    # Arrange
    adapter = KiroFileSystemAdapter(kiro_tools)
    test_file = tmp_path / "test.py"
    
    # Act
    await adapter.write_file(str(test_file), "print('hello')")
    content = await adapter.read_file(str(test_file))
    
    # Assert
    assert "hello" in content
    assert test_file.exists()
```

### Interface Compliance Test Template

```python
import pytest
from core.interfaces.context_provider import ContextProvider

@pytest.mark.asyncio
async def test_context_provider_interface_compliance(context_provider):
    """Test that provider implements ContextProvider interface."""
    # Verify it's an instance of the interface
    assert isinstance(context_provider, ContextProvider)
    
    # Test load_context returns Dict[str, str]
    context = await context_provider.load_context()
    assert isinstance(context, dict)
    assert all(isinstance(k, str) and isinstance(v, str) for k, v in context.items())
    
    # Test get_validation_rules returns Dict[str, Any]
    rules = context_provider.get_validation_rules()
    assert isinstance(rules, dict)
    
    # Test get_template_config returns Dict[str, Any]
    config = context_provider.get_template_config()
    assert isinstance(config, dict)
```

---

## Mock Fixtures

### Core Mock Fixtures

Located in `conftest.py` files:

```python
import pytest
from unittest.mock import Mock, AsyncMock

@pytest.fixture
def mock_kiro_tools():
    """Mock Kiro tools for testing."""
    tools = Mock()
    tools.readFile = AsyncMock(return_value="mock content")
    tools.fsWrite = AsyncMock()
    tools.strReplace = AsyncMock()
    tools.executePwsh = AsyncMock(return_value="mock output")
    return tools

@pytest.fixture
def mock_context_provider():
    """Mock context provider for testing."""
    provider = Mock(spec=ContextProvider)
    provider.load_context = AsyncMock(return_value={
        "tech": "Python 3.10+",
        "conventions": "Use async/await"
    })
    provider.get_validation_rules = Mock(return_value={
        "required_imports": [],
        "async_required": True
    })
    provider.get_template_config = Mock(return_value={
        "test_framework": "pytest"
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

### Using Fixtures

```python
@pytest.mark.asyncio
async def test_with_fixtures(mock_kiro_tools, mock_context_provider):
    """Test using multiple fixtures."""
    provider = KiroContextProvider(mock_kiro_tools)
    context = await provider.load_context()
    
    # Fixtures are automatically injected
    assert context is not None
```

---

## Integration Testing

### Setting Up Integration Tests

1. **Mark tests as integration:**

```python
import pytest

pytestmark = pytest.mark.integration

@pytest.mark.asyncio
async def test_with_real_tools(kiro_tools):
    """This test will only run when -m integration is specified."""
    pass
```

2. **Create fixtures for real tools:**

```python
@pytest.fixture
def kiro_tools():
    """Fixture for real Kiro tools (requires Kiro environment)."""
    # This would be provided by the Kiro test environment
    # For now, skip if not available
    pytest.skip("Real Kiro tools not available")
```

3. **Run integration tests:**

```bash
# Run only integration tests
pytest -v -m integration

# Skip integration tests
pytest -v -m "not integration"
```

### Integration Test Best Practices

1. **Use temporary directories:**

```python
@pytest.mark.asyncio
async def test_file_operations(kiro_tools, tmp_path):
    """Use tmp_path for file operations."""
    test_file = tmp_path / "test.py"
    await adapter.write_file(str(test_file), "content")
    assert test_file.exists()
```

2. **Clean up after tests:**

```python
@pytest.fixture
async def cleanup_files():
    """Fixture to clean up test files."""
    files_to_cleanup = []
    
    yield files_to_cleanup
    
    # Cleanup
    for file in files_to_cleanup:
        if file.exists():
            file.unlink()
```

3. **Handle timeouts:**

```python
@pytest.mark.asyncio
@pytest.mark.timeout(30)  # 30 second timeout
async def test_slow_operation(kiro_tools):
    """Test with timeout to prevent hanging."""
    result = await slow_operation()
    assert result is not None
```

---

## Troubleshooting

### Common Issues

#### Issue: Tests fail with "Module not found"

**Solution:**
```bash
# Ensure you're in the correct directory
cd .kiro/subagents

# Or add to PYTHONPATH
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
pytest -v
```

#### Issue: Async tests not running

**Solution:**
```python
# Ensure you have pytest-asyncio installed
pip install pytest-asyncio

# Mark tests with @pytest.mark.asyncio
@pytest.mark.asyncio
async def test_async_function():
    result = await async_operation()
    assert result is not None
```

#### Issue: Mock not being called

**Solution:**
```python
# Verify mock setup
mock_tool.method = AsyncMock(return_value="value")

# Check if mock was called
mock_tool.method.assert_called()
mock_tool.method.assert_called_once()
mock_tool.method.assert_called_with(expected_arg)
```

#### Issue: Integration tests hanging

**Solution:**
```python
# Add timeout
@pytest.mark.timeout(30)
async def test_operation():
    pass

# Or use asyncio timeout
async with asyncio.timeout(30):
    result = await operation()
```

#### Issue: Fixtures not found

**Solution:**
```python
# Ensure conftest.py is in the correct location
# Fixtures should be in conftest.py in the same directory or parent

# Check fixture scope
@pytest.fixture(scope="function")  # Default
@pytest.fixture(scope="module")    # Shared across module
@pytest.fixture(scope="session")   # Shared across session
```

---

## Test Coverage Goals

### Current Coverage

| Component | Coverage | Tests | Status |
|-----------|----------|-------|--------|
| Kiro Plugin | 100% | 28 | ✅ |
| Kiro Utils | 100% | 24 | ✅ |
| Core Interfaces | 100% | 15 | ✅ |
| Agents | TBD | TBD | 🚀 |
| Studio Plugin | TBD | TBD | 📋 |

### Coverage Goals

- **Unit Tests:** 100% coverage for all adapters
- **Integration Tests:** At least 1 test per adapter method
- **E2E Tests:** At least 3 complete workflows
- **Interface Compliance:** 100% coverage for all interfaces

---

## Continuous Integration

### GitHub Actions Example

```yaml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    
    steps:
    - uses: actions/checkout@v2
    
    - name: Set up Python
      uses: actions/setup-python@v2
      with:
        python-version: '3.10'
    
    - name: Install dependencies
      run: |
        pip install -r requirements.txt
        pip install pytest pytest-asyncio pytest-cov
    
    - name: Run unit tests
      run: |
        cd .kiro/subagents
        pytest -v -m "not integration" --cov=. --cov-report=xml
    
    - name: Upload coverage
      uses: codecov/codecov-action@v2
```

---

## Best Practices

1. **Test Naming:**
   - Use descriptive names: `test_context_provider_loads_steering_files`
   - Follow pattern: `test_<component>_<action>_<expected_result>`

2. **Test Organization:**
   - One test file per module
   - Group related tests in classes
   - Use fixtures for common setup

3. **Assertions:**
   - Use specific assertions: `assert x == y` not `assert x`
   - Include helpful messages: `assert x == y, f"Expected {y}, got {x}"`
   - Test both success and failure cases

4. **Mocking:**
   - Mock external dependencies
   - Don't mock the code under test
   - Verify mocks were called correctly

5. **Async Testing:**
   - Always use `@pytest.mark.asyncio`
   - Use `AsyncMock` for async functions
   - Handle timeouts appropriately

---

## Resources

- **pytest Documentation:** https://docs.pytest.org/
- **pytest-asyncio:** https://pytest-asyncio.readthedocs.io/
- **unittest.mock:** https://docs.python.org/3/library/unittest.mock.html
- **Coverage.py:** https://coverage.readthedocs.io/

---

**Version:** 1.0  
**Last Updated:** January 29, 2026  
**Maintainer:** Team Kiro
