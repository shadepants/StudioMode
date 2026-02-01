# Core Interfaces - Adapter Pattern for Parallel Subagents

**Version:** 1.0.0  
**Status:** FROZEN (changes require both team approvals)  
**Last Updated:** January 28, 2026

---

## Overview

This package defines the adapter interfaces that enable the core parallel subagent engine to work with different plugin implementations. The interfaces provide a clean separation between the generic coordination logic and project-specific implementations.

### Three Core Interfaces

1. **ContextProvider** - Loads project conventions and validation rules
2. **FileSystemAdapter** - Abstracts file operations
3. **TemplateEngine** - Generates code from templates

---

## Quick Start

### Using with Kiro Plugin

```python
from plugins.kiro import KiroContextProvider, KiroFileSystemAdapter, KiroTemplateEngine
from core.coordination import TaskCoordinator
from agents import ImplementationAgent

# Create Kiro adapters
context_provider = KiroContextProvider()
filesystem = KiroFileSystemAdapter(kiro_tools)
template_engine = KiroTemplateEngine()

# Create agent with Kiro plugin
agent = ImplementationAgent(
    subagent_id="impl-1",
    coordinator=coordinator,
    conflict_resolver=resolver,
    context_provider=context_provider,
    filesystem=filesystem,
    template_engine=template_engine
)
```

### Using with Studio Plugin

```python
from plugins.studio import StudioContextProvider, StudioFileSystemAdapter, StudioTemplateEngine

# Create Studio adapters
context_provider = StudioContextProvider(config_path="project.yaml")
filesystem = StudioFileSystemAdapter()
template_engine = StudioTemplateEngine()

# Create agent with Studio plugin (same interface!)
agent = ImplementationAgent(
    subagent_id="impl-1",
    coordinator=coordinator,
    conflict_resolver=resolver,
    context_provider=context_provider,
    filesystem=filesystem,
    template_engine=template_engine
)
```

---

## Interface Details

### 1. ContextProvider

**Purpose:** Load project-specific context and validation rules

**Key Methods:**
- `async load_context() -> Dict[str, str]` - Load conventions, patterns
- `get_validation_rules() -> Dict[str, Any]` - Get code validation rules
- `get_template_config() -> Dict[str, Any]` - Get template configuration

**Example Implementation:**

```python
from core.interfaces import ContextProvider
from pathlib import Path
from typing import Dict, Any

class MyContextProvider(ContextProvider):
    async def load_context(self) -> Dict[str, str]:
        """Load context from project files."""
        return {
            "tech": Path("docs/tech.md").read_text(),
            "conventions": Path("docs/conventions.md").read_text()
        }
    
    def get_validation_rules(self) -> Dict[str, Any]:
        """Return validation rules."""
        return {
            "required_imports": ["from myproject.config import"],
            "async_required": True
        }
    
    def get_template_config(self) -> Dict[str, Any]:
        """Return template configuration."""
        return {
            "test_framework": "pytest",
            "doc_style": "google"
        }
```

---

### 2. FileSystemAdapter

**Purpose:** Abstract file system operations

**Key Methods:**
- `async write_file(path, content)` - Write new file
- `async modify_file(path, old, new)` - Modify existing file
- `async read_file(path) -> str` - Read file content
- `async execute_command(command, cwd, timeout) -> str` - Run shell command
- `async file_exists(path) -> bool` - Check if file exists
- `async list_files(directory, pattern, recursive) -> List[str]` - List files
- `async create_directory(path, parents)` - Create directory

**Example Implementation:**

```python
from core.interfaces import FileSystemAdapter
from pathlib import Path
import subprocess

class MyFileSystemAdapter(FileSystemAdapter):
    async def write_file(self, path: str, content: str) -> None:
        """Write file using pathlib."""
        Path(path).write_text(content)
    
    async def modify_file(self, path: str, old: str, new: str) -> None:
        """Modify file by replacing content."""
        content = Path(path).read_text()
        updated = content.replace(old, new)
        Path(path).write_text(updated)
    
    async def read_file(self, path: str) -> str:
        """Read file."""
        return Path(path).read_text()
    
    async def execute_command(self, command: str, cwd: str = None, timeout: float = None) -> str:
        """Execute command."""
        result = subprocess.run(
            command,
            shell=True,
            cwd=cwd,
            timeout=timeout,
            capture_output=True,
            text=True
        )
        if result.returncode != 0:
            raise RuntimeError(f"Command failed: {result.stderr}")
        return result.stdout
    
    async def file_exists(self, path: str) -> bool:
        """Check if file exists."""
        return Path(path).exists()
    
    async def list_files(self, directory: str, pattern: str = "*", recursive: bool = False) -> list:
        """List files."""
        path = Path(directory)
        if recursive:
            return [str(f) for f in path.rglob(pattern)]
        return [str(f) for f in path.glob(pattern)]
    
    async def create_directory(self, path: str, parents: bool = True) -> None:
        """Create directory."""
        Path(path).mkdir(parents=parents, exist_ok=True)
```

