# Subagents Quick Reference Card

**Version:** 1.0  
**Date:** January 29, 2026

---

## Project Structure

```
.kiro/subagents/
├── core/                    # Generic core (no IDE dependencies)
│   ├── interfaces/          # Adapter interfaces (frozen at v1.0)
│   ├── coordination/        # Task coordination
│   └── utils/              # Shared utilities
├── agents/                  # Agent implementations
│   ├── specialized_subagent.py
│   ├── implementation_agent.py
│   ├── testing_agent.py
│   ├── documentation_agent.py
│   └── refactoring_agent.py
├── plugins/                 # IDE-specific plugins
│   ├── kiro/               # Kiro IDE plugin ✅ COMPLETE
│   └── studio/             # Studio Mode plugin 📋 PLANNED
├── factory/                 # Plugin factory 📋 PLANNED
└── tests/                   # End-to-end tests
```

---

## Current Status (Jan 29, 2026)

| Phase | Status | Team |
|-------|--------|------|
| Phase 0: Interfaces | ✅ COMPLETE | Both |
| Phase 1A: Core Extraction | ✅ COMPLETE | Studio |
| Phase 1B: Kiro Plugin | ✅ COMPLETE | Kiro |
| Phase 2A: Agent Refactoring | 🚀 IN PROGRESS | Studio |
| Phase 2B: Integration Testing | ✅ COMPLETE | Kiro |
| Phase 3: Factory & Integration | 📋 READY | Both |

**Progress:** 60% (3 of 5 phases complete)

---

## Key Interfaces

### ContextProvider

```python
class ContextProvider(ABC):
    async def load_context() -> Dict[str, str]
    def get_validation_rules() -> Dict[str, Any]
    def get_template_config() -> Dict[str, Any]
```

### FileSystemAdapter

```python
class FileSystemAdapter(ABC):
    async def write_file(path: str, content: str) -> None
    async def modify_file(path: str, old: str, new: str) -> None
    async def read_file(path: str) -> str
    async def execute_command(cmd: str, cwd: str, timeout: float) -> str
    async def file_exists(path: str) -> bool
    async def list_files(dir: str, pattern: str) -> list[str]
    async def create_directory(path: str, parents: bool) -> None
```

### TemplateEngine

```python
class TemplateEngine(ABC):
    async def generate_service(desc: str, context: Dict) -> str
    async def generate_function(desc: str, context: Dict, type: str) -> str
    async def generate_test(code: str, context: Dict, type: str) -> str
    async def generate_documentation(code: str, context: Dict, type: str) -> str
    async def validate_generated_code(code: str, rules: Dict) -> Tuple[bool, List[str]]
```

---

## Common Commands

### Testing

```bash
# Run all tests
pytest -v

# Run Kiro plugin tests
pytest plugins/kiro/tests/ -v

# Run with coverage
pytest --cov=plugins/kiro --cov-report=html

# Run integration tests
pytest -v -m integration

# Skip integration tests
pytest -v -m "not integration"
```

### Code Quality

```bash
# Format code
black .
isort .

# Type check
mypy plugins/kiro/

# Lint
flake8 plugins/kiro/
```

### Git

```bash
# Create feature branch
git checkout -b feature/name

# Commit with conventional commits
git commit -m "feat(scope): description"

# Push branch
git push origin feature/name
```

---

## Kiro Plugin Usage

### Basic Setup

```python
from plugins.kiro import (
    KiroContextProvider,
    KiroFileSystemAdapter,
    KiroTemplateEngine
)

# Create adapters
context = KiroContextProvider(kiro_tools)
filesystem = KiroFileSystemAdapter(kiro_tools)
template = KiroTemplateEngine(llm_client)

# Use with agent
agent = ImplementationAgent(
    subagent_id="impl-1",
    coordinator=coordinator,
    conflict_resolver=resolver,
    context_provider=context,
    filesystem=filesystem,
    template_engine=template
)
```

### With Retry Logic

```python
from plugins.kiro.utils import FILE_RETRY

# Automatic retry
await FILE_RETRY.retry(lambda: adapter.write_file(path, content))
```

### With Performance Monitoring

```python
from plugins.kiro.utils import PerformanceMonitor

monitor = PerformanceMonitor()

async with monitor.measure("operation"):
    await do_work()

stats = monitor.get_stats("operation")
print(f"Average: {stats['avg']:.3f}s")
```

