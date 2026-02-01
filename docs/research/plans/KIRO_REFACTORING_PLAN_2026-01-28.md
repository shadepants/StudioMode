# Core + Plugins Refactoring Plan
## Kiro Parallel Subagents - Dependency Decoupling

**Goal:** Extract a pure, generic coordination engine while maintaining Kiro integration through adapters.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    Application Layer                         │
│  ┌──────────────────────┐      ┌──────────────────────┐    │
│  │   Kiro Plugin        │      │   Local Plugin       │    │
│  │  (Studio Mode)       │      │   (Generic)          │    │
│  └──────────────────────┘      └──────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                    Adapter Layer                             │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │ Context      │  │ FileSystem   │  │ Template     │     │
│  │ Provider     │  │ Adapter      │  │ Engine       │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
└─────────────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                    Core Engine (Generic)                     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │ Task         │  │ File Lock    │  │ Conflict     │     │
│  │ Coordinator  │  │ Manager      │  │ Resolver     │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
│  ┌──────────────┐  ┌──────────────┐                        │
│  │ Progress     │  │ Validation   │                        │
│  │ Tracker      │  │ Pipeline     │                        │
│  └──────────────┘  └──────────────┘                        │
└─────────────────────────────────────────────────────────────┘
```

---

## Phase 1: Extract Core Engine (Generic Kernel)

### 1.1 Create Core Package Structure

```
.kiro/subagents/
├── core/                          # NEW: Pure generic engine
│   ├── __init__.py
│   ├── models.py                  # Generic models only
│   ├── coordination/
│   │   ├── __init__.py
│   │   ├── task_coordinator.py   # MOVED & CLEANED
│   │   ├── file_lock_manager.py  # MOVED & CLEANED
│   │   └── conflict_resolver.py  # MOVED & CLEANED
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── progress_tracker.py   # MOVED & CLEANED
│   │   └── validation_pipeline.py # MOVED & CLEANED
│   └── interfaces/                # NEW: Adapter interfaces
│       ├── __init__.py
│       ├── context_provider.py
│       ├── filesystem_adapter.py
│       └── template_engine.py
```

**Rules for `core/`:**
- ❌ NO imports from `.kiro/` paths
- ❌ NO hardcoded Studio Mode patterns
- ❌ NO references to Kiro tools
- ✅ Only generic Python (asyncio, pathlib, typing)
- ✅ Configuration via dependency injection

---

### 1.2 Define Adapter Interfaces

#### `core/interfaces/context_provider.py`
```python
from abc import ABC, abstractmethod
from typing import Dict

class ContextProvider(ABC):
    """Provides project-specific context for code generation."""
    
    @abstractmethod
    async def load_context(self) -> Dict[str, str]:
        """
        Load context data (conventions, patterns, etc.).
        
        Returns:
            Dict mapping context keys to content strings
        """
        pass
    
    @abstractmethod
    def get_validation_rules(self) -> Dict[str, any]:
        """
        Get validation rules for generated code.
        
        Returns:
            Dict with validation configuration
        """
        pass
```

#### `core/interfaces/filesystem_adapter.py`
```python
from abc import ABC, abstractmethod
from typing import List

class FileSystemAdapter(ABC):
    """Abstracts file system operations."""
    
    @abstractmethod
    async def write_file(self, path: str, content: str) -> None:
        """Write content to a new file."""
        pass
    
    @abstractmethod
    async def modify_file(self, path: str, old_content: str, new_content: str) -> None:
        """Modify existing file content."""
        pass
    
    @abstractmethod
    async def read_file(self, path: str) -> str:
        """Read file content."""
        pass
    
    @abstractmethod
    async def execute_command(self, command: str, cwd: str = None) -> str:
        """Execute shell command."""
        pass
    
    @abstractmethod
    async def file_exists(self, path: str) -> bool:
        """Check if file exists."""
        pass
```

#### `core/interfaces/template_engine.py`
```python
from abc import ABC, abstractmethod
from typing import Dict, Any

class TemplateEngine(ABC):
    """Generates code from templates."""
    
    @abstractmethod
    async def generate_service(self, task_description: str, context: Dict[str, Any]) -> str:
        """Generate service code."""
        pass
    
    @abstractmethod
    async def generate_function(self, task_description: str, context: Dict[str, Any]) -> str:
        """Generate function code."""
        pass
    
    @abstractmethod
    async def generate_test(self, code: str, context: Dict[str, Any]) -> str:
        """Generate test code."""
        pass
