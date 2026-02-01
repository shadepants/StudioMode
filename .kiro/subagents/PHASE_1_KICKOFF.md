# Phase 1 Kickoff: Parallel Development Begins 🚀

**Date:** January 28, 2026  
**Duration:** 3 days  
**Status:** READY TO START

---

## Phase 0 Complete ✅

**Interfaces Approved:**
- ✅ ContextProvider (3 methods)
- ✅ FileSystemAdapter (7 methods)
- ✅ TemplateEngine (5 methods)

**Team Kiro Approval:** All interfaces approved with no changes requested.

**Interfaces are now FROZEN** - Changes require both team approvals.

---

## Phase 1 Overview

Phase 1 enables **3 days of parallel work** with **zero coordination overhead**.

**Team Studio (Gemini + Antigravity):** Extract and clean core engine  
**Team Kiro (Kiro + Kiro Agent):** Implement Kiro plugin

**No meetings, no syncs, no dependencies** - just independent work.

---

## Team Studio: Phase 1A Tasks

### Day 1: Core Extraction

**Goal:** Move coordination logic to `core/` and remove all Kiro dependencies.

**Tasks:**
1. Create core directory structure:
   ```bash
   mkdir -p .kiro/subagents/core/{coordination,utils,interfaces}
   ```

2. Move files to core:
   ```bash
   # Coordination
   mv coordination/task_coordinator.py core/coordination/
   mv coordination/file_lock_manager.py core/coordination/
   mv coordination/conflict_resolver.py core/coordination/
   
   # Utils
   mv utils/progress_tracker.py core/utils/
   mv utils/validation_pipeline.py core/utils/
   ```

3. Clean up moved files:
   - Remove: `from .kiro.steering import ...`
   - Remove: Hardcoded `.kiro/steering/...` paths
   - Remove: Any Kiro-specific assumptions
   - Keep: Generic Python imports only

**Success Criteria:**
- [ ] All files moved to `core/`
- [ ] Zero imports from `.kiro/` paths
- [ ] Zero Studio Mode assumptions
- [ ] All core tests pass

### Day 2: Core Cleanup & Testing

**Goal:** Update imports and verify core works independently.

**Tasks:**
1. Update imports throughout `core/`:
   ```python
   # Before:
   from coordination.task_coordinator import TaskCoordinator
   
   # After:
   from core.coordination.task_coordinator import TaskCoordinator
   ```

2. Run tests:
   ```bash
   pytest core/tests/ -v
   ```

3. Verify independence:
   - No imports from `.kiro/`
   - No hardcoded paths
   - No Studio Mode patterns

**Success Criteria:**
- [ ] All imports updated
- [ ] All tests pass
- [ ] No Kiro-specific code in core

### Day 3: Agent Refactoring Prep

**Goal:** Update SpecializedSubagent to accept adapters.

**Tasks:**
1. Update SpecializedSubagent constructor:
   ```python
   class SpecializedSubagent:
       def __init__(
           self,
           subagent_id: str,
           specialization: str,
           coordinator: TaskCoordinator,
           conflict_resolver: ConflictResolver,
           context_provider: ContextProvider,      # NEW
           filesystem: FileSystemAdapter,          # NEW
           template_engine: TemplateEngine = None  # NEW
       ):
           # Remove hardcoded steering file loading
           # Use context_provider instead
   ```

2. Update agent implementations:
   - ImplementationAgent
   - TestingAgent
   - DocumentationAgent
   - RefactoringAgent

3. Update tests to use mock adapters

**Success Criteria:**
- [ ] Base class accepts adapters
- [ ] No hardcoded paths in base class
- [ ] Tests updated to use mock adapters

---

## Team Kiro: Phase 1B Tasks

### Day 1: Plugin Structure

**Goal:** Create Kiro plugin directory and files.

**Tasks:**
1. Create directory structure:
   ```bash
   mkdir -p .kiro/subagents/plugins/kiro/{utils,tests}
   ```

2. Create plugin files:
   ```bash
   touch plugins/kiro/__init__.py
   touch plugins/kiro/kiro_context_provider.py
   touch plugins/kiro/kiro_filesystem_adapter.py
   touch plugins/kiro/kiro_template_engine.py
   touch plugins/kiro/kiro_config.py
   ```

3. Set up basic structure in each file

**Success Criteria:**
- [ ] Directory structure created
- [ ] All files created with basic imports
- [ ] Package initialization complete