---

## File Locations

### Documentation

- **Project Status:** `PROJECT_STATUS.md`
- **Next Steps:** `NEXT_STEPS.md`
- **Testing Guide:** `TESTING_GUIDE.md`
- **Development Workflow:** `DEVELOPMENT_WORKFLOW.md`
- **Kiro Plugin Usage:** `plugins/kiro/USAGE.md`
- **Phase Specs:** `PHASE_*_SPEC.md`

### Code

- **Interfaces:** `core/interfaces/`
- **Kiro Plugin:** `plugins/kiro/`
- **Tests:** `plugins/kiro/tests/`
- **Examples:** `plugins/kiro/examples/`
- **Utilities:** `plugins/kiro/utils/`

---

## Team Boundaries

### Team Kiro (Kiro IDE + Agent)

**CAN MODIFY:**
- `plugins/kiro/` (full ownership)

**READ-ONLY:**
- `core/` (interfaces and core)
- `agents/` (agent implementations)
- `factory/` (plugin factory)
- `plugins/studio/` (Studio plugin)

### Team Studio (Gemini + Antigravity)

**CAN MODIFY:**
- `core/` (full ownership)
- `agents/` (full ownership)
- `plugins/studio/` (full ownership)
- `factory/` (full ownership)

**READ-ONLY:**
- `plugins/kiro/` (Kiro plugin)

---

## Interface Compliance

### Running Compliance Tests

```bash
# Test Kiro plugin compliance
pytest core/interfaces/tests/test_compliance.py --provider=kiro

# Test Studio plugin compliance
pytest core/interfaces/tests/test_compliance.py --provider=studio
```

### Interface Version

**Current:** v1.0 (frozen)

**Change Process:**
1. Propose change
2. 24-hour review
3. Both teams approve
4. Version bump (v1.0 → v1.1)
5. Both teams update

---

## Troubleshooting

### Tests Failing

```bash
# Check Python version
python --version  # Should be 3.10+

# Reinstall dependencies
pip install -r requirements.txt

# Clear pytest cache
pytest --cache-clear

# Run with verbose output
pytest -vv -s
```

### Import Errors

```bash
# Add to PYTHONPATH
export PYTHONPATH="${PYTHONPATH}:$(pwd)"

# Or run from correct directory
cd .kiro/subagents
pytest -v
```

### Mock Not Working

```python
# Use AsyncMock for async functions
from unittest.mock import AsyncMock

mock.async_method = AsyncMock(return_value="value")

# Verify calls
mock.async_method.assert_called()
mock.async_method.assert_called_once_with(expected_arg)
```

---

## Key Metrics

### Team Kiro Achievements

- **Code:** 4,020+ lines
- **Tests:** 67 (52 passing, 15 ready)
- **Coverage:** 100% (unit + utility)
- **Status:** ✅ Production ready

### Components

| Component | Lines | Tests | Status |
|-----------|-------|-------|--------|
| KiroContextProvider | 120 | 5 | ✅ |
| KiroFileSystemAdapter | 280 | 12 | ✅ |
| KiroTemplateEngine | 240 | 11 | ✅ |
| Retry Logic | 240 | 10 | ✅ |
| Performance Monitoring | 350 | 14 | ✅ |
| Integration Tests | 500+ | 15 | ✅ |
| Documentation | 1400+ | - | ✅ |

---

## Contact & Resources

### Documentation

- **Steering:** `.kiro/steering/parallel-subagents-refactor.md`
- **Interfaces:** `core/interfaces/README.md`
- **Usage:** `plugins/kiro/USAGE.md`

### Communication

- **Questions:** GitHub Issues (`question` label)
- **Bugs:** GitHub Issues (`bug` label)
- **Features:** GitHub Issues (`enhancement` label)
- **Urgent:** Slack/Discord (`@team-kiro` or `@team-studio`)

---

## Next Milestones

1. **Phase 2 Sync Meeting** - After Team Studio completes Phase 2A
2. **Phase 3 Kickoff** - Factory pattern implementation
3. **Production Deployment** - After Phase 3 complete

---

**Version:** 1.0  
**Last Updated:** January 29, 2026  
**Print this for quick reference!**
