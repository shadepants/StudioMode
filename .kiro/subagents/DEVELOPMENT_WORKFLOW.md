# Subagents Development Workflow

**Version:** 1.0  
**Date:** January 29, 2026  
**Purpose:** Guide for developers working on the subagents system

---

## Table of Contents

1. [Getting Started](#getting-started)
2. [Development Setup](#development-setup)
3. [Daily Workflow](#daily-workflow)
4. [Code Standards](#code-standards)
5. [Git Workflow](#git-workflow)
6. [Testing Workflow](#testing-workflow)
7. [Documentation Workflow](#documentation-workflow)
8. [Common Tasks](#common-tasks)

---

## Getting Started

### Prerequisites

- Python 3.10+
- Git
- IDE with Python support (VS Code, PyCharm, or Kiro IDE)
- Basic understanding of async/await patterns
- Familiarity with pytest

### Initial Setup

```bash
# Clone repository
git clone <repository-url>
cd StudioMode

# Navigate to subagents directory
cd .kiro/subagents

# Create virtual environment (optional but recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install development dependencies
pip install pytest pytest-asyncio pytest-cov black isort mypy

# Verify installation
pytest --version
python --version
```

---

## Development Setup

### IDE Configuration

#### VS Code

Create `.vscode/settings.json`:

```json
{
  "python.linting.enabled": true,
  "python.linting.pylintEnabled": false,
  "python.linting.flake8Enabled": true,
  "python.formatting.provider": "black",
  "python.testing.pytestEnabled": true,
  "python.testing.unittestEnabled": false,
  "editor.formatOnSave": true,
  "editor.codeActionsOnSave": {
    "source.organizeImports": true
  }
}
```

#### PyCharm

1. Set Python interpreter to project venv
2. Enable pytest as test runner
3. Configure Black as formatter
4. Enable type checking with mypy

### Environment Variables

Create `.env` file (not committed):

```bash
# LLM Configuration
OPENAI_API_KEY=your_key_here
ANTHROPIC_API_KEY=your_key_here

# Development Settings
DEBUG=true
LOG_LEVEL=DEBUG
```

---

## Daily Workflow

### Starting Work

```bash
# 1. Pull latest changes
git pull origin main

# 2. Create feature branch
git checkout -b feature/your-feature-name

# 3. Verify tests pass
cd .kiro/subagents
pytest -v

# 4. Start development
```

### During Development

```bash
# Run tests frequently
pytest -v

# Run specific test file
pytest plugins/kiro/tests/test_kiro_context_provider.py -v

# Run with coverage
pytest --cov=plugins/kiro --cov-report=term-missing

# Format code
black .
isort .

# Type check
mypy plugins/kiro/
```

### Before Committing

```bash
# 1. Run all tests
pytest -v

# 2. Check coverage
pytest --cov=. --cov-report=term-missing

# 3. Format code
black .
isort .

# 4. Type check
mypy .

# 5. Review changes
git diff

# 6. Stage and commit
git add .
git commit -m "feat: add new feature"
```

---

## Code Standards

### Python Style Guide

Follow PEP 8 with these specifics:

- **Line Length:** 88 characters (Black default)
- **Imports:** Organized with isort
- **Type Hints:** Required for all public functions
- **Docstrings:** Google style for all public classes and functions

### Example

```python
"""Module for context provider implementation."""

from typing import Dict, Any
from core.interfaces.context_provider import ContextProvider


class KiroContextProvider(ContextProvider):
    """
    Context provider for Kiro IDE environment.
    
    Loads project context from steering files in .kiro/steering/
    and provides validation rules and template configuration.
    
    Args:
        kiro_tools: Kiro IDE tools interface for file operations
    
    Example:
        >>> provider = KiroContextProvider(kiro_tools)
        >>> context = await provider.load_context()
        >>> print(context['tech'])
        'Python 3.10+'
    """
    
    def __init__(self, kiro_tools) -> None:
        """Initialize context provider with Kiro tools."""
        self.tools = kiro_tools
        self._context_cache: Dict[str, str] = {}
    
    async def load_context(self) -> Dict[str, str]:
        """
        Load project context from steering files.
        
        Returns:
            Dictionary mapping context keys to content strings.
            Keys: 'tech', 'conventions', 'structure', 'product'
        
        Raises:
            IOError: If steering files cannot be read
        """
        # Implementation
        pass
```

### Type Hints

```python
# Good: Complete type hints
async def process_task(
    task: Task,
    timeout: float = 30.0
) -> TaskResult:
    """Process task with timeout."""
    pass

# Bad: Missing type hints
async def process_task(task, timeout=30.0):
    """Process task with timeout."""
    pass
```

### Docstrings

```python
# Good: Complete docstring
def calculate_metrics(data: List[float]) -> Dict[str, float]:
    """
    Calculate statistical metrics for data.
    
    Args:
        data: List of numeric values to analyze
    
    Returns:
        Dictionary with keys 'mean', 'median', 'std'
    
    Raises:
        ValueError: If data is empty
    
    Example:
        >>> metrics = calculate_metrics([1.0, 2.0, 3.0])
        >>> print(metrics['mean'])
        2.0
    """
    pass

# Bad: Missing docstring
def calculate_metrics(data: List[float]) -> Dict[str, float]:
    pass
```

---

## Git Workflow

### Branch Naming

- **Feature:** `feature/description`
- **Bug Fix:** `fix/description`
- **Documentation:** `docs/description`
- **Refactor:** `refactor/description`

### Commit Messages

Follow Conventional Commits:

```
<type>(<scope>): <subject>

<body>

<footer>
```

**Types:**
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes (formatting)
- `refactor`: Code refactoring
- `test`: Adding or updating tests
- `chore`: Maintenance tasks

**Examples:**

```bash
# Feature
git commit -m "feat(kiro-plugin): add retry logic with exponential backoff"

# Bug fix
git commit -m "fix(context-provider): handle missing steering files gracefully"

# Documentation
git commit -m "docs(usage): add examples for performance monitoring"

# Test
git commit -m "test(filesystem): add integration tests for real tools"
```

### Pull Request Process

1. **Create PR:**
   - Use descriptive title
   - Fill out PR template
   - Link related issues

2. **PR Checklist:**
   - [ ] All tests pass
   - [ ] Code coverage maintained or improved
   - [ ] Documentation updated
   - [ ] Type hints added
   - [ ] Docstrings complete
   - [ ] No merge conflicts

3. **Review Process:**
   - Request review from team members
   - Address feedback
   - Update PR as needed

4. **Merge:**
   - Squash and merge for clean history
   - Delete branch after merge

---

## Testing Workflow

### Test-Driven Development (TDD)

1. **Write failing test:**

```python
@pytest.mark.asyncio
async def test_new_feature(mock_kiro_tools):
    """Test new feature functionality."""
    provider = KiroContextProvider(mock_kiro_tools)
    result = await provider.new_feature()
    assert result == expected_value
```

2. **Run test (should fail):**

```bash
pytest plugins/kiro/tests/test_kiro_context_provider.py::test_new_feature -v
```

3. **Implement feature:**

```python
async def new_feature(self) -> str:
    """Implement new feature."""
    # Implementation
    return result
```

4. **Run test (should pass):**

```bash
pytest plugins/kiro/tests/test_kiro_context_provider.py::test_new_feature -v
```

5. **Refactor if needed**

### Test Coverage

```bash
# Check coverage
pytest --cov=plugins/kiro --cov-report=html

# Open coverage report
open htmlcov/index.html  # On Mac
start htmlcov/index.html  # On Windows
```

**Coverage Goals:**
- New code: 100% coverage
- Modified code: Maintain or improve coverage
- Overall: Aim for 90%+ coverage

---

## Documentation Workflow

### When to Update Documentation

- **New Feature:** Add to USAGE.md and examples
- **API Change:** Update interface documentation
- **Bug Fix:** Update troubleshooting section
- **Configuration:** Update configuration guide

### Documentation Checklist

- [ ] Update USAGE.md if user-facing
- [ ] Update docstrings in code
- [ ] Add examples if applicable
- [ ] Update TESTING_GUIDE.md if test-related
- [ ] Update PROJECT_STATUS.md if milestone reached

### Documentation Style

```markdown
# Clear Heading

Brief introduction paragraph.

## Subsection

Detailed explanation with:
- Bullet points for lists
- Code blocks for examples
- Tables for comparisons

### Example

\`\`\`python
# Code example with comments
result = await function()
\`\`\`

**Note:** Important information highlighted.
```

---

## Common Tasks

### Adding a New Adapter Method

1. **Update interface:**

```python
# core/interfaces/context_provider.py
class ContextProvider(ABC):
    @abstractmethod
    async def new_method(self, param: str) -> Dict[str, Any]:
        """New method description."""
        pass
```

2. **Implement in plugin:**

```python
# plugins/kiro/kiro_context_provider.py
async def new_method(self, param: str) -> Dict[str, Any]:
    """Implementation of new method."""
    # Implementation
    return result
```

3. **Add tests:**

```python
# plugins/kiro/tests/test_kiro_context_provider.py
@pytest.mark.asyncio
async def test_new_method(mock_kiro_tools):
    """Test new method."""
    provider = KiroContextProvider(mock_kiro_tools)
    result = await provider.new_method("test")
    assert result is not None
```

4. **Update documentation:**

```markdown
# plugins/kiro/USAGE.md

### New Method

\`\`\`python
result = await provider.new_method("param")
\`\`\`
```

### Adding a New Utility Function

1. **Create utility:**

```python
# plugins/kiro/utils/helpers.py
async def new_utility(param: str) -> str:
    """
    New utility function.
    
    Args:
        param: Input parameter
    
    Returns:
        Processed result
    """
    # Implementation
    return result
```

2. **Add tests:**

```python
# plugins/kiro/tests/test_utils.py
@pytest.mark.asyncio
async def test_new_utility():
    """Test new utility function."""
    result = await new_utility("test")
    assert result == "expected"
```

3. **Export from package:**

```python
# plugins/kiro/utils/__init__.py
from .helpers import new_utility

__all__ = ["new_utility"]
```

### Debugging Integration Issues

1. **Enable debug logging:**

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

2. **Add debug prints:**

```python
print(f"DEBUG: Variable value: {variable}")
```

3. **Use pytest verbose mode:**

```bash
pytest -vv -s  # -s shows print statements
```

4. **Use debugger:**

```python
import pdb; pdb.set_trace()  # Add breakpoint
```

5. **Check logs:**

```bash
tail -f logs/test.log
```

---

## Quick Reference

### Common Commands

```bash
# Run all tests
pytest -v

# Run specific test
pytest path/to/test.py::test_name -v

# Run with coverage
pytest --cov=. --cov-report=html

# Format code
black .
isort .

# Type check
mypy .

# Create branch
git checkout -b feature/name

# Commit changes
git add .
git commit -m "feat: description"

# Push branch
git push origin feature/name
```

### File Locations

- **Interfaces:** `core/interfaces/`
- **Kiro Plugin:** `plugins/kiro/`
- **Tests:** `plugins/kiro/tests/`
- **Documentation:** `plugins/kiro/USAGE.md`
- **Examples:** `plugins/kiro/examples/`

---

## Getting Help

### Resources

- **Project Status:** `.kiro/subagents/PROJECT_STATUS.md`
- **Testing Guide:** `.kiro/subagents/TESTING_GUIDE.md`
- **Usage Guide:** `.kiro/subagents/plugins/kiro/USAGE.md`
- **Phase Specs:** `.kiro/subagents/PHASE_*_SPEC.md`

### Team Communication

- **Questions:** GitHub Issues with `question` label
- **Bugs:** GitHub Issues with `bug` label
- **Features:** GitHub Issues with `enhancement` label
- **Urgent:** Slack/Discord with `@team-kiro` or `@team-studio`

---

**Version:** 1.0  
**Last Updated:** January 29, 2026  
**Maintainer:** Team Kiro & Team Studio
