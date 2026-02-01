# Master Refactoring Plan: Core + Plugins Architecture
## Parallel Development Strategy for Multi-Team Collaboration

**Version:** 1.0  
**Date:** January 28, 2026  
**Status:** APPROVED FOR EXECUTION

---

## Executive Summary

This plan enables **parallel development** by two independent teams working on separate codebases with a shared core engine:

- **Team Kiro** (Kiro IDE + Kiro Agent): Develops the Kiro plugin
- **Team Studio** (Gemini + Antigravity IDE): Develops the Studio Mode/Factory implementation

**Key Principle:** The core engine is the **contract**. Once interfaces are defined, teams work independently.

---

## Team Responsibilities

### Team Kiro (Kiro IDE + Kiro Agent)
**Scope:** `plugins/kiro/` directory ONLY

**Deliverables:**
1. `KiroContextProvider` - Reads from `.kiro/steering/`
2. `KiroFileSystemAdapter` - Wraps Kiro tools (fsWrite, strReplace, executePwsh)
3. `KiroTemplateEngine` - Studio Mode code templates
4. Kiro plugin tests
5. Kiro plugin documentation

**Constraints:**
- ❌ CANNOT modify `core/` directory
- ❌ CANNOT modify `agents/` directory (except via PR)
- ✅ CAN implement adapter interfaces
- ✅ CAN add Kiro-specific utilities in `plugins/kiro/utils/`

---

### Team Studio (Gemini + Antigravity IDE)
**Scope:** `core/`, `agents/`, `plugins/studio/`, `factory/`

**Deliverables:**
1. Core engine extraction and cleanup
2. Adapter interface definitions
3. Agent refactoring (dependency injection)
4. Studio Mode plugin (local/generic implementation)
5. Factory pattern implementation
6. Integration testing framework

**Constraints:**
- ✅ OWNS the core engine
- ✅ DEFINES the adapter interfaces
- ✅ REFACTORS agents to use DI
- ⚠️ MUST NOT break interface contracts once published

---

## Development Phases

### Phase 0: Interface Contract (Day 1) 🔴 BLOCKING
**Owner:** Team Studio  
**Blocker for:** Both teams

**Deliverables:**

1. Define `ContextProvider` interface
2. Define `FileSystemAdapter` interface  
3. Define `TemplateEngine` interface
4. Publish interfaces to `core/interfaces/`
5. Create interface documentation with examples

**Success Criteria:**
- [ ] All three interfaces defined with complete method signatures
- [ ] Interfaces published to repository
- [ ] Both teams acknowledge interface contract

**Timeline:** 1 day (MUST complete before parallel work begins)

---

### Phase 1A: Core Extraction (Days 2-4) 🟢 PARALLEL
**Owner:** Team Studio  
**Dependencies:** Phase 0 complete

**Tasks:**
1. Create `core/` directory structure
2. Move coordination classes:
   - `task_coordinator.py` → `core/coordination/`
   - `file_lock_manager.py` → `core/coordination/`
   - `conflict_resolver.py` → `core/coordination/`
3. Move utilities:
   - `progress_tracker.py` → `core/utils/`
   - `validation_pipeline.py` → `core/utils/`
4. Clean up imports (remove all Kiro-specific references)
5. Update tests to use `core/` imports

**Success Criteria:**
- [ ] Core has ZERO imports from `.kiro/` paths
- [ ] Core has ZERO Studio Mode assumptions
- [ ] All core tests pass independently

---

### Phase 1B: Kiro Plugin Development (Days 2-4) 🟢 PARALLEL
**Owner:** Team Kiro  
**Dependencies:** Phase 0 complete

**Tasks:**
1. Create `plugins/kiro/` directory structure
2. Implement `KiroContextProvider`:
   - Read from `.kiro/steering/*.md`
   - Return validation rules for Studio Mode
