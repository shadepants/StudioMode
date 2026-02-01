---
inclusion: fileMatch
fileMatchPattern: ".kiro/subagents/**"
---

# Subagents Development in Kiro IDE

**Purpose:** Guidance for developing the subagents system within Kiro IDE  
**Applies to:** All files in `.kiro/subagents/`

---

## Quick Context

You are working on the **parallel subagents refactoring project** - a system that allows specialized AI agents to work across different IDE environments through a plugin architecture.

**Current Status:** Phase 2 in progress (60% complete)
- ✅ Phase 0: Interfaces defined
- ✅ Phase 1: Core extracted, Kiro plugin implemented
- 🚀 Phase 2: Agent refactoring (Studio) + Integration testing (Kiro - complete)
- 📋 Phase 3: Factory pattern + end-to-end integration

---

## Key Documents

Before making changes, consult:

1. **PROJECT_STATUS.md** - Current project status
2. **NEXT_STEPS.md** - What to do next
3. **QUICK_REFERENCE.md** - Commands and interfaces
4. **TESTING_GUIDE.md** - How to test
5. **DEVELOPMENT_WORKFLOW.md** - Development standards

---

## Team Boundaries

**You are Team Kiro** - You can modify:
- ✅ `.kiro/subagents/plugins/kiro/` (full ownership)

**Read-only** (do not modify):
- ❌ `.kiro/subagents/core/` (Team Studio owns)
- ❌ `.kiro/subagents/agents/` (Team Studio owns)
- ❌ `.kiro/subagents/factory/` (Team Studio owns)
- ❌ `.kiro/subagents/plugins/studio/` (Team Studio owns)

---

## Before Making Changes

1. **Check current phase:** Read `PROJECT_STATUS.md`
2. **Verify ownership:** Ensure you're modifying Team Kiro files only
3. **Read spec:** Check relevant `PHASE_*_SPEC.md` for requirements
4. **Run tests:** Ensure existing tests pass

```bash
cd .kiro/subagents
pytest plugins/kiro/tests/ -v
```

---

## Development Workflow

### 1. Making Changes

```bash
# Navigate to subagents
cd .kiro/subagents

# Run tests before changes
pytest plugins/kiro/tests/ -v

# Make your changes to plugins/kiro/

# Format code
black plugins/kiro/
isort plugins/kiro/

# Run tests after changes
pytest plugins/kiro/tests/ -v

# Check coverage
pytest plugins/kiro/tests/ --cov=plugins/kiro --cov-report=term-missing
```

### 2. Adding New Features

When adding features to the Kiro plugin:

1. **Check interface:** Ensure it's defined in `core/interfaces/`
2. **Implement in plugin:** Add to appropriate adapter
3. **Write tests:** Add to `plugins/kiro/tests/`
4. **Update docs:** Update `plugins/kiro/USAGE.md`
5. **Run compliance:** Verify interface compliance

```bash
pytest core/interfaces/tests/test_compliance.py --provider=kiro
```

### 3. Fixing Bugs

1. **Write failing test:** Reproduce the bug
2. **Fix the bug:** Implement the fix
3. **Verify test passes:** Run the test
4. **Run all tests:** Ensure no regressions
5. **Update docs:** If behavior changed

---

## Testing in Kiro

### Run Tests

```bash
# All Kiro plugin tests
pytest plugins/kiro/tests/ -v

# Specific test file
pytest plugins/kiro/tests/test_kiro_context_provider.py -v

# Specific test
pytest plugins/kiro/tests/test_kiro_context_provider.py::test_load_context -v

# With coverage
pytest plugins/kiro/tests/ --cov=plugins/kiro --cov-report=html
```

### Integration Tests

```bash
# Run integration tests (requires real Kiro tools)
pytest plugins/kiro/tests/test_integration_real_tools.py -v -m integration

# Skip integration tests
pytest plugins/kiro/tests/ -v -m "not integration"
```

---

## Code Standards

### Type Hints Required

```python
# Good
async def load_context(self) -> Dict[str, str]:
    """Load context from steering files."""
    pass

# Bad
async def load_context(self):
    pass
```

### Docstrings Required

```python
# Good
async def write_file(self, path: str, content: str) -> None:
    """
    Write content to file using Kiro tools.
    
    Args:
        path: File path relative to workspace root
        content: Content to write
    
    Raises:
        IOError: If file cannot be written
    """
    pass

# Bad
async def write_file(self, path: str, content: str) -> None:
    pass
```

### Use Kiro Tools

```python
# Good - Use Kiro tools
await self.tools.fsWrite(path=path, text=content)

# Bad - Direct file operations
with open(path, 'w') as f:
    f.write(content)
```

---

## Common Tasks

### Add Method to Adapter

1. **Check interface:** Is it in `core/interfaces/`?
2. **Implement:** Add to Kiro adapter
3. **Test:** Add test in `tests/`
4. **Document:** Update `USAGE.md`

