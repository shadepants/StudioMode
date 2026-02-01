# Plugin Development Template

**Version:** 1.0  
**Date:** January 29, 2026  
**Purpose:** Template for creating new IDE plugins

---

## Overview

This template guides you through creating a new plugin for the subagents system. Follow these steps to create a plugin for your IDE environment.

---

## Prerequisites

- Python 3.10+
- Understanding of your IDE's API/tools
- Familiarity with async/await patterns
- Access to the subagents core interfaces

---

## Step 1: Plugin Structure

Create the plugin directory structure:

```bash
mkdir -p .kiro/subagents/plugins/YOUR_IDE/{utils,tests,examples}
cd .kiro/subagents/plugins/YOUR_IDE

# Create files
touch __init__.py
touch your_ide_context_provider.py
touch your_ide_filesystem_adapter.py
touch your_ide_template_engine.py
touch your_ide_config.py
touch your_ide_factory.py
```

Final structure:

```
plugins/YOUR_IDE/
├── __init__.py
├── your_ide_context_provider.py
├── your_ide_filesystem_adapter.py
├── your_ide_template_engine.py
├── your_ide_config.py
├── your_ide_factory.py
├── utils/
│   └── __init__.py
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_your_ide_context_provider.py
│   ├── test_your_ide_filesystem_adapter.py
│   └── test_your_ide_template_engine.py
└── examples/
    └── basic_usage.py
```

---

## Step 2: Configuration

### your_ide_config.py

```python
"""Configuration for YOUR_IDE plugin."""

from pathlib import Path
from typing import Dict, Any

# Plugin metadata
PLUGIN_NAME = "your_ide"
PLUGIN_VERSION = "1.0.0"
PLUGIN_DESCRIPTION = "YOUR_IDE plugin for subagents system"

# Context file paths (adjust for your IDE)
CONTEXT_FILES = {
    "tech": ".your_ide/config/tech.md",
    "conventions": ".your_ide/config/conventions.md",
    "structure": ".your_ide/config/structure.md",
    "product": ".your_ide/config/product.md",
}

# Validation rules
VALIDATION_RULES: Dict[str, Any] = {
    "required_imports": [
        # Add your IDE-specific required imports
    ],
    "forbidden_imports": [
        # Add forbidden imports
    ],
    "async_required": True,
    # Add more rules as needed
}

# Template configuration
TEMPLATE_CONFIG: Dict[str, Any] = {
    "service_template": "your_ide_style",
    "function_template": "async_first",
    "test_framework": "pytest",
    "test_style": "property_based",
    "doc_style": "google",
    "import_style": "absolute",
}

# Performance thresholds
PERFORMANCE_THRESHOLDS = {
    "load_context": {"warning": 1.0, "error": 5.0},
    "write_file": {"warning": 0.5, "error": 2.0},
    "execute_command": {"warning": 10.0, "error": 30.0},
    "generate_code": {"warning": 30.0, "error": 120.0},
}
```

---

## Step 3: Context Provider

### your_ide_context_provider.py

```python
"""Context provider for YOUR_IDE."""

from typing import Dict, Any
from core.interfaces.context_provider import ContextProvider
from .your_ide_config import CONTEXT_FILES, VALIDATION_RULES, TEMPLATE_CONFIG


class YourIDEContextProvider(ContextProvider):
    """
    Context provider for YOUR_IDE environment.
    
    Loads project context from YOUR_IDE configuration files
    and provides validation rules and template configuration.
    
    Args:
        ide_tools: YOUR_IDE tools interface for file operations
    
    Example:
        >>> provider = YourIDEContextProvider(ide_tools)
        >>> context = await provider.load_context()
        >>> print(context['tech'])
    """
    
    def __init__(self, ide_tools) -> None:
        """Initialize context provider with YOUR_IDE tools."""
        self.tools = ide_tools
        self._context_cache: Dict[str, str] = {}
    
    async def load_context(self) -> Dict[str, str]:
        """
        Load project context from YOUR_IDE configuration files.
        
        Returns:
            Dictionary mapping context keys to content strings.
            Keys: 'tech', 'conventions', 'structure', 'product'
        
        Raises:
            IOError: If configuration files cannot be read
        """
        context = {}
        
        for key, file_path in CONTEXT_FILES.items():
            try:
                # Use YOUR_IDE's file reading API
                content = await self.tools.read_file(
                    path=file_path,
                    explanation=f"Loading {key} context"
                )
                context[key] = content
            except Exception as e:
                # Handle missing files gracefully
                context[key] = f"# {key.title()} context not available"
        
        self._context_cache = context
        return context
    
    def get_validation_rules(self) -> Dict[str, Any]:
        """
        Get validation rules for YOUR_IDE environment.
        
        Returns:
            Dictionary of validation rules
        """
        return VALIDATION_RULES.copy()
    
    def get_template_config(self) -> Dict[str, Any]:
        """
        Get template configuration for YOUR_IDE environment.
        
        Returns:
            Dictionary of template settings
        """
        return TEMPLATE_CONFIG.copy()
```

