# Plugin Development Guide

## Overview

This guide explains how to create new plugins for the Parallel Subagents system. The system uses a Factory Pattern to support multiple environments (plugins) dynamically.

## Architecture

The system consists of:
1. **Core Engine:** Generic agents and coordination logic (agnostic).
2. **Factory Layer:** `PluginFactory` interface and registry.
3. **Plugins:** Concrete implementations of adapters (`ContextProvider`, `FileSystemAdapter`, `TemplateEngine`).

## Plugin Structure

A typical plugin structure:

```
plugins/your_plugin/
├── __init__.py              # Registers the plugin
├── your_context_provider.py # Implements ContextProvider
├── your_filesystem_adapter.py # Implements FileSystemAdapter
├── your_template_engine.py  # Implements TemplateEngine
├── your_factory.py          # Implements PluginFactory
└── tests/                   # Plugin-specific tests
```

## Implementation Steps

### 1. Implement Adapters

You must implement three core interfaces defined in `core.interfaces`:

*   **`ContextProvider`**: Loads project context (tech stack, conventions) and validation rules.
*   **`FileSystemAdapter`**: Handles file I/O and command execution.
*   **`TemplateEngine`**: Generates code and documentation (usually via LLM).

### 2. Implement Factory

Create a factory class inheriting from `factory.plugin_factory.PluginFactory`.

```python
from factory.plugin_factory import PluginFactory
from .your_adapters import YourContextProvider, YourFileSystemAdapter, YourTemplateEngine

class YourPluginFactory(PluginFactory):
    def create_context_provider(self, **kwargs):
        return YourContextProvider(**kwargs)
    
    def create_filesystem_adapter(self, **kwargs):
        return YourFileSystemAdapter(**kwargs)
    
    def create_template_engine(self, **kwargs):
        return YourTemplateEngine(**kwargs)
    
    def get_plugin_name(self):
        return "your_plugin"
```

### 3. Register Plugin

In your plugin's `__init__.py`, register the factory:

```python
from factory.plugin_factory import register_plugin
from .your_factory import YourPluginFactory

register_plugin("your_plugin", YourPluginFactory)
```

## Testing

1.  **Unit Tests:** Test each adapter in isolation.
2.  **Integration Tests:** Verify your factory creates correct instances.
3.  **End-to-End:** Test an agent using your plugin (see `tests/test_e2e_integration.py`).

## Example

See `plugins/kiro/` for a complete reference implementation integrating with the Kiro IDE environment.
