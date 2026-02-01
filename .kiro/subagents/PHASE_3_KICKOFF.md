# Phase 3 Kickoff: Factory Pattern & End-to-End Integration

**Date:** January 29, 2026  
**Status:** READY TO START (Waiting for Team Studio Phase 2A)  
**Duration:** 3 days (parallel work + integration)

---

## Current Status

### Phase 2 Completion Status

| Team | Phase | Status | Details |
|------|-------|--------|---------|
| **Team Kiro** | Phase 2B | ✅ COMPLETE | All deliverables done, 52 tests passing |
| **Team Studio** | Phase 2A | 🚀 IN PROGRESS | Agent refactoring ongoing |

**Team Kiro is READY for Phase 3** and waiting for Team Studio to complete Phase 2A.

---

## Phase 2 Achievements

### Team Kiro Phase 2B ✅

**Completed:** January 29, 2026

**Deliverables:**
- ✅ Integration test suite (500+ lines, 15 tests)
- ✅ Retry logic (240 lines, 10 tests)
- ✅ Performance monitoring (350 lines, 14 tests)
- ✅ Utility tests (400+ lines, 24 tests)
- ✅ Usage guide (1000+ lines)
- ✅ Working example (400+ lines)
- ✅ Integration issues documentation (400+ lines)

**Total:** 4,020+ lines of code, 67 tests (52 passing, 15 ready for real tools)

**Status:** 🟢 EXCELLENT - Production ready

---

### Team Studio Phase 2A (In Progress)

**Expected Deliverables:**
- Refactored SpecializedSubagent base class
- Updated ImplementationAgent
- Updated TestingAgent
- Updated DocumentationAgent
- Updated RefactoringAgent
- Updated test fixtures
- Integration tests

**Status:** 🚀 IN PROGRESS

---

## Phase 3 Overview

**Goal:** Create factory pattern for plugin management and complete end-to-end integration testing.

**Duration:** 3 days

**Work Split:**
- **Days 1-2:** Parallel work (factory + Studio plugin)
- **Day 3:** Integration testing (both teams)

---

## Phase 3 Work Plan

### Team Studio: Factory Pattern & Studio Plugin

**Duration:** 2 days parallel + 1 day integration

#### Day 1: Factory Pattern Implementation

**Goal:** Create plugin factory for runtime plugin selection

**Tasks:**

1. **Create Plugin Factory Interface**

```python
# File: factory/plugin_factory.py

from abc import ABC, abstractmethod
from typing import Dict, Type
from core.interfaces import ContextProvider, FileSystemAdapter, TemplateEngine

class PluginFactory(ABC):
    """
    Abstract factory for creating plugin adapters.
    """
    
    @abstractmethod
    def create_context_provider(self, **kwargs) -> ContextProvider:
        """Create context provider for this plugin."""
        pass
    
    @abstractmethod
    def create_filesystem_adapter(self, **kwargs) -> FileSystemAdapter:
        """Create filesystem adapter for this plugin."""
        pass
    
    @abstractmethod
    def create_template_engine(self, **kwargs) -> TemplateEngine:
        """Create template engine for this plugin."""
        pass
    
    @abstractmethod
    def get_plugin_name(self) -> str:
        """Get plugin name."""
        pass


class PluginRegistry:
    """
    Registry for managing available plugins.
    """
    
    def __init__(self):
        self._factories: Dict[str, Type[PluginFactory]] = {}
    
    def register(self, name: str, factory: Type[PluginFactory]):
        """Register a plugin factory."""
        self._factories[name] = factory
    
    def get_factory(self, name: str) -> PluginFactory:
        """Get factory by name."""
        if name not in self._factories:
            raise ValueError(f"Plugin '{name}' not registered")
        return self._factories[name]()
    
    def list_plugins(self) -> list[str]:
        """List all registered plugins."""
        return list(self._factories.keys())


# Global registry
_registry = PluginRegistry()

def register_plugin(name: str, factory: Type[PluginFactory]):
    """Register a plugin factory."""
    _registry.register(name, factory)

def get_plugin_factory(name: str) -> PluginFactory:
    """Get plugin factory by name."""
    return _registry.get_factory(name)

def list_plugins() -> list[str]:
    """List all registered plugins."""
    return _registry.list_plugins()
```