### Day 2: Implement Adapters

**Goal:** Implement all three adapters using Kiro tools.

**Tasks:**

#### 1. Implement KiroContextProvider

```python
from core.interfaces.context_provider import ContextProvider

class KiroContextProvider(ContextProvider):
    def __init__(self, kiro_tools):
        self.tools = kiro_tools
    
    async def load_context(self) -> Dict[str, str]:
        """Load context from .kiro/steering/ files."""
        return {
            "tech": await self.tools.readFile(
                path=".kiro/steering/tech.md",
                explanation="Loading tech stack context"
            ),
            "structure": await self.tools.readFile(
                path=".kiro/steering/structure.md",
                explanation="Loading project structure"
            ),
            "conventions": await self.tools.readFile(
                path=".kiro/steering/Python-Conventions.md",
                explanation="Loading Python conventions"
            ),
            "product": await self.tools.readFile(
                path=".kiro/steering/product.md",
                explanation="Loading product context"
            )
        }
    
    def get_validation_rules(self) -> Dict[str, Any]:
        """Return Studio Mode validation rules."""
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
    
    def get_template_config(self) -> Dict[str, Any]:
        """Return Studio Mode template configuration."""
        return {
            "service_template": "studio_mode",
            "function_template": "async_first",
            "test_framework": "pytest",
            "test_style": "property_based",
            "doc_style": "google",
            "import_style": "absolute_from_core"
        }
```

#### 2. Implement KiroFileSystemAdapter

```python
from core.interfaces.filesystem_adapter import FileSystemAdapter

class KiroFileSystemAdapter(FileSystemAdapter):
    def __init__(self, kiro_tools):
        self.tools = kiro_tools
    
    async def write_file(self, path: str, content: str) -> None:
        await self.tools.fsWrite(path=path, text=content)
    
    async def modify_file(self, path: str, old: str, new: str) -> None:
        await self.tools.strReplace(path=path, oldStr=old, newStr=new)
    
    async def read_file(self, path: str) -> str:
        return await self.tools.readFile(
            path=path,
            explanation=f"Reading {path}"
        )
    
    async def execute_command(
        self,
        command: str,
        cwd: Optional[str] = None,
        timeout: Optional[float] = None
    ) -> str:
        return await self.tools.executePwsh(
            command=command,
            cwd=cwd,
            timeout=timeout
        )
    
    async def file_exists(self, path: str) -> bool:
        try:
            await self.tools.readFile(path=path, explanation="Checking existence")
            return True
        except FileNotFoundError:
            return False
    
    async def list_files(
        self,
        directory: str,
        pattern: str = "*",
        recursive: bool = False
    ) -> List[str]:
        # Use listDirectory or fileSearch
        result = await self.tools.listDirectory(
            path=directory,
            depth=None if recursive else 1,
            explanation=f"Listing files in {directory}"
        )
        # Parse result and filter by pattern
        return self._filter_by_pattern(result, pattern)
    
    async def create_directory(self, path: str, parents: bool = True) -> None:
        # Kiro's fsWrite creates parent directories automatically
        # Create a placeholder file to ensure directory exists
        placeholder = f"{path}/.gitkeep"
        await self.tools.fsWrite(path=placeholder, text="")
```

#### 3. Implement KiroTemplateEngine

```python
from core.interfaces.template_engine import TemplateEngine

class KiroTemplateEngine(TemplateEngine):
    def __init__(self, llm_client):
        self.llm = llm_client
    
    async def generate_service(
        self,
        description: str,
        context: Dict[str, Any]
    ) -> str:
        prompt = f"""Generate a Python service following Studio Mode patterns.

Task: {description}

Context:
{context.get('tech', '')}
{context.get('conventions', '')}

Requirements:
- Inherit from BaseAgentService
- Use async/await for all I/O
- Import from .core.config.settings
- Use AsyncMemoryClient for state
- Follow Python-Conventions.md patterns

Generate complete, production-ready code."""
        
        return await self.llm.generate(prompt)
    
    async def generate_function(
        self,
        description: str,
        context: Dict[str, Any],
        function_type: Optional[str] = None
    ) -> str:
        # Similar implementation
        pass
    
    async def generate_test(
        self,
        code: str,
        context: Dict[str, Any],
        test_type: Optional[str] = None
    ) -> str:
        # Generate pytest tests
        pass
    
    async def generate_documentation(
        self,
        code: str,
        context: Dict[str, Any],
        doc_type: Optional[str] = None
    ) -> str:
        # Generate Google-style docstrings
        pass
    
    async def validate_generated_code(
        self,
        code: str,
        validation_rules: Dict[str, Any]
    ) -> tuple[bool, List[str]]:
        errors = []
        
        # Check async patterns
        if validation_rules.get("async_required") and "async def" not in code:
            errors.append("Function must be async (async_required=True)")
        
        # Check required imports
        for required in validation_rules.get("required_imports", []):
            if required not in code:
                errors.append(f"Missing required import: {required}")
        
        # Check forbidden imports
        for forbidden in validation_rules.get("forbidden_imports", []):
            if forbidden in code:
                errors.append(f"Forbidden import found: {forbidden}")
        
        return (len(errors) == 0, errors)
```