---

## Step 4: Filesystem Adapter

### your_ide_filesystem_adapter.py

```python
"""Filesystem adapter for YOUR_IDE."""

from typing import List
from core.interfaces.filesystem_adapter import FileSystemAdapter


class YourIDEFileSystemAdapter(FileSystemAdapter):
    """
    Filesystem adapter for YOUR_IDE environment.
    
    Provides file operations using YOUR_IDE's tools interface.
    
    Args:
        ide_tools: YOUR_IDE tools interface
    
    Example:
        >>> adapter = YourIDEFileSystemAdapter(ide_tools)
        >>> await adapter.write_file("test.py", "print('hello')")
    """
    
    def __init__(self, ide_tools) -> None:
        """Initialize filesystem adapter with YOUR_IDE tools."""
        self.tools = ide_tools
    
    async def write_file(self, path: str, content: str) -> None:
        """
        Write content to file using YOUR_IDE tools.
        
        Args:
            path: File path relative to workspace root
            content: Content to write
        
        Raises:
            IOError: If file cannot be written
        """
        await self.tools.write_file(path=path, content=content)
    
    async def modify_file(
        self,
        path: str,
        old_content: str,
        new_content: str
    ) -> None:
        """
        Modify file by replacing old content with new content.
        
        Args:
            path: File path relative to workspace root
            old_content: Content to replace
            new_content: Replacement content
        
        Raises:
            IOError: If file cannot be modified
            ValueError: If old_content not found in file
        """
        await self.tools.modify_file(
            path=path,
            old_content=old_content,
            new_content=new_content
        )
    
    async def read_file(self, path: str) -> str:
        """
        Read file content using YOUR_IDE tools.
        
        Args:
            path: File path relative to workspace root
        
        Returns:
            File content as string
        
        Raises:
            IOError: If file cannot be read
        """
        return await self.tools.read_file(path=path)
    
    async def execute_command(
        self,
        command: str,
        cwd: str = ".",
        timeout: float = 30.0
    ) -> str:
        """
        Execute shell command using YOUR_IDE tools.
        
        Args:
            command: Command to execute
            cwd: Working directory (default: current directory)
            timeout: Command timeout in seconds
        
        Returns:
            Command output (stdout + stderr)
        
        Raises:
            TimeoutError: If command exceeds timeout
            RuntimeError: If command fails
        """
        return await self.tools.execute_command(
            command=command,
            cwd=cwd,
            timeout=timeout
        )
    
    async def file_exists(self, path: str) -> bool:
        """
        Check if file exists.
        
        Args:
            path: File path relative to workspace root
        
        Returns:
            True if file exists, False otherwise
        """
        return await self.tools.file_exists(path=path)
    
    async def list_files(
        self,
        directory: str,
        pattern: str = "*"
    ) -> List[str]:
        """
        List files in directory matching pattern.
        
        Args:
            directory: Directory path relative to workspace root
            pattern: Glob pattern (default: "*" for all files)
        
        Returns:
            List of file paths
        """
        return await self.tools.list_files(
            directory=directory,
            pattern=pattern
        )
    
    async def create_directory(
        self,
        path: str,
        parents: bool = False
    ) -> None:
        """
        Create directory.
        
        Args:
            path: Directory path relative to workspace root
            parents: Create parent directories if needed
        
        Raises:
            IOError: If directory cannot be created
        """
        await self.tools.create_directory(path=path, parents=parents)
```

---

## Step 5: Template Engine

### your_ide_template_engine.py