2. **Create Kiro Plugin Factory**

```python
# File: plugins/kiro/kiro_factory.py

from factory.plugin_factory import PluginFactory
from plugins.kiro import (
    KiroContextProvider,
    KiroFileSystemAdapter,
    KiroTemplateEngine
)

class KiroPluginFactory(PluginFactory):
    """
    Factory for creating Kiro plugin adapters.
    """
    
    def create_context_provider(self, kiro_tools=None, **kwargs):
        """Create Kiro context provider."""
        if kiro_tools is None:
            raise ValueError("kiro_tools required for Kiro plugin")
        return KiroContextProvider(kiro_tools)
    
    def create_filesystem_adapter(self, kiro_tools=None, **kwargs):
        """Create Kiro filesystem adapter."""
        if kiro_tools is None:
            raise ValueError("kiro_tools required for Kiro plugin")
        return KiroFileSystemAdapter(kiro_tools)
    
    def create_template_engine(self, llm_client=None, **kwargs):
        """Create Kiro template engine."""
        if llm_client is None:
            raise ValueError("llm_client required for Kiro plugin")
        return KiroTemplateEngine(llm_client)
    
    def get_plugin_name(self) -> str:
        """Get plugin name."""
        return "kiro"
```

3. **Register Kiro Plugin**

```python
# File: plugins/kiro/__init__.py

from .kiro_context_provider import KiroContextProvider
from .kiro_filesystem_adapter import KiroFileSystemAdapter
from .kiro_template_engine import KiroTemplateEngine
from .kiro_factory import KiroPluginFactory
from factory.plugin_factory import register_plugin

# Register Kiro plugin
register_plugin("kiro", KiroPluginFactory)

__all__ = [
    "KiroContextProvider",
    "KiroFileSystemAdapter",
    "KiroTemplateEngine",
    "KiroPluginFactory"
]
```

**Success Criteria:**
- [ ] Factory interface defined
- [ ] Plugin registry implemented
- [ ] Kiro factory created
- [ ] Kiro plugin registered
- [ ] Factory tests passing

---

#### Day 2: Studio Plugin Implementation

**Goal:** Create Studio Mode plugin to demonstrate plugin system

**Tasks:**

1. **Create Studio Plugin Structure**

```bash
mkdir -p plugins/studio/{tests,utils}
touch plugins/studio/__init__.py
touch plugins/studio/studio_context_provider.py
touch plugins/studio/studio_filesystem_adapter.py
touch plugins/studio/studio_template_engine.py
touch plugins/studio/studio_factory.py
```

2. **Implement Studio Context Provider**

```python
# File: plugins/studio/studio_context_provider.py

from core.interfaces.context_provider import ContextProvider
from typing import Dict, Any

class StudioContextProvider(ContextProvider):
    """
    Context provider for Studio Mode (Antigravity IDE).
    
    Loads context from Studio Mode configuration files.
    """
    
    def __init__(self, studio_config_path: str = ".studio/config"):
        """
        Initialize Studio context provider.
        
        Args:
            studio_config_path: Path to Studio configuration directory
        """
        self.config_path = studio_config_path
    
    async def load_context(self) -> Dict[str, str]:
        """Load context from Studio configuration."""
        # Implementation for Studio Mode
        return {
            "tech": "Studio Mode tech stack",
            "conventions": "Studio Mode conventions",
            "structure": "Studio Mode structure",
            "product": "Studio Mode product info"
        }
    
    def get_validation_rules(self) -> Dict[str, Any]:
        """Get Studio Mode validation rules."""
        return {
            "required_imports": [],
            "async_required": True,
            "studio_patterns": True
        }
    
    def get_template_config(self) -> Dict[str, Any]:
        """Get Studio Mode template configuration."""
        return {
            "test_framework": "pytest",
            "doc_style": "numpy",
            "import_style": "studio_mode"
        }
```

3. **Implement Studio Filesystem Adapter**