```

---

## Phase 2: Refactor Specialized Agents

### 2.1 Update SpecializedSubagent Base Class

**Before (Hardcoded):**
```python
class SpecializedSubagent:
    def _load_studio_mode_context(self) -> Dict[str, str]:
        steering_files = {
            "tech": ".kiro/steering/tech.md",  # HARDCODED!
            "structure": ".kiro/steering/structure.md",
            "conventions": ".kiro/steering/Python-Conventions.md",
            "product": ".kiro/steering/product.md"
        }
        # ...
```

**After (Injected):**
```python
class SpecializedSubagent:
    def __init__(
        self,
        subagent_id: str,
        specialization: str,
        coordinator: TaskCoordinator,
        conflict_resolver: ConflictResolver,
        context_provider: ContextProvider,      # INJECTED
        filesystem: FileSystemAdapter,          # INJECTED
        template_engine: TemplateEngine = None  # INJECTED
    ):
        self.subagent_id = subagent_id
        self.specialization = specialization
        self.coordinator = coordinator
        self.conflict_resolver = conflict_resolver
        self.context_provider = context_provider
        self.filesystem = filesystem
        self.template_engine = template_engine
        self.context = None
    
    async def _load_context(self) -> None:
        """Load context from provider."""
        self.context = await self.context_provider.load_context()
```

---

### 2.2 Update ImplementationAgent

**Before (Hardcoded Validation):**
```python
def _validate_imports(self, code: str) -> List[str]:
    errors = []
    if "from .core.config.settings import" not in code:  # HARDCODED!
        errors.append("Missing import from .core.config.settings")
    return errors
```

**After (Configurable Validation):**
```python
def _validate_imports(self, code: str) -> List[str]:
    """Validate imports based on context provider rules."""
    errors = []
    rules = self.context_provider.get_validation_rules()
    
    required_imports = rules.get('required_imports', [])
    for import_pattern in required_imports:
        if import_pattern not in code:
            errors.append(f"Missing required import: {import_pattern}")
    
    return errors
```

---

## Phase 3: Implement Plugins

### 3.1 Kiro Plugin (Studio Mode)

```
.kiro/subagents/
├── plugins/
│   ├── __init__.py
│   ├── kiro/                      # NEW: Kiro-specific plugin
│   │   ├── __init__.py
│   │   ├── kiro_context_provider.py
│   │   ├── kiro_filesystem_adapter.py
│   │   ├── kiro_template_engine.py
│   │   └── kiro_config.py
```

#### `plugins/kiro/kiro_context_provider.py`
```python
from core.interfaces.context_provider import ContextProvider
from typing import Dict
from pathlib import Path

class KiroContextProvider(ContextProvider):
    """Provides Studio Mode context from .kiro/steering/ files."""
    
    def __init__(self, steering_dir: str = ".kiro/steering"):
        self.steering_dir = Path(steering_dir)
    
    async def load_context(self) -> Dict[str, str]:
        """Load Studio Mode steering files."""
        context = {}
        
        files = {
            "tech": "tech.md",
            "structure": "structure.md",
            "conventions": "Python-Conventions.md",
            "product": "product.md"
        }
        
        for key, filename in files.items():
            file_path = self.steering_dir / filename
            if file_path.exists():
                context[key] = file_path.read_text()
        
        return context
    
    def get_validation_rules(self) -> Dict[str, any]:
        """Return Studio Mode validation rules."""
        return {
            'required_imports': [
                'from .core.config.settings import',
                'from .core.services.base_service import BaseAgentService'
            ],
            'required_base_class': 'BaseAgentService',
            'async_required': True,
            'memory_client_pattern': 'AsyncMemoryClient'
        }
```

#### `plugins/kiro/kiro_filesystem_adapter.py`
```python
from core.interfaces.filesystem_adapter import FileSystemAdapter
from typing import Optional

class KiroFileSystemAdapter(FileSystemAdapter):
    """Wraps Kiro tools (fsWrite, strReplace, executePwsh)."""
    
    def __init__(self, kiro_tools):
        """
        Args:
            kiro_tools: Object with fsWrite, strReplace, executePwsh methods
        """
        self.tools = kiro_tools
    
    async def write_file(self, path: str, content: str) -> None:
        """Use Kiro's fsWrite tool."""
        await self.tools.fsWrite(path=path, text=content)
    
    async def modify_file(self, path: str, old_content: str, new_content: str) -> None:
        """Use Kiro's strReplace tool."""
        await self.tools.strReplace(
            path=path,
            oldStr=old_content,
            newStr=new_content
        )
    
    async def execute_command(self, command: str, cwd: str = None) -> str:
        """Use Kiro's executePwsh tool."""
        result = await self.tools.executePwsh(command=command, cwd=cwd)
        return result.stdout
    
    async def read_file(self, path: str) -> str:
        """Use Kiro's readFile tool."""
        result = await self.tools.readFile(path=path)
        return result.content
    
    async def file_exists(self, path: str) -> bool:
        """Check if file exists using Kiro tools."""
        try:
            await self.read_file(path)
            return True
        except:
            return False