### Add Utility Function

1. **Create:** Add to `plugins/kiro/utils/`
2. **Test:** Add to `tests/test_utils.py`
3. **Export:** Add to `utils/__init__.py`
4. **Document:** Add example to `USAGE.md`

### Fix Test Failure

1. **Identify:** Which test is failing?
2. **Reproduce:** Run the specific test
3. **Debug:** Add print statements or use debugger
4. **Fix:** Implement the fix
5. **Verify:** Run all tests

---

## Using Kiro Tools

### Available Tools

The Kiro plugin uses these Kiro tools:

- `readFile(path, explanation)` - Read file content
- `fsWrite(path, text)` - Write file
- `strReplace(path, oldStr, newStr)` - Modify file
- `executePwsh(command, cwd, timeout)` - Execute command
- `listDirectory(path, depth)` - List directory
- `fileSearch(query)` - Search for files

### Example Usage

```python
# Read file
content = await self.tools.readFile(
    path=".kiro/steering/tech.md",
    explanation="Loading tech context"
)

# Write file
await self.tools.fsWrite(
    path="output.py",
    text="print('hello')"
)

# Execute command
output = await self.tools.executePwsh(
    command="pytest tests/ -v",
    cwd=".",
    timeout=60.0
)
```

---

## Troubleshooting

### Tests Failing

```bash
# Run with verbose output
pytest plugins/kiro/tests/ -vv -s

# Run specific test
pytest plugins/kiro/tests/test_kiro_context_provider.py::test_load_context -vv -s

# Check for import errors
python -c "from plugins.kiro import KiroContextProvider"
```

### Import Errors

```bash
# Ensure you're in the right directory
cd .kiro/subagents

# Check PYTHONPATH
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
```

### Mock Not Working

```python
# Use AsyncMock for async functions
from unittest.mock import AsyncMock

mock_tool.async_method = AsyncMock(return_value="value")
await mock_tool.async_method()
```

---

## Documentation Updates

When you make changes, update:

1. **USAGE.md** - If user-facing changes
2. **INTEGRATION_ISSUES.md** - If integration issues found
3. **PROJECT_STATUS.md** - If milestone reached
4. **Docstrings** - Always update inline docs

---

## Git Workflow

### Commit Messages

Use conventional commits:

```bash
# Feature
git commit -m "feat(kiro-plugin): add retry logic for file operations"

# Bug fix
git commit -m "fix(context-provider): handle missing steering files"

# Test
git commit -m "test(filesystem): add integration tests for real tools"

# Documentation
git commit -m "docs(usage): add examples for performance monitoring"
```

### Before Committing

```bash
# Format code
black plugins/kiro/
isort plugins/kiro/

# Run tests
pytest plugins/kiro/tests/ -v

# Check coverage
pytest plugins/kiro/tests/ --cov=plugins/kiro
```

---

## Performance Considerations

### Use Retry Logic

```python
from plugins.kiro.utils import FILE_RETRY

# Automatic retry for transient failures
await FILE_RETRY.retry(lambda: self.tools.fsWrite(path, content))
```

### Monitor Performance

```python
from plugins.kiro.utils import PerformanceMonitor

monitor = PerformanceMonitor()

async with monitor.measure("operation"):
    await do_work()

stats = monitor.get_stats("operation")
```

---

## Interface Compliance

### Always Implement Interfaces Correctly

```python
from core.interfaces.context_provider import ContextProvider

class KiroContextProvider(ContextProvider):
    """Must implement all interface methods."""
    
    async def load_context(self) -> Dict[str, str]:
        """Required by interface."""
        pass
    
    def get_validation_rules(self) -> Dict[str, Any]:
        """Required by interface."""
        pass
    
    def get_template_config(self) -> Dict[str, Any]:
        """Required by interface."""
        pass
```

### Verify Compliance

```bash
pytest core/interfaces/tests/test_compliance.py --provider=kiro
```

---

## Getting Help

### Resources

- **Quick Reference:** `QUICK_REFERENCE.md`
- **Testing Guide:** `TESTING_GUIDE.md`
- **Development Workflow:** `DEVELOPMENT_WORKFLOW.md`
- **Kiro Plugin Usage:** `plugins/kiro/USAGE.md`

### Communication

- **Questions:** GitHub Issues with `question` label
- **Bugs:** GitHub Issues with `bug` label
- **Team Kiro:** Slack/Discord `@team-kiro`

---

## Remember

1. **You are Team Kiro** - Only modify `plugins/kiro/`
2. **Test everything** - Run tests before and after changes
3. **Follow standards** - Use type hints and docstrings
4. **Update docs** - Keep documentation current
5. **Use Kiro tools** - Don't use direct file operations

---

**Last Updated:** January 29, 2026  
**Applies to:** `.kiro/subagents/**` files