```python
# File: plugins/studio/studio_filesystem_adapter.py

from core.interfaces.filesystem_adapter import FileSystemAdapter
import aiofiles
import asyncio
from pathlib import Path

class StudioFileSystemAdapter(FileSystemAdapter):
    """
    Filesystem adapter for Studio Mode (Antigravity IDE).
    
    Uses standard Python file operations.
    """
    
    async def write_file(self, path: str, content: str) -> None:
        """Write file using aiofiles."""
        async with aiofiles.open(path, 'w') as f:
            await f.write(content)
    
    async def modify_file(self, path: str, old_content: str, new_content: str) -> None:
        """Modify file content."""
        async with aiofiles.open(path, 'r') as f:
            content = await f.read()
        
        updated = content.replace(old_content, new_content)
        
        async with aiofiles.open(path, 'w') as f:
            await f.write(updated)
    
    async def read_file(self, path: str) -> str:
        """Read file content."""
        async with aiofiles.open(path, 'r') as f:
            return await f.read()
    
    async def execute_command(
        self,
        command: str,
        cwd: str = ".",
        timeout: float = 30.0
    ) -> str:
        """Execute shell command."""
        proc = await asyncio.create_subprocess_shell(
            command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=cwd
        )
        
        try:
            stdout, stderr = await asyncio.wait_for(
                proc.communicate(),
                timeout=timeout
            )
            return stdout.decode() + stderr.decode()
        except asyncio.TimeoutError:
            proc.kill()
            raise TimeoutError(f"Command timed out: {command}")
    
    async def file_exists(self, path: str) -> bool:
        """Check if file exists."""
        return Path(path).exists()
    
    async def list_files(self, directory: str, pattern: str = "*") -> list[str]:
        """List files in directory."""
        path = Path(directory)
        return [str(f) for f in path.glob(pattern)]
    
    async def create_directory(self, path: str, parents: bool = False) -> None:
        """Create directory."""
        Path(path).mkdir(parents=parents, exist_ok=True)
```

4. **Implement Studio Template Engine**

```python
# File: plugins/studio/studio_template_engine.py

from core.interfaces.template_engine import TemplateEngine
from typing import Dict, Any, Tuple, List

class StudioTemplateEngine(TemplateEngine):
    """
    Template engine for Studio Mode.
    
    Uses LLM for code generation with Studio Mode patterns.
    """
    
    def __init__(self, llm_client):
        """Initialize with LLM client."""
        self.llm_client = llm_client
    
    async def generate_service(
        self,
        description: str,
        context: Dict[str, str]
    ) -> str:
        """Generate service code."""
        prompt = f"""
Generate a Python service class based on this description:
{description}

Context:
{context}

Use Studio Mode patterns and conventions.
"""
        return await self.llm_client.generate(prompt)
    
    async def generate_function(
        self,
        description: str,
        context: Dict[str, str],
        function_type: str = "sync"
    ) -> str:
        """Generate function code."""
        prompt = f"""
Generate a Python {function_type} function:
{description}

Context:
{context}
"""
        return await self.llm_client.generate(prompt)
    
    async def generate_test(
        self,
        code: str,
        context: Dict[str, str],
        test_type: str = "unit"
    ) -> str:
        """Generate test code."""
        prompt = f"""
Generate {test_type} tests for this code:
{code}

Context:
{context}
"""
        return await self.llm_client.generate(prompt)
    
    async def generate_documentation(
        self,
        code: str,
        context: Dict[str, str],
        doc_type: str = "docstring"
    ) -> str:
        """Generate documentation."""
        prompt = f"""
Generate {doc_type} documentation for:
{code}

Context:
{context}
"""
        return await self.llm_client.generate(prompt)
    
    async def validate_generated_code(
        self,
        code: str,
        validation_rules: Dict[str, Any]
    ) -> Tuple[bool, List[str]]:
        """Validate generated code."""
        errors = []
        
        # Basic validation
        if not code or len(code) < 10:
            errors.append("Generated code is too short")
        
        return len(errors) == 0, errors
```

5. **Create Studio Factory**

```python
# File: plugins/studio/studio_factory.py

from factory.plugin_factory import PluginFactory, register_plugin
from plugins.studio import (
    StudioContextProvider,
    StudioFileSystemAdapter,
    StudioTemplateEngine
)

class StudioPluginFactory(PluginFactory):
    """
    Factory for creating Studio Mode plugin adapters.
    """
    
    def create_context_provider(self, config_path=None, **kwargs):
        """Create Studio context provider."""
        return StudioContextProvider(config_path or ".studio/config")
    
    def create_filesystem_adapter(self, **kwargs):
        """Create Studio filesystem adapter."""
        return StudioFileSystemAdapter()
    
    def create_template_engine(self, llm_client=None, **kwargs):
        """Create Studio template engine."""
        if llm_client is None:
            raise ValueError("llm_client required for Studio plugin")
        return StudioTemplateEngine(llm_client)
    
    def get_plugin_name(self) -> str:
        """Get plugin name."""
        return "studio"

# Register Studio plugin
register_plugin("studio", StudioPluginFactory)
```