```

---

### 3.2 Local Plugin (Generic)

```
.kiro/subagents/
├── plugins/
│   ├── local/                     # NEW: Generic local plugin
│   │   ├── __init__.py
│   │   ├── local_context_provider.py
│   │   ├── local_filesystem_adapter.py
│   │   ├── local_template_engine.py
│   │   └── local_config.yaml
```

#### `plugins/local/local_context_provider.py`
```python
from core.interfaces.context_provider import ContextProvider
from typing import Dict
import yaml
from pathlib import Path

class LocalContextProvider(ContextProvider):
    """Provides context from local config file."""
    
    def __init__(self, config_path: str = "project_config.yaml"):
        self.config_path = Path(config_path)
        self.config = self._load_config()
    
    def _load_config(self) -> Dict:
        """Load configuration from YAML."""
        if self.config_path.exists():
            with open(self.config_path) as f:
                return yaml.safe_load(f)
        return {}
    
    async def load_context(self) -> Dict[str, str]:
        """Load context from config."""
        context = {}
        
        # Load conventions from config
        conventions_path = self.config.get('conventions_file')
        if conventions_path and Path(conventions_path).exists():
            context['conventions'] = Path(conventions_path).read_text()
        
        # Load templates
        templates_dir = self.config.get('templates_dir', 'templates/')
        if Path(templates_dir).exists():
            for template_file in Path(templates_dir).glob('*.md'):
                context[template_file.stem] = template_file.read_text()
        
        return context
    
    def get_validation_rules(self) -> Dict[str, any]:
        """Return validation rules from config."""
        return self.config.get('validation_rules', {
            'required_imports': [],
            'async_required': False
        })
```

#### `plugins/local/local_filesystem_adapter.py`
```python
from core.interfaces.filesystem_adapter import FileSystemAdapter
from pathlib import Path
import subprocess

class LocalFileSystemAdapter(FileSystemAdapter):
    """Uses standard Python pathlib and subprocess."""
    
    async def write_file(self, path: str, content: str) -> None:
        """Write file using pathlib."""
        file_path = Path(path)
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(content)
    
    async def modify_file(self, path: str, old_content: str, new_content: str) -> None:
        """Modify file by replacing content."""
        file_path = Path(path)
        current_content = file_path.read_text()
        updated_content = current_content.replace(old_content, new_content)
        file_path.write_text(updated_content)
    
    async def read_file(self, path: str) -> str:
        """Read file using pathlib."""
        return Path(path).read_text()
    
    async def execute_command(self, command: str, cwd: str = None) -> str:
        """Execute command using subprocess."""
        result = subprocess.run(
            command,
            shell=True,
            cwd=cwd,
            capture_output=True,
            text=True
        )
        return result.stdout
    
    async def file_exists(self, path: str) -> bool:
        """Check if file exists."""
        return Path(path).exists()
```

---

## Phase 4: Configuration & Factory

### 4.1 Plugin Factory

#### `plugins/factory.py`
```python
from typing import Tuple
from core.interfaces import ContextProvider, FileSystemAdapter, TemplateEngine

class PluginFactory:
    """Factory for creating plugin instances."""
    
    @staticmethod
    def create_kiro_plugin(kiro_tools) -> Tuple[ContextProvider, FileSystemAdapter, TemplateEngine]:
        """Create Kiro plugin instances."""
        from plugins.kiro.kiro_context_provider import KiroContextProvider
        from plugins.kiro.kiro_filesystem_adapter import KiroFileSystemAdapter
        from plugins.kiro.kiro_template_engine import KiroTemplateEngine
        
        context_provider = KiroContextProvider()
        filesystem = KiroFileSystemAdapter(kiro_tools)
        template_engine = KiroTemplateEngine()
        
        return context_provider, filesystem, template_engine
    
    @staticmethod
    def create_local_plugin(config_path: str = "project_config.yaml") -> Tuple[ContextProvider, FileSystemAdapter, TemplateEngine]:
        """Create local plugin instances."""
        from plugins.local.local_context_provider import LocalContextProvider
        from plugins.local.local_filesystem_adapter import LocalFileSystemAdapter
        from plugins.local.local_template_engine import LocalTemplateEngine
        
        context_provider = LocalContextProvider(config_path)
        filesystem = LocalFileSystemAdapter()
        template_engine = LocalTemplateEngine()
        
        return context_provider, filesystem, template_engine