3. Implement `KiroFileSystemAdapter`:
   - Wrap `fsWrite` tool
   - Wrap `strReplace` tool
   - Wrap `executePwsh` tool
   - Wrap `readFile` tool
4. Implement `KiroTemplateEngine`:
   - Studio Mode service templates
   - Studio Mode function templates
   - Studio Mode test templates
5. Write plugin tests (mock Kiro tools)

**Success Criteria:**
- [ ] All three adapters implement interfaces correctly
- [ ] Plugin tests pass with mocked Kiro tools
- [ ] Plugin can be instantiated independently

---

### Phase 2A: Agent Refactoring (Days 5-7) 🟡 SEQUENTIAL
**Owner:** Team Studio  
**Dependencies:** Phase 1A complete

**Tasks:**
1. Update `SpecializedSubagent` base class:
   - Add constructor parameters for adapters
   - Remove hardcoded steering file paths
   - Use `context_provider.load_context()`
2. Update `ImplementationAgent`:
   - Accept `template_engine` in constructor
   - Use `filesystem.write_file()` instead of placeholders
   - Use `context_provider.get_validation_rules()`
3. Update `TestingAgent`:
   - Use `filesystem.execute_command()` for pytest
4. Update `DocumentationAgent`:
   - Use `filesystem.write_file()` for docs
5. Update `RefactoringAgent`:
   - Use `filesystem.modify_file()` for refactoring

**Success Criteria:**
- [ ] All agents accept adapters via constructor
- [ ] No hardcoded paths in agent code
- [ ] Agents work with mock adapters in tests

---

### Phase 2B: Kiro Plugin Testing (Days 5-7) 🟢 PARALLEL
**Owner:** Team Kiro  
**Dependencies:** Phase 1B complete

**Tasks:**
1. Integration testing with real Kiro tools (if available)
2. End-to-end testing with Kiro IDE
3. Documentation:
   - How to use Kiro plugin
   - Configuration options
   - Troubleshooting guide
4. Example workflows:
   - Generate Studio Mode service
   - Generate Studio Mode tests
   - Validate Studio Mode patterns

**Success Criteria:**
- [ ] Plugin works with real Kiro tools
- [ ] Documentation complete
- [ ] Example workflows tested

---

### Phase 3: Factory & Integration (Days 8-10) 🔴 COORDINATION REQUIRED
**Owner:** Team Studio (lead), Team Kiro (support)

**Tasks:**
1. Create `PluginFactory` class:
   - `create_kiro_plugin(kiro_tools)` method
   - `create_studio_plugin(config)` method
2. Create Studio Mode plugin:
   - `StudioContextProvider` (reads from config)
   - `StudioFileSystemAdapter` (uses pathlib)
   - `StudioTemplateEngine` (generic templates)
3. Integration testing:
   - Test with Kiro plugin
   - Test with Studio plugin
   - Test plugin switching
4. Create usage examples for both plugins

**Success Criteria:**
- [ ] Factory can instantiate both plugins
- [ ] Both plugins work with same core
- [ ] Integration tests pass for both plugins

---

## Directory Structure (Final State)

