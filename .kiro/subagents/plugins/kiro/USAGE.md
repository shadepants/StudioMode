# Kiro Plugin Usage Guide

**Version:** 1.0  
**Date:** January 29, 2026  
**Status:** Production Ready

---

## Table of Contents

1. [Installation](#installation)
2. [Quick Start](#quick-start)
3. [Basic Usage](#basic-usage)
4. [Advanced Usage](#advanced-usage)
5. [Configuration](#configuration)
6. [Performance Monitoring](#performance-monitoring)
7. [Error Handling](#error-handling)
8. [Troubleshooting](#troubleshooting)
9. [Best Practices](#best-practices)

---

## Installation

The Kiro plugin is part of the subagents package and requires no separate installation.

### Prerequisites

- Python 3.10+
- Kiro IDE environment
- LLM client (for code generation)

### Verify Installation

```bash
# Navigate to subagents directory
cd .kiro/subagents

# Run tests to verify installation
pytest plugins/kiro/tests/ -v
```

---

## Quick Start

### 1. Import the Plugin

```python
from plugins.kiro import (
    KiroContextProvider,
    KiroFileSystemAdapter,
    KiroTemplateEngine
)
```

### 2. Create Adapters

```python
# Initialize with Kiro tools
context_provider = KiroContextProvider(kiro_tools)
filesystem = KiroFileSystemAdapter(kiro_tools)
template_engine = KiroTemplateEngine(llm_client)
```

### 3. Use with Agents

```python
from agents import ImplementationAgent

agent = ImplementationAgent(
    subagent_id="impl-1",
    coordinator=coordinator,
    conflict_resolver=resolver,
    context_provider=context_provider,
    filesystem=filesystem,
    template_engine=template_engine
)

# Initialize and execute
await agent.initialize()
result = await agent.execute_task(task)
```

---

## Basic Usage

### Context Provider

The context provider loads project-specific context from steering files.

```python
from plugins.kiro import KiroContextProvider

# Create provider
provider = KiroContextProvider(kiro_tools)

# Load context
context = await provider.load_context()

# Access context
tech_stack = context.get('tech', '')
conventions = context.get('conventions', '')
structure = context.get('structure', '')
product = context.get('product', '')

# Get validation rules
rules = provider.get_validation_rules()
required_imports = rules.get('required_imports', [])
async_required = rules.get('async_required', False)

# Get template configuration
config = provider.get_template_config()
test_framework = config.get('test_framework', 'pytest')
doc_style = config.get('doc_style', 'google')
```

---

### Filesystem Adapter

The filesystem adapter provides file operations using Kiro tools.

```python
from plugins.kiro import KiroFileSystemAdapter

# Create adapter
adapter = KiroFileSystemAdapter(kiro_tools)

# Write file
await adapter.write_file("new_service.py", code_content)

# Read file
content = await adapter.read_file("existing_file.py")

# Modify file
await adapter.modify_file(
    "service.py",
    old_content="def old():",
    new_content="async def new():"
)

# Execute command
output = await adapter.execute_command(
    "pytest tests/ -v",
    cwd=".",
    timeout=60.0
)

# Check file existence
exists = await adapter.file_exists("config.py")

# List files
py_files = await adapter.list_files("src/", pattern="*.py")

# Create directory
await adapter.create_directory("src/utils/helpers", parents=True)
```

---

### Template Engine

The template engine generates code using an LLM.

```python
from plugins.kiro import KiroTemplateEngine

# Create engine
engine = KiroTemplateEngine(llm_client)

# Generate service
service_code = await engine.generate_service(
    description="Create authentication service with login/logout",
    context={
        "tech": "FastAPI, AsyncMemoryClient",
        "conventions": "Async/await, BaseAgentService inheritance"
    }
)

# Generate function
function_code = await engine.generate_function(
    description="Parse JSON configuration file",
    context={"conventions": "Use pathlib, async I/O"},
    function_type="async"
)

# Generate test
test_code = await engine.generate_test(
    code=service_code,
    context={"test_framework": "pytest"},
    test_type="unit"
)

# Generate documentation
docs = await engine.generate_documentation(
    code=function_code,
    context={"doc_style": "google"},
    doc_type="docstring"
)

# Validate code
is_valid, errors = await engine.validate_generated_code(
    code=service_code,
    validation_rules={
        "required_imports": ["from .core.config.settings import"],
        "async_required": True
    }
)
```

---

## Advanced Usage

### Using Retry Logic

```python
from plugins.kiro.utils import retry_async, with_retry, FILE_RETRY

# Simple retry
result = await retry_async(
    flaky_operation,
    max_attempts=3,
    delay=1.0,
    backoff=2.0
)

# With decorator
@with_retry(max_attempts=5, delay=2.0)
async def fetch_data():
    return await api_call()

# With predefined configuration
result = await FILE_RETRY.retry(file_operation)

# Custom configuration
from plugins.kiro.utils import RetryConfig

custom_retry = RetryConfig(
    max_attempts=5,
    initial_delay=0.5,
    backoff_factor=2.0,
    max_delay=10.0,
    exceptions=(IOError, TimeoutError)
)

result = await custom_retry.retry(operation)
```

---

### Performance Monitoring

```python
from plugins.kiro.utils import PerformanceMonitor, measure_time

# Create monitor
monitor = PerformanceMonitor()

# Measure operation
async with monitor.measure("load_context"):
    context = await provider.load_context()

# Get statistics
stats = monitor.get_stats("load_context")
print(f"Count: {stats['count']}")
print(f"Average: {stats['avg']:.3f}s")
print(f"Min: {stats['min']:.3f}s")
print(f"Max: {stats['max']:.3f}s")

# Print summary
monitor.print_summary()

# Simple measurement
async with measure_time("operation_name"):
    await do_work()

# With metadata
async with measure_time("operation", metadata={"key": "value"}):
    await do_work()
```

---

### Performance Thresholds

```python
from plugins.kiro.utils import PerformanceThresholds, DEFAULT_THRESHOLDS

# Create thresholds
thresholds = PerformanceThresholds()
thresholds.set("load_context", warning=1.0, error=5.0)

# Check threshold
status = thresholds.check("load_context", duration)
# Returns: "ok", "warning", or "error"

# Log if exceeded
thresholds.log_if_exceeded("load_context", duration)

# Use default thresholds
status = DEFAULT_THRESHOLDS.check("load_context", duration)
```

---

### Combining Retry and Monitoring

```python
from plugins.kiro.utils import FILE_RETRY, PerformanceMonitor

monitor = PerformanceMonitor()

async def write_file_with_monitoring(path: str, content: str):
    """Write file with retry and monitoring."""
    async def operation():
        async with monitor.measure("write_file", {"path": path}):
            await adapter.write_file(path, content)
    
    return await FILE_RETRY.retry(operation)

# Use it
await write_file_with_monitoring("test.py", "print('hello')")

# Check performance
stats = monitor.get_stats("write_file")
print(f"Average write time: {stats['avg']:.3f}s")
```

---

## Configuration

### Steering Files

The Kiro plugin loads context from steering files in `.kiro/steering/`:

- `tech.md` - Technology stack and tools
- `structure.md` - Project structure and organization
- `Python-Conventions.md` - Python coding conventions
- `product.md` - Product requirements and domain knowledge

**Customizing Context:**

Edit the steering files to customize the context provided to agents:

```markdown
# .kiro/steering/tech.md

# Technology Stack

- Python 3.10+
- FastAPI for REST APIs
- LangGraph for state machines
- LiteLLM for multi-model LLM support
- pytest for testing
```

---

### Validation Rules

Customize validation rules in `kiro_config.py`:

```python
VALIDATION_RULES = {
    "required_imports": [
        "from .core.config.settings import",
        "from .core.services.base_service import BaseAgentService"
    ],
    "forbidden_imports": [
        "import os.environ"  # Use config instead
    ],
    "required_base_class": "BaseAgentService",
    "async_required": True,
    "memory_client_pattern": "AsyncMemoryClient",
    "config_import_pattern": "from .core.config.settings"
}
```

---

### Template Configuration

Customize template settings in `kiro_config.py`:

```python
TEMPLATE_CONFIG = {
    "service_template": "studio_mode",
    "function_template": "async_first",
    "test_framework": "pytest",
    "test_style": "property_based",
    "doc_style": "google",
    "import_style": "absolute_from_core"
}
```

---

### LLM Configuration

Configure LLM client for code generation:

```python
from litellm import LiteLLM

# OpenAI
llm_client = LiteLLM(model="gpt-4")

# Anthropic
llm_client = LiteLLM(model="claude-3-opus-20240229")

# Gemini
llm_client = LiteLLM(model="gemini-pro")

# Ollama (local)
llm_client = LiteLLM(model="ollama/codellama")

# Create template engine
engine = KiroTemplateEngine(llm_client)
```

---

## Performance Monitoring

### Monitoring Operations

```python
from plugins.kiro.utils import get_global_monitor

# Get global monitor
monitor = get_global_monitor()

# Measure operations
async with monitor.measure("load_context"):
    context = await provider.load_context()

async with monitor.measure("generate_code"):
    code = await engine.generate_service(description, context)

async with monitor.measure("write_file"):
    await adapter.write_file("service.py", code)

# Print summary
monitor.print_summary()
```

**Output:**
```
======================================================================
PERFORMANCE SUMMARY
======================================================================

load_context:
  Count:   5
  Total:   2.345s
  Average: 0.469s
  Min:     0.234s
  Max:     0.789s

generate_code:
  Count:   3
  Total:   45.678s
  Average: 15.226s
  Min:     12.345s
  Max:     18.901s

write_file:
  Count:   10
  Total:   0.567s
  Average: 0.057s
  Min:     0.023s
  Max:     0.123s

======================================================================
```

---

### Setting Performance Expectations

```python
from plugins.kiro.utils import PerformanceThresholds

thresholds = PerformanceThresholds()

# Set expectations
thresholds.set("load_context", warning=1.0, error=5.0)
thresholds.set("generate_code", warning=30.0, error=120.0)
thresholds.set("write_file", warning=0.5, error=2.0)

# Check after operation
duration = 2.5
status = thresholds.check("load_context", duration)

if status == "warning":
    print("⚠️ Operation slower than expected")
elif status == "error":
    print("❌ Operation critically slow")
else:
    print("✅ Operation within expected time")
```

---

## Error Handling

### Handling Transient Failures

```python
from plugins.kiro.utils import retry_async, FILE_RETRY

# Automatic retry for file operations
try:
    await FILE_RETRY.retry(lambda: adapter.write_file(path, content))
except IOError as e:
    print(f"File operation failed after retries: {e}")

# Custom retry configuration
from plugins.kiro.utils import RetryConfig

retry_config = RetryConfig(
    max_attempts=5,
    initial_delay=1.0,
    backoff_factor=2.0,
    exceptions=(IOError, TimeoutError)
)

try:
    await retry_config.retry(operation)
except Exception as e:
    print(f"Operation failed: {e}")
```

---

### Handling Validation Errors

```python
# Validate generated code
is_valid, errors = await engine.validate_generated_code(code, rules)

if not is_valid:
    print("❌ Code validation failed:")
    for error in errors:
        print(f"  - {error}")
    
    # Regenerate or fix code
    code = await engine.generate_service(description, context)
    is_valid, errors = await engine.validate_generated_code(code, rules)
```

---

### Handling LLM Errors

```python
from plugins.kiro.utils import LLM_RETRY

# Retry LLM operations
try:
    code = await LLM_RETRY.retry(
        lambda: engine.generate_service(description, context)
    )
except TimeoutError:
    print("❌ LLM request timed out")
except RuntimeError as e:
    print(f"❌ LLM generation failed: {e}")
```

---

## Troubleshooting

### Common Issues

#### Issue: "Module not found" errors

**Solution:**
```python
# Add parent directory to path
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..')))

# Then import
from plugins.kiro import KiroContextProvider
```

---

#### Issue: Steering files not found

**Solution:**
```python
# Check steering file paths
from plugins.kiro.kiro_config import STEERING_FILES

for key, path in STEERING_FILES.items():
    if not os.path.exists(path):
        print(f"Missing: {path}")

# Verify Kiro tools are working
content = await kiro_tools.readFile(
    path=".kiro/steering/tech.md",
    explanation="Testing file read"
)
```

---

#### Issue: LLM client not configured

**Solution:**
```python
# Ensure LLM client is properly initialized
from litellm import LiteLLM

# Set API key
import os
os.environ["OPENAI_API_KEY"] = "your-api-key"

# Create client
llm_client = LiteLLM(model="gpt-4")

# Test client
response = await llm_client.generate("Test prompt")
```

---

#### Issue: Slow performance

**Solution:**
```python
# Use performance monitoring to identify bottlenecks
from plugins.kiro.utils import get_global_monitor

monitor = get_global_monitor()

# Measure all operations
async with monitor.measure("operation"):
    await do_work()

# Print summary to identify slow operations
monitor.print_summary()

# Optimize slow operations:
# - Add caching
# - Use retry with shorter timeouts
# - Parallelize independent operations
```

---

## Best Practices

### 1. Always Use Retry Logic

```python
# Good: Automatic retry for transient failures
from plugins.kiro.utils import FILE_RETRY

await FILE_RETRY.retry(lambda: adapter.write_file(path, content))

# Bad: No retry, fails on transient errors
await adapter.write_file(path, content)
```

---

### 2. Monitor Performance

```python
# Good: Track performance
from plugins.kiro.utils import get_global_monitor

monitor = get_global_monitor()
async with monitor.measure("operation"):
    await do_work()

# Bad: No visibility into performance
await do_work()
```

---

### 3. Validate Generated Code

```python
# Good: Always validate
code = await engine.generate_service(description, context)
is_valid, errors = await engine.validate_generated_code(code, rules)

if not is_valid:
    # Handle validation errors
    pass

# Bad: Use code without validation
code = await engine.generate_service(description, context)
await adapter.write_file("service.py", code)  # Might be invalid!
```

---

### 4. Use Context Managers

```python
# Good: Automatic cleanup
async with monitor.measure("operation"):
    await do_work()

# Bad: Manual timing
start = time.time()
await do_work()
duration = time.time() - start
```

---

### 5. Handle Errors Gracefully

```python
# Good: Comprehensive error handling
try:
    await FILE_RETRY.retry(operation)
except IOError as e:
    logger.error(f"File operation failed: {e}")
    # Fallback or cleanup
except Exception as e:
    logger.exception(f"Unexpected error: {e}")
    # Report error

# Bad: No error handling
await operation()  # Might crash!
```

---

## Examples

See `plugins/kiro/examples/` for complete working examples:

- `basic_usage.py` - Basic adapter usage
- `advanced_usage.py` - Advanced patterns with retry and monitoring
- `error_handling.py` - Comprehensive error handling
- `performance_monitoring.py` - Performance tracking and optimization

---

## Support

### Documentation
- **Interface Guide:** `core/interfaces/README.md`
- **Phase 2 Spec:** `PHASE_2_SPEC.md`
- **Integration Issues:** `INTEGRATION_ISSUES.md`

### Testing
```bash
# Run all tests
pytest plugins/kiro/tests/ -v

# Run specific test file
pytest plugins/kiro/tests/test_kiro_context_provider.py -v

# Run with coverage
pytest plugins/kiro/tests/ --cov=plugins/kiro
```

### Getting Help
- GitHub Issues with `kiro-plugin` label
- Check `INTEGRATION_ISSUES.md` for known issues
- Review test files for usage examples

---

**Version:** 1.0  
**Last Updated:** January 29, 2026  
**Status:** Production Ready