**Success Criteria:**
- [ ] All three adapters implemented
- [ ] All methods implemented
- [ ] Code follows interface contracts

### Day 3: Testing

**Goal:** Write tests with mocked Kiro tools.

**Tasks:**

1. Create test fixtures:
   ```python
   @pytest.fixture
   def mock_kiro_tools():
       tools = Mock()
       tools.fsWrite = AsyncMock()
       tools.strReplace = AsyncMock()
       tools.readFile = AsyncMock(return_value="mock content")
       tools.executePwsh = AsyncMock(return_value="mock output")
       tools.listDirectory = AsyncMock(return_value="file1.py\nfile2.py")
       return tools
   ```

2. Write adapter tests:
   ```python
   async def test_kiro_filesystem_adapter_write(mock_kiro_tools):
       adapter = KiroFileSystemAdapter(mock_kiro_tools)
       await adapter.write_file("test.py", "content")
       mock_kiro_tools.fsWrite.assert_called_once_with(
           path="test.py",
           text="content"
       )
   ```

3. Run interface compliance tests:
   ```bash
   pytest plugins/kiro/tests/ -v
   ```

**Success Criteria:**
- [ ] All three adapters have tests
- [ ] All tests pass with mocked tools
- [ ] Interface compliance verified

---

## Coordination Rules

### During Phase 1 (Days 1-3)

**NO coordination needed:**
- No meetings
- No syncs
- No dependencies
- No shared files

**Communication:**
- Async only (GitHub Issues, Slack)
- Only for questions or blockers
- Response time: 24 hours

### After Phase 1 (Day 4)

**Brief Sync Meeting (30 min):**
- Team Studio: "Core extraction complete, agents ready for refactoring"
- Team Kiro: "Plugin implemented, tests passing with mocks"
- Discuss: Any interface issues discovered?
- Decision: Proceed to Phase 2

---

## Success Metrics

### Team Studio Success

- [ ] Core extracted with zero Kiro dependencies
- [ ] All imports updated
- [ ] All tests pass
- [ ] Agents accept adapters via DI

### Team Kiro Success

- [ ] Plugin directory structure created
- [ ] All three adapters implemented
- [ ] All tests pass with mocked tools
- [ ] Interface compliance verified

### Overall Success

- [ ] Both teams complete independently
- [ ] No coordination overhead
- [ ] No interface changes needed
- [ ] Ready for Phase 2

---

## Timeline

| Day | Team Studio | Team Kiro |
|-----|-------------|-----------|
| **Day 1** | Core extraction | Plugin structure |
| **Day 2** | Core cleanup & testing | Implement adapters |
| **Day 3** | Agent refactoring prep | Testing |
| **Day 4** | Sync meeting (30 min) | Sync meeting (30 min) |

**Total Time:** 3 days parallel work + 30 min sync

---

## Next Phase Preview

**Phase 2 (Days 5-7):**
- Team Studio: Refactor all agents to use DI
- Team Kiro: Test plugin with real tools (if available)
- Duration: 3 days parallel work
- Coordination: Weekly 30-min sync

**Phase 3 (Days 8-10):**
- Integration testing
- Factory pattern implementation
- End-to-end workflows
- Duration: 3 days with daily syncs

---

## Questions?

- **Interface Questions:** GitHub Issues with `interface-question` label
- **Blockers:** Slack/Discord with `@team-studio` or `@team-kiro`
- **General Questions:** Async communication (24-hour response time)

---

**Status:** 🚀 READY TO START  
**Next Action:** Both teams begin Day 1 tasks independently

**Good luck! See you in 3 days for the Phase 1 sync meeting.**