---

### 3. TemplateEngine

**Purpose:** Generate code from templates

**Key Methods:**
- `async generate_service(description, context) -> str` - Generate service code
- `async generate_function(description, context, type) -> str` - Generate function
- `async generate_test(code, context, type) -> str` - Generate tests
- `async generate_documentation(code, context, type) -> str` - Generate docs
- `async validate_generated_code(code, rules) -> tuple[bool, List[str]]` - Validate code

**Example Implementation:**

```python
from core.interfaces import TemplateEngine
from typing import Dict, Any, Optional, List

class MyTemplateEngine(TemplateEngine):
    async def generate_service(self, description: str, context: Dict[str, Any]) -> str:
        """Generate service code."""
        # Use templates, LLM, or other generation method
        return f'''
class MyService:
    """Generated service: {description}"""
    
    async def process(self):
        pass
'''
    
    async def generate_function(self, description: str, context: Dict[str, Any], function_type: Optional[str] = None) -> str:
        """Generate function code."""
        if function_type == "async":
            return f'async def my_function():\n    """{description}"""\n    pass'
        return f'def my_function():\n    """{description}"""\n    pass'
    
    async def generate_test(self, code: str, context: Dict[str, Any], test_type: Optional[str] = None) -> str:
        """Generate test code."""
        return f'''
import pytest

@pytest.mark.asyncio
async def test_generated():
    """Test for generated code."""
    assert True
'''
    
    async def generate_documentation(self, code: str, context: Dict[str, Any], doc_type: Optional[str] = None) -> str:
        """Generate documentation."""
        return '"""Generated documentation."""'
    
    async def validate_generated_code(self, code: str, validation_rules: Dict[str, Any]) -> tuple[bool, List[str]]:
        """Validate code."""
        errors = []
        
        # Check async requirement
        if validation_rules.get("async_required") and "async def" not in code:
            errors.append("Code must use async/await")
        
        # Check required imports
        for required_import in validation_rules.get("required_imports", []):
            if required_import not in code:
                errors.append(f"Missing required import: {required_import}")
        
        return (len(errors) == 0, errors)
```

---

## Mock Implementations for Testing

Mock adapters are provided for testing agents without real implementations:

```python
from core.interfaces.mocks import MockContextProvider, MockFileSystemAdapter, MockTemplateEngine

# Use mocks in tests
context_provider = MockContextProvider()
filesystem = MockFileSystemAdapter()
template_engine = MockTemplateEngine()

agent = ImplementationAgent(
    subagent_id="test-agent",
    coordinator=mock_coordinator,
    conflict_resolver=mock_resolver,
    context_provider=context_provider,
    filesystem=filesystem,
    template_engine=template_engine
)
```

---

## Interface Compliance Testing

Test that your implementation correctly implements the interfaces:

```python
from core.interfaces.tests import test_context_provider_compliance

# Test your implementation
provider = MyContextProvider()
test_context_provider_compliance(provider)  # Raises AssertionError if non-compliant
```

---

## Version History

- **v1.0.0** (2026-01-28): Initial interface definitions
  - ContextProvider with load_context, get_validation_rules, get_template_config
  - FileSystemAdapter with write_file, modify_file, read_file, execute_command, file_exists, list_files, create_directory
  - TemplateEngine with generate_service, generate_function, generate_test, generate_documentation, validate_generated_code

---

## Interface Change Process

Interfaces are **FROZEN** after Phase 0. Changes require:

1. Proposal from either team with justification
2. Review by other team (24 hour window)
3. Approval from both teams
4. Version bump (v1.0 → v1.1)
5. Both teams update implementations

---

## Support

- **Interface Questions:** GitHub Issues with `interface-question` label
- **Bug Reports:** GitHub Issues with `bug` label
- **Team Kiro:** Works on `plugins/kiro/`
- **Team Studio:** Works on `core/`, `agents/`, `plugins/studio/`

---

**Next Steps:**
1. Team Kiro: Review these interfaces
2. Team Kiro: Confirm interfaces are implementable
3. Both teams: Approve interfaces
4. Tag repository as `v1.0-interfaces`
5. Begin parallel development (Phase 1)