```python
"""Template engine for YOUR_IDE."""

from typing import Dict, Any, Tuple, List
from core.interfaces.template_engine import TemplateEngine


class YourIDETemplateEngine(TemplateEngine):
    """
    Template engine for YOUR_IDE environment.
    
    Uses LLM for code generation with YOUR_IDE patterns.
    
    Args:
        llm_client: LLM client for code generation
    
    Example:
        >>> engine = YourIDETemplateEngine(llm_client)
        >>> code = await engine.generate_service("Create auth service", context)
    """
    
    def __init__(self, llm_client) -> None:
        """Initialize template engine with LLM client."""
        self.llm_client = llm_client
    
    async def generate_service(
        self,
        description: str,
        context: Dict[str, str]
    ) -> str:
        """
        Generate service code based on description and context.
        
        Args:
            description: Service description
            context: Project context (tech, conventions, etc.)
        
        Returns:
            Generated service code
        """
        prompt = self._build_service_prompt(description, context)
        return await self.llm_client.generate(prompt)
    
    async def generate_function(
        self,
        description: str,
        context: Dict[str, str],
        function_type: str = "sync"
    ) -> str:
        """
        Generate function code based on description and context.
        
        Args:
            description: Function description
            context: Project context
            function_type: "sync" or "async"
        
        Returns:
            Generated function code
        """
        prompt = self._build_function_prompt(description, context, function_type)
        return await self.llm_client.generate(prompt)
    
    async def generate_test(
        self,
        code: str,
        context: Dict[str, str],
        test_type: str = "unit"
    ) -> str:
        """
        Generate test code for given code.
        
        Args:
            code: Code to test
            context: Project context
            test_type: "unit", "integration", or "e2e"
        
        Returns:
            Generated test code
        """
        prompt = self._build_test_prompt(code, context, test_type)
        return await self.llm_client.generate(prompt)
    
    async def generate_documentation(
        self,
        code: str,
        context: Dict[str, str],
        doc_type: str = "docstring"
    ) -> str:
        """
        Generate documentation for given code.
        
        Args:
            code: Code to document
            context: Project context
            doc_type: "docstring", "readme", or "api"
        
        Returns:
            Generated documentation
        """
        prompt = self._build_doc_prompt(code, context, doc_type)
        return await self.llm_client.generate(prompt)
    
    async def validate_generated_code(
        self,
        code: str,
        validation_rules: Dict[str, Any]
    ) -> Tuple[bool, List[str]]:
        """
        Validate generated code against rules.
        
        Args:
            code: Generated code to validate
            validation_rules: Validation rules to check
        
        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []
        
        # Check required imports
        if "required_imports" in validation_rules:
            for required in validation_rules["required_imports"]:
                if required not in code:
                    errors.append(f"Missing required import: {required}")
        
        # Check forbidden imports
        if "forbidden_imports" in validation_rules:
            for forbidden in validation_rules["forbidden_imports"]:
                if forbidden in code:
                    errors.append(f"Forbidden import found: {forbidden}")
        
        # Check async requirement
        if validation_rules.get("async_required", False):
            if "async def" not in code and "await" not in code:
                errors.append("Code must use async/await")
        
        # Add more validation checks as needed
        
        return len(errors) == 0, errors
    
    def _build_service_prompt(
        self,
        description: str,
        context: Dict[str, str]
    ) -> str:
        """Build prompt for service generation."""
        return f"""
Generate a Python service class based on this description:
{description}

Project Context:
- Technology: {context.get('tech', 'N/A')}
- Conventions: {context.get('conventions', 'N/A')}

Use YOUR_IDE patterns and best practices.
"""
    
    def _build_function_prompt(
        self,
        description: str,
        context: Dict[str, str],
        function_type: str
    ) -> str:
        """Build prompt for function generation."""
        return f"""
Generate a Python {function_type} function:
{description}

Context: {context}
"""
    
    def _build_test_prompt(
        self,
        code: str,
        context: Dict[str, str],
        test_type: str
    ) -> str:
        """Build prompt for test generation."""
        return f"""
Generate {test_type} tests for this code:
{code}

Context: {context}
"""
    
    def _build_doc_prompt(
        self,
        code: str,
        context: Dict[str, str],
        doc_type: str
    ) -> str:
        """Build prompt for documentation generation."""
        return f"""
Generate {doc_type} documentation for:
{code}

Context: {context}
"""
```

---

## Step 6: Plugin Factory

### your_ide_factory.py

```python
"""Plugin factory for YOUR_IDE."""

from factory.plugin_factory import PluginFactory, register_plugin
from .your_ide_context_provider import YourIDEContextProvider
from .your_ide_filesystem_adapter import YourIDEFileSystemAdapter
from .your_ide_template_engine import YourIDETemplateEngine


class YourIDEPluginFactory(PluginFactory):
    """
    Factory for creating YOUR_IDE plugin adapters.
    
    Example:
        >>> factory = YourIDEPluginFactory()
        >>> context = factory.create_context_provider(ide_tools=tools)
    """
    
    def create_context_provider(self, ide_tools=None, **kwargs):
        """
        Create YOUR_IDE context provider.
        
        Args:
            ide_tools: YOUR_IDE tools interface (required)
            **kwargs: Additional arguments
        
        Returns:
            YourIDEContextProvider instance
        
        Raises:
            ValueError: If ide_tools not provided
        """
        if ide_tools is None:
            raise ValueError("ide_tools required for YOUR_IDE plugin")
        return YourIDEContextProvider(ide_tools)
    
    def create_filesystem_adapter(self, ide_tools=None, **kwargs):
        """
        Create YOUR_IDE filesystem adapter.
        
        Args:
            ide_tools: YOUR_IDE tools interface (required)
            **kwargs: Additional arguments
        
        Returns:
            YourIDEFileSystemAdapter instance
        
        Raises:
            ValueError: If ide_tools not provided
        """
        if ide_tools is None:
            raise ValueError("ide_tools required for YOUR_IDE plugin")
        return YourIDEFileSystemAdapter(ide_tools)
    
    def create_template_engine(self, llm_client=None, **kwargs):
        """
        Create YOUR_IDE template engine.
        
        Args:
            llm_client: LLM client for code generation (required)
            **kwargs: Additional arguments
        
        Returns:
            YourIDETemplateEngine instance
        
        Raises:
            ValueError: If llm_client not provided
        """
        if llm_client is None:
            raise ValueError("llm_client required for YOUR_IDE plugin")
        return YourIDETemplateEngine(llm_client)
    
    def get_plugin_name(self) -> str:
        """Get plugin name."""
        return "your_ide"


# Register plugin
register_plugin("your_ide", YourIDEPluginFactory)
```