```
.kiro/subagents/
├── core/                          # Team Studio OWNS
│   ├── __init__.py
│   ├── models.py                  # Generic models only
│   ├── coordination/
│   │   ├── __init__.py
│   │   ├── task_coordinator.py
│   │   ├── file_lock_manager.py
│   │   └── conflict_resolver.py
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── progress_tracker.py
│   │   └── validation_pipeline.py
│   └── interfaces/                # SHARED CONTRACT
│       ├── __init__.py
│       ├── context_provider.py    # Interface definition
│       ├── filesystem_adapter.py  # Interface definition
│       └── template_engine.py     # Interface definition
│
├── plugins/
│   ├── __init__.py
│   ├── kiro/                      # Team Kiro OWNS
│   │   ├── __init__.py
│   │   ├── kiro_context_provider.py
│   │   ├── kiro_filesystem_adapter.py
│   │   ├── kiro_template_engine.py
│   │   ├── kiro_config.py
│   │   ├── utils/                 # Kiro-specific utilities
│   │   └── tests/                 # Kiro plugin tests
│   │
│   └── studio/                    # Team Studio OWNS
│       ├── __init__.py
│       ├── studio_context_provider.py
│       ├── studio_filesystem_adapter.py
│       ├── studio_template_engine.py
│       ├── studio_config.py
│       └── tests/                 # Studio plugin tests
│
├── factory/                       # Team Studio OWNS
│   ├── __init__.py
│   ├── plugin_factory.py
│   └── tests/
│
├── agents/                        # Team Studio OWNS (refactors)
│   ├── __init__.py
│   ├── specialized_subagent.py    # Updated with DI
│   ├── implementation_agent.py    # Updated with DI
│   ├── testing_agent.py           # Updated with DI
│   ├── documentation_agent.py     # Updated with DI
│   └── refactoring_agent.py       # Updated with DI
│
└── tests/                         # SHARED (integration tests)
    ├── test_core/                 # Team Studio
    ├── test_kiro_plugin/          # Team Kiro
    ├── test_studio_plugin/        # Team Studio
    └── test_integration/          # Both teams
```

---

## Interface Contracts (Phase 0 Output)

### 1. ContextProvider Interface

```python
# core/interfaces/context_provider.py
from abc import ABC, abstractmethod
from typing import Dict, Any

class ContextProvider(ABC):
    """Provides project-specific context for code generation."""
    
    @abstractmethod
    async def load_context(self) -> Dict[str, str]:
        """
        Load context data (conventions, patterns, templates).
        
        Returns:
            Dict mapping context keys to content strings.
            Example: {"tech": "...", "conventions": "...", "product": "..."}
        """
        pass
    
    @abstractmethod
    def get_validation_rules(self) -> Dict[str, Any]:
        """
        Get validation rules for generated code.
        
        Returns:
            Dict with validation configuration.
            Example: {
                "required_imports": ["from .core.config.settings import"],
                "required_base_class": "BaseAgentService",
                "async_required": True
            }
        """
        pass
    
    @abstractmethod
    def get_template_config(self) -> Dict[str, Any]:
        """
        Get template configuration.
        
        Returns:
            Dict with template settings.
            Example: {
                "service_template": "studio_mode",
                "test_framework": "pytest",
                "doc_style": "google"
            }
        """
        pass
```

### 2. FileSystemAdapter Interface

```python
# core/interfaces/filesystem_adapter.py
from abc import ABC, abstractmethod
from typing import Optional

class FileSystemAdapter(ABC):
    """Abstracts file system operations."""
    
    @abstractmethod
    async def write_file(self, path: str, content: str) -> None:
        """
        Write content to a new file.
        
        Args:
            path: File path (relative or absolute)
            content: File content
            
        Raises:
            FileExistsError: If file already exists
            PermissionError: If no write permission
        """
        pass
    
    @abstractmethod
    async def modify_file(
        self, 
        path: str, 
        old_content: str, 
        new_content: str
    ) -> None:
        """
        Modify existing file by replacing content.
        
        Args:
            path: File path
            old_content: Content to replace
            new_content: Replacement content
            
        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If old_content not found in file
        """
        pass
    
    @abstractmethod
    async def read_file(self, path: str) -> str:
        """
        Read file content.
        
        Args:
            path: File path
            
        Returns:
            File content as string
            
        Raises:
            FileNotFoundError: If file doesn't exist
        """
        pass
    
    @abstractmethod
    async def execute_command(
        self, 
        command: str, 
        cwd: Optional[str] = None
    ) -> str:
        """
        Execute shell command.
        
        Args:
            command: Command to execute
            cwd: Working directory (optional)
            
        Returns:
            Command stdout
            
        Raises:
            RuntimeError: If command fails
        """
        pass
    
    @abstractmethod
    async def file_exists(self, path: str) -> bool:
        """
        Check if file exists.
        
        Args:
            path: File path
            
        Returns:
            True if file exists, False otherwise
        """
        pass
    
    @abstractmethod
    async def list_files(self, directory: str, pattern: str = "*") -> list[str]:
        """
        List files in directory matching pattern.
        
        Args:
            directory: Directory path
            pattern: Glob pattern (default: "*")
            
        Returns:
            List of file paths
        """
        pass
```