```

---

### 4.2 Usage Examples

#### Kiro Mode (Studio Mode)
```python
from plugins.factory import PluginFactory
from core.coordination.task_coordinator import TaskCoordinator
from agents.implementation_agent import ImplementationAgent

# Create Kiro plugin
context_provider, filesystem, template_engine = PluginFactory.create_kiro_plugin(kiro_tools)

# Create coordinator
coordinator = TaskCoordinator()

# Create agent with Kiro plugin
agent = ImplementationAgent(
    subagent_id="impl-1",
    coordinator=coordinator,
    conflict_resolver=conflict_resolver,
    context_provider=context_provider,
    filesystem=filesystem,
    template_engine=template_engine
)
```

#### Local Mode (Generic)
```python
from plugins.factory import PluginFactory
from core.coordination.task_coordinator import TaskCoordinator
from agents.implementation_agent import ImplementationAgent

# Create local plugin
context_provider, filesystem, template_engine = PluginFactory.create_local_plugin()

# Create coordinator
coordinator = TaskCoordinator()

# Create agent with local plugin
agent = ImplementationAgent(
    subagent_id="impl-1",
    coordinator=coordinator,
    conflict_resolver=conflict_resolver,
    context_provider=context_provider,
    filesystem=filesystem,
    template_engine=template_engine
)
```

---

## Implementation Checklist

### Phase 1: Core Extraction (2-3 days)
- [ ] Create `core/` directory structure
- [ ] Define adapter interfaces
- [ ] Move coordination classes to `core/coordination/`
- [ ] Remove all Kiro-specific imports from core
- [ ] Update tests to use core imports

### Phase 2: Agent Refactoring (2-3 days)
- [ ] Update `SpecializedSubagent` to accept adapters
- [ ] Refactor `ImplementationAgent` validation
- [ ] Refactor `TestingAgent` test execution
- [ ] Refactor `DocumentationAgent` file operations
- [ ] Refactor `RefactoringAgent` file operations

### Phase 3: Plugin Implementation (3-4 days)
- [ ] Implement `KiroContextProvider`
- [ ] Implement `KiroFileSystemAdapter`
- [ ] Implement `KiroTemplateEngine`
- [ ] Implement `LocalContextProvider`
- [ ] Implement `LocalFileSystemAdapter`
- [ ] Implement `LocalTemplateEngine`
- [ ] Create `PluginFactory`

### Phase 4: Testing & Documentation (2-3 days)
- [ ] Update all tests to use plugins
- [ ] Add plugin-specific tests
- [ ] Create example configurations
- [ ] Update documentation
- [ ] Create migration guide

**Total Estimated Effort:** 9-13 days

---

## Benefits

### Immediate Benefits
1. ✅ **No Code Duplication** - Single codebase, no drift
2. ✅ **Clear Separation** - Core engine is truly generic
3. ✅ **Easy Testing** - Mock adapters for unit tests
4. ✅ **Flexible Deployment** - Same code, different plugins

### Long-term Benefits
1. ✅ **Maintainability** - Bug fixes apply to both modes
2. ✅ **Extensibility** - Easy to add new plugins (GitHub, GitLab, etc.)
3. ✅ **Portability** - Core engine can be published as standalone package
4. ✅ **Testability** - Adapters can be mocked/stubbed easily

---

## Migration Strategy

### For Existing Code
1. **Week 1:** Extract core, define interfaces
2. **Week 2:** Implement Kiro plugin, update agents
3. **Week 3:** Implement local plugin, comprehensive testing

### For New Development
- All new features go into `core/` (generic)
- Kiro-specific features go into `plugins/kiro/`
- Local-specific features go into `plugins/local/`

---

## Success Criteria

- [ ] Core engine has ZERO Kiro dependencies
- [ ] Core engine has ZERO Studio Mode assumptions
- [ ] Both plugins work with same core
- [ ] All existing tests pass
- [ ] New plugin tests added
- [ ] Documentation updated
- [ ] Example configurations provided

---

**Next Steps:** Begin Phase 1 - Core Extraction