**Success Criteria:**
- [ ] Studio plugin structure created
- [ ] All three adapters implemented
- [ ] Studio factory created
- [ ] Studio plugin registered
- [ ] Basic tests passing

---

#### Day 3: Integration Testing

**Goal:** Test complete system with both plugins

**Tasks:**

1. **Create End-to-End Tests**

```python
# File: tests/test_e2e_integration.py

import pytest
from factory.plugin_factory import get_plugin_factory
from agents import ImplementationAgent

@pytest.mark.asyncio
async def test_kiro_plugin_e2e(kiro_tools, llm_client, coordinator, resolver):
    """Test complete workflow with Kiro plugin."""
    # Get Kiro factory
    factory = get_plugin_factory("kiro")
    
    # Create adapters
    context = factory.create_context_provider(kiro_tools=kiro_tools)
    filesystem = factory.create_filesystem_adapter(kiro_tools=kiro_tools)
    template = factory.create_template_engine(llm_client=llm_client)
    
    # Create agent
    agent = ImplementationAgent(
        subagent_id="impl-1",
        coordinator=coordinator,
        conflict_resolver=resolver,
        context_provider=context,
        filesystem=filesystem,
        template_engine=template
    )
    
    # Execute task
    await agent.initialize()
    result = await agent.execute_task(test_task)
    
    assert result.status == "completed"

@pytest.mark.asyncio
async def test_studio_plugin_e2e(llm_client, coordinator, resolver):
    """Test complete workflow with Studio plugin."""
    # Get Studio factory
    factory = get_plugin_factory("studio")
    
    # Create adapters
    context = factory.create_context_provider()
    filesystem = factory.create_filesystem_adapter()
    template = factory.create_template_engine(llm_client=llm_client)
    
    # Create agent
    agent = ImplementationAgent(
        subagent_id="impl-1",
        coordinator=coordinator,
        conflict_resolver=resolver,
        context_provider=context,
        filesystem=filesystem,
        template_engine=template
    )
    
    # Execute task
    await agent.initialize()
    result = await agent.execute_task(test_task)
    
    assert result.status == "completed"

@pytest.mark.asyncio
async def test_plugin_switching(kiro_tools, llm_client, coordinator, resolver):
    """Test switching between plugins."""
    # Test with Kiro
    kiro_factory = get_plugin_factory("kiro")
    kiro_agent = create_agent_with_factory(kiro_factory, kiro_tools, llm_client)
    kiro_result = await kiro_agent.execute_task(test_task)
    
    # Test with Studio
    studio_factory = get_plugin_factory("studio")
    studio_agent = create_agent_with_factory(studio_factory, None, llm_client)
    studio_result = await studio_agent.execute_task(test_task)
    
    # Both should succeed
    assert kiro_result.status == "completed"
    assert studio_result.status == "completed"
```

2. **Run All Tests**

```bash
# Run all tests
pytest .kiro/subagents/ -v

# Run integration tests
pytest .kiro/subagents/ -v -m integration

# Run e2e tests
pytest .kiro/subagents/tests/test_e2e_integration.py -v
```

**Success Criteria:**
- [ ] All unit tests passing
- [ ] All integration tests passing
- [ ] E2E tests passing
- [ ] Plugin switching works
- [ ] Both plugins functional

---

### Team Kiro: Support & Documentation

**Duration:** 3 days (support + documentation)

#### Day 1-2: Support Team Studio

**Tasks:**
- Answer questions about Kiro plugin
- Help with integration issues
- Provide usage examples
- Review factory implementation

#### Day 3: Final Documentation

**Tasks:**

1. **Create Plugin Development Guide**