### 3. TemplateEngine Interface

```python
# core/interfaces/template_engine.py
from abc import ABC, abstractmethod
from typing import Dict, Any

class TemplateEngine(ABC):
    """Generates code from templates."""
    
    @abstractmethod
    async def generate_service(
        self, 
        description: str, 
        context: Dict[str, Any]
    ) -> str:
        """
        Generate service code.
        
        Args:
            description: Task description
            context: Context data from ContextProvider
            
        Returns:
            Generated service code
        """
        pass
    
    @abstractmethod
    async def generate_function(
        self, 
        description: str, 
        context: Dict[str, Any]
    ) -> str:
        """
        Generate function code.
        
        Args:
            description: Function description
            context: Context data
            
        Returns:
            Generated function code
        """
        pass
    
    @abstractmethod
    async def generate_test(
        self, 
        code: str, 
        context: Dict[str, Any]
    ) -> str:
        """
        Generate test code for given code.
        
        Args:
            code: Code to test
            context: Context data
            
        Returns:
            Generated test code
        """
        pass
    
    @abstractmethod
    async def generate_documentation(
        self, 
        code: str, 
        context: Dict[str, Any]
    ) -> str:
        """
        Generate documentation for code.
        
        Args:
            code: Code to document
            context: Context data
            
        Returns:
            Generated documentation
        """
        pass
```

---

## Communication Protocol

### Phase 0: Interface Definition
**Communication:** Daily sync (15 min)
- Team Studio publishes interface drafts
- Team Kiro reviews and provides feedback
- Iterate until both teams approve

### Phase 1: Parallel Development
**Communication:** Weekly sync (30 min)
- Progress updates
- Blocker identification
- Interface clarifications (if needed)

### Phase 2: Sequential + Parallel
**Communication:** Bi-weekly sync (30 min)
- Agent refactoring progress
- Kiro plugin testing results
- Integration planning

### Phase 3: Integration
**Communication:** Daily sync (30 min)
- Integration issues
- Test results
- Final adjustments

---

## Conflict Resolution

### Interface Changes
**Rule:** Once Phase 0 is complete, interfaces are **FROZEN** unless both teams agree.

**Process for changes:**
1. Team proposes change with justification
2. Other team reviews impact
3. Both teams must approve
4. Update interface version number
5. Both teams update implementations

### Core Changes
**Rule:** Team Studio owns core, but must not break plugin contracts.

**Process:**
1. Team Studio proposes core change
2. Verify no interface contract breakage
3. If interfaces affected, follow "Interface Changes" process
4. Otherwise, proceed independently

### Plugin Changes
**Rule:** Each team owns their plugin completely.

**Process:**
1. Team makes changes to their plugin
2. No approval needed from other team
3. Must still implement interface contracts correctly

---

## Testing Strategy

### Unit Tests
- **Team Studio:** Tests for core and agents
- **Team Kiro:** Tests for Kiro plugin
- **Isolation:** Use mock adapters

### Integration Tests
- **Shared responsibility**
- Test core + Kiro plugin
- Test core + Studio plugin
- Test plugin switching

### End-to-End Tests
- **Team Kiro:** E2E with Kiro IDE
- **Team Studio:** E2E with Antigravity IDE

---

## Success Metrics

### Phase 0 Success
- [ ] All interfaces defined and approved by both teams
- [ ] Interface documentation complete
- [ ] Example implementations provided