---

## Step 7: Package Initialization

### __init__.py

```python
"""YOUR_IDE plugin for subagents system."""

from .your_ide_context_provider import YourIDEContextProvider
from .your_ide_filesystem_adapter import YourIDEFileSystemAdapter
from .your_ide_template_engine import YourIDETemplateEngine
from .your_ide_factory import YourIDEPluginFactory
from .your_ide_config import (
    PLUGIN_NAME,
    PLUGIN_VERSION,
    PLUGIN_DESCRIPTION,
)

__version__ = PLUGIN_VERSION

__all__ = [
    "YourIDEContextProvider",
    "YourIDEFileSystemAdapter",
    "YourIDETemplateEngine",
    "YourIDEPluginFactory",
    "PLUGIN_NAME",
    "PLUGIN_VERSION",
    "PLUGIN_DESCRIPTION",
]
```

---

## Step 8: Tests

See `TESTING_GUIDE.md` for complete testing instructions.

### Basic Test Template

```python
# tests/test_your_ide_context_provider.py

import pytest
from unittest.mock import Mock, AsyncMock
from plugins.your_ide import YourIDEContextProvider


@pytest.fixture
def mock_ide_tools():
    """Mock YOUR_IDE tools for testing."""
    tools = Mock()
    tools.read_file = AsyncMock(return_value="mock content")
    tools.write_file = AsyncMock()
    tools.execute_command = AsyncMock(return_value="mock output")
    return tools


@pytest.mark.asyncio
async def test_load_context(mock_ide_tools):
    """Test context loading."""
    provider = YourIDEContextProvider(mock_ide_tools)
    context = await provider.load_context()
    
    assert "tech" in context
    assert "conventions" in context
    mock_ide_tools.read_file.assert_called()
```

---

## Step 9: Documentation

Create `USAGE.md` following the Kiro plugin example.

---

## Step 10: Examples

Create `examples/basic_usage.py`:

```python
"""Basic usage example for YOUR_IDE plugin."""

import asyncio
from plugins.your_ide import (
    YourIDEContextProvider,
    YourIDEFileSystemAdapter,
    YourIDETemplateEngine
)


async def main():
    """Demonstrate basic plugin usage."""
    # Mock tools for example
    class MockIDETools:
        async def read_file(self, path, explanation=None):
            return f"Content of {path}"
        
        async def write_file(self, path, content):
            print(f"Writing to {path}: {content[:50]}...")
    
    tools = MockIDETools()
    
    # Create adapters
    context = YourIDEContextProvider(tools)
    filesystem = YourIDEFileSystemAdapter(tools)
    
    # Load context
    project_context = await context.load_context()
    print("Context loaded:", list(project_context.keys()))
    
    # Get validation rules
    rules = context.get_validation_rules()
    print("Validation rules:", list(rules.keys()))


if __name__ == "__main__":
    asyncio.run(main())
```

---

## Checklist

- [ ] Plugin structure created
- [ ] Configuration defined
- [ ] Context provider implemented
- [ ] Filesystem adapter implemented
- [ ] Template engine implemented
- [ ] Plugin factory created
- [ ] Package initialization complete
- [ ] Tests written (unit + integration)
- [ ] Documentation created
- [ ] Examples provided
- [ ] Interface compliance verified
- [ ] Plugin registered

---

## Next Steps

1. **Test with real IDE tools**
2. **Add retry logic and performance monitoring**
3. **Create comprehensive documentation**
4. **Submit for review**
5. **Register plugin in factory**

---

## Resources

- **Kiro Plugin:** Reference implementation in `plugins/kiro/`
- **Interfaces:** `core/interfaces/`
- **Testing Guide:** `TESTING_GUIDE.md`
- **Development Workflow:** `DEVELOPMENT_WORKFLOW.md`

---

**Version:** 1.0  
**Last Updated:** January 29, 2026  
**Use this template to create new IDE plugins!**