```markdown
# File: docs/PLUGIN_DEVELOPMENT_GUIDE.md

# Plugin Development Guide

## Overview

This guide explains how to create new plugins for the subagents system.

## Plugin Structure

```
plugins/your_plugin/
├── __init__.py
├── your_context_provider.py
├── your_filesystem_adapter.py
├── your_template_engine.py
├── your_factory.py
├── utils/
└── tests/
```

## Implementation Steps

1. Implement ContextProvider interface
2. Implement FileSystemAdapter interface
3. Implement TemplateEngine interface
4. Create PluginFactory
5. Register plugin
6. Write tests

## Example: Kiro Plugin

See `plugins/kiro/` for complete example.
```

2. **Update Main README**

```markdown
# File: README.md

# Parallel Subagents System

## Plugins

The system supports multiple plugins:

- **Kiro Plugin:** For Kiro IDE environment
- **Studio Plugin:** For Studio Mode (Antigravity IDE)

## Usage

```python
from factory.plugin_factory import get_plugin_factory

# Get plugin factory
factory = get_plugin_factory("kiro")

# Create adapters
context = factory.create_context_provider(kiro_tools=tools)
filesystem = factory.create_filesystem_adapter(kiro_tools=tools)
template = factory.create_template_engine(llm_client=client)
```
```

**Success Criteria:**
- [ ] Plugin development guide created
- [ ] Main README updated
- [ ] All documentation complete
- [ ] Examples provided

---

## Phase 3 Success Criteria

### Overall Success

- [ ] Factory pattern implemented
- [ ] Plugin registry working
- [ ] Kiro plugin registered
- [ ] Studio plugin implemented
- [ ] Both plugins functional
- [ ] Plugin switching works
- [ ] All tests passing (unit + integration + e2e)
- [ ] Documentation complete

### Code Metrics

| Component | Expected Lines | Tests |
|-----------|---------------|-------|
| Factory pattern | ~300 | 10 |
| Studio plugin | ~600 | 20 |
| E2E tests | ~400 | 10 |
| Documentation | ~500 | - |
| **Total** | **~1,800** | **40** |

---

## Timeline

| Day | Team Studio | Team Kiro |
|-----|-------------|-----------|
| **Day 1** | Factory pattern | Support Team Studio |
| **Day 2** | Studio plugin | Support Team Studio |
| **Day 3** | Integration testing | Final documentation |

**Total Time:** 3 days

---

## Coordination

### Daily Syncs (15 min)

**Time:** End of each day  
**Attendees:** Both teams

**Agenda:**
- Progress update
- Blockers
- Questions
- Next day plan

### Phase 3 Completion Meeting (30 min)

**Time:** End of Day 3  
**Attendees:** Both teams

**Agenda:**
1. Demo complete system
2. Review test results
3. Discuss production deployment
4. Celebrate success!

---

## Risks & Mitigation

### Risk 1: Factory Pattern Complexity
**Mitigation:** Keep it simple, follow established patterns, comprehensive tests

### Risk 2: Plugin Incompatibilities
**Mitigation:** Interface compliance tests, early integration testing

### Risk 3: Integration Issues
**Mitigation:** Daily syncs, clear communication, Team Kiro support

---

## Next Steps

### Immediate Actions

**For Team Studio:**
1. Complete Phase 2A (agent refactoring)
2. Hold Phase 2 sync meeting
3. Begin Phase 3 Day 1 (factory pattern)

**For Team Kiro:**
1. ✅ Phase 2B complete
2. Wait for Phase 2 sync meeting
3. Prepare to support Team Studio in Phase 3

### After Phase 3

**Production Deployment:**
- Deploy to Kiro IDE
- Deploy to Studio Mode
- Monitor performance
- Gather feedback

---

## Questions?

- **Technical Questions:** GitHub Issues with `phase-3` label
- **Blockers:** Slack/Discord with `@team-studio` or `@team-kiro`
- **General Questions:** Async communication

---

## Conclusion

Phase 3 is the final phase of the refactoring project. After Phase 3:

- ✅ Core is generic and plugin-independent
- ✅ Multiple plugins supported (Kiro, Studio)
- ✅ Factory pattern for plugin management
- ✅ Complete test coverage
- ✅ Production ready

**Status:** 📋 READY TO START (waiting for Team Studio Phase 2A)

---

**Created:** January 29, 2026  
**Next Update:** After Phase 2 sync meeting  
**Next Milestone:** Phase 3 Day 1 kickoff