### Phase 1 Success
- [ ] Core extracted with zero Kiro dependencies
- [ ] Kiro plugin implements all interfaces
- [ ] Both pass independent tests

### Phase 2 Success
- [ ] All agents refactored to use DI
- [ ] Kiro plugin tested with real tools
- [ ] Documentation complete

### Phase 3 Success
- [ ] Factory can instantiate both plugins
- [ ] Integration tests pass
- [ ] Both teams can deploy independently

---

## Timeline Summary

| Phase | Duration | Team Studio | Team Kiro | Blocking |
|-------|----------|-------------|-----------|----------|
| **Phase 0** | 1 day | Define interfaces | Review interfaces | 🔴 YES |
| **Phase 1A** | 3 days | Extract core | - | 🟢 NO |
| **Phase 1B** | 3 days | - | Build Kiro plugin | 🟢 NO |
| **Phase 2A** | 3 days | Refactor agents | - | 🟡 PARTIAL |
| **Phase 2B** | 3 days | - | Test Kiro plugin | 🟢 NO |
| **Phase 3** | 3 days | Build factory | Support integration | 🔴 YES |

**Total Timeline:** 10 days (2 weeks)  
**Parallel Work:** 6 days (Phase 1 + Phase 2)  
**Sequential Work:** 4 days (Phase 0 + Phase 3)

---

## Risk Mitigation

### Risk 1: Interface Changes Mid-Development
**Probability:** Medium  
**Impact:** High  
**Mitigation:**
- Thorough interface design in Phase 0
- Both teams approve before proceeding
- Version interfaces if changes needed

### Risk 2: Plugin Doesn't Work with Core
**Probability:** Low  
**Impact:** High  
**Mitigation:**
- Interface contracts are explicit
- Unit tests verify interface compliance
- Integration tests catch issues early

### Risk 3: Team Coordination Failures
**Probability:** Medium  
**Impact:** Medium  
**Mitigation:**
- Regular sync meetings
- Clear ownership boundaries
- Documented communication protocol

### Risk 4: Kiro Tools Not Available
**Probability:** Medium  
**Impact:** Medium  
**Mitigation:**
- Mock Kiro tools for development
- Test with mocks first
- Real tool integration in Phase 2B

---

## Rollback Plan

### If Phase 1 Fails
- Revert to current architecture
- Re-evaluate interface design
- Restart with improved plan

### If Phase 2 Fails
- Core is already extracted (keep it)
- Plugins can be rebuilt independently
- Agents can use temporary mock adapters

### If Phase 3 Fails
- Both plugins work independently
- Factory can be simplified
- Manual plugin selection as fallback

---

## Post-Refactor Benefits

### For Team Kiro
✅ Can develop Kiro features independently  
✅ No need to understand Studio Mode internals  
✅ Can test with mock core if needed  
✅ Can release Kiro plugin updates independently

### For Team Studio
✅ Can evolve core engine without breaking Kiro  
✅ Can add new plugins (GitHub, GitLab, etc.)  
✅ Can test with mock plugins  
✅ Can publish core as standalone package

### For Both Teams
✅ No code duplication  
✅ No fix drift  
✅ Clear ownership boundaries  
✅ Parallel development capability

---

## Next Steps

### Immediate (Today)
1. ✅ Both teams review this master plan
2. ✅ Both teams approve interface contracts
3. ✅ Schedule Phase 0 kickoff meeting

### This Week (Phase 0)
4. ✅ Team Studio defines interfaces
5. ✅ Team Kiro reviews and approves
6. ✅ Publish interfaces to repository

### Next Week (Phase 1)
7. ✅ Team Studio extracts core
8. ✅ Team Kiro builds plugin
9. ✅ Weekly sync meeting

---

**Status:** READY FOR EXECUTION  
**Approval Required:** Both Team Leads  
**Start Date:** TBD (after approval)
