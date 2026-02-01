inclusion: fileMatch
fileMatchPattern: "**/*.py"
---

# Python Code Conventions for Studio Mode

## Type Hints & Type Safety

**Always use type hints** for function signatures:
```python
from typing import Optional, Dict, List, Any
from .core.models import Task, TaskStatus

async def process_task(task: Task, timeout: int = 120) -> Dict[str, Any]:
    """Process a task and return results."""
    pass
```

**Key Rules:**
- Use built-in generics (`list`, `dict`, `tuple`) over `typing` equivalents (Python 3.9+)
- Use `Optional[T]` for nullable types, not `T | None` syntax
- Define `TypeAlias` for complex repeated types
- Import from `typing` at module level, not inline

## Async/Await Patterns

**All I/O operations must be async** - this is a multi-agent system with concurrent operations:

```python
import asyncio
import httpx

async def fetch_from_memory_server(task_id: str) -> Optional[Task]:
    """Fetch task from Memory Server with timeout."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            response = await client.get(f"{MEMORY_SERVER_URL}/tasks/{task_id}")
            response.raise_for_status()
            return Task(**response.json())
        except httpx.TimeoutException:
            logger.error(f"Timeout fetching task {task_id}")
            return None
```

**Required Patterns:**
- Use `async with` for resource cleanup (HTTP clients, file handles, DB connections)
- Set explicit timeouts on all external calls (default: 10s for API, 120s for LLM)
- Use `asyncio.gather()` for concurrent operations, handle exceptions with `return_exceptions=True`
- Implement retry logic with exponential backoff for transient failures
- Never use `time.sleep()` - use `asyncio.sleep()` instead

## Service Architecture

**All agent services inherit from `BaseAgentService`** (`.core/services/base_service.py`):

```python
from .core.services.base_service import BaseAgentService
from .core.config.settings import ENGINEER_PORT

class EngineerService(BaseAgentService):
    def __init__(self):
        super().__init__(
            agent_id="engineer",
            port=ENGINEER_PORT,
            capabilities=["code_generation", "implementation"]
        )
    
    async def process_task(self, task: Task) -> TaskResult:
        """Implement agent-specific task processing."""
        pass
```

**Service Requirements:**
- Implement `/health` endpoint (returns 200 if service is running)
- Implement `/ready` endpoint (returns 200 if service can accept work)
- Register with Memory Server on startup via `/agents/register`
- Poll Memory Server for tasks - never wait for push notifications
- Use structured logging with agent context: `logger.info("message", extra={"agent_id": self.agent_id})`

## Memory Server Integration

**All coordination flows through Memory Server** - never communicate agent-to-agent:

```python
from .core.lib.memory_client import AsyncMemoryClient

async def claim_and_process():
    """Standard agent polling pattern."""
    async with AsyncMemoryClient() as client:
        # Claim task atomically
        task = await client.claim_task(
            agent_id="engineer",
            task_type="code_generation"
        )
        
        if not task:
            return  # No work available
        
        try:
            # Process task
            result = await process_task(task)
            
            # Submit result
            await client.complete_task(
                task_id=task.id,
                result=result,
                agent_id="engineer"
            )
        except Exception as e:
            # Report failure
            await client.fail_task(
                task_id=task.id,
                error=str(e),
                agent_id="engineer"
            )
```

**Integration Rules:**
- Use `AsyncMemoryClient` from `.core/lib/memory_client.py`
- Always claim tasks before processing (prevents race conditions)
- Report task status updates (in_progress, completed, failed)
- Store results in vector memory for semantic search
- Query vector memory for context before generating responses

## Error Handling & Logging

**Comprehensive error handling is critical** for autonomous operation:

```python
import logging
from .core.lib.governor import Governor

logger = logging.getLogger(__name__)
governor = Governor()

async def safe_llm_call(prompt: str) -> Optional[str]:
    """Make LLM call with governor enforcement and error handling."""
    try:
        # Check rate limits
        if not await governor.check_llm_rate():
            logger.warning("LLM rate limit exceeded, backing off")
            await asyncio.sleep(5)
            return None
        
        # Make call with timeout
        response = await llm_client.generate(
            prompt=prompt,
            timeout=120.0
        )
        
        # Log usage
        await governor.log_llm_call(
            agent_id="engineer",
            tokens=response.usage.total_tokens
        )
        
        return response.text
        
    except asyncio.TimeoutError:
        logger.error("LLM call timed out", extra={"prompt_length": len(prompt)})
        return None
    except Exception as e:
        logger.exception("LLM call failed", extra={"error": str(e)})
        return None
```

**Error Handling Rules:**
- Use `logger.exception()` for unexpected errors (includes stack trace)
- Use `logger.error()` for expected errors (no stack trace)
- Include context in log extras: `extra={"task_id": task.id, "agent_id": "engineer"}`
- Never let exceptions crash the service - catch at top level
- Implement circuit breakers for external dependencies

## Configuration Management

**Never hardcode configuration** - import from `.core/config/settings.py`:

```python
from .core.config.settings import (
    MEMORY_SERVER_URL,
    LLM_MODEL,
    AGENT_TIMEOUT,
    GOVERNOR_LLM_RATE
)

# Good
async def make_request():
    async with httpx.AsyncClient(timeout=AGENT_TIMEOUT) as client:
        response = await client.get(MEMORY_SERVER_URL)

# Bad - don't do this
async def make_request():
    async with httpx.AsyncClient(timeout=120) as client:
        response = await client.get("http://localhost:8000")
```

## Import Conventions

**Use absolute imports from `.core`**:

```python
# Preferred - absolute imports
from .core.config.settings import MEMORY_SERVER_URL
from .core.lib.memory_client import AsyncMemoryClient
from .core.models import Task, TaskStatus
from .core.services.base_service import BaseAgentService

# Acceptable - relative imports within .core
from ..config.settings import MEMORY_SERVER_URL
from ..lib.memory_client import AsyncMemoryClient

# Avoid - mixing styles or using sys.path manipulation
```

## Performance Considerations

**Optimize for autonomous operation**:

- **Connection Pooling**: Reuse HTTP clients and DB connections
  ```python
  # Good - reuse client
  self.http_client = httpx.AsyncClient(timeout=10.0)
  
  # Bad - create new client per request
  async with httpx.AsyncClient() as client:
      await client.get(url)
  ```

- **Caching**: Cache frequently accessed data with TTL
  ```python
  from functools import lru_cache
  
  @lru_cache(maxsize=128)
  def get_agent_capabilities(agent_id: str) -> List[str]:
      """Cache agent capabilities."""
      pass
  ```

- **Lazy Loading**: Defer expensive operations until needed
  ```python
  class EngineerService:
      def __init__(self):
          self._llm_client = None  # Lazy load
      
      @property
      async def llm_client(self):
          if self._llm_client is None:
              self._llm_client = await create_llm_client()
          return self._llm_client
  ```

- **Generators**: Use for large data processing
  ```python
  async def process_tasks_batch(tasks: List[Task]):
      """Process tasks in batches to avoid memory issues."""
      for batch in chunks(tasks, size=10):
          results = await asyncio.gather(*[process_task(t) for t in batch])
          yield results
  ```

## Testing Patterns

**Write testable code with dependency injection**:

```python
class EngineerService:
    def __init__(
        self,
        memory_client: Optional[AsyncMemoryClient] = None,
        llm_client: Optional[Any] = None
    ):
        """Allow injection for testing."""
        self.memory_client = memory_client or AsyncMemoryClient()
        self.llm_client = llm_client or create_default_llm_client()

# In tests
async def test_engineer_service():
    mock_memory = MockMemoryClient()
    mock_llm = MockLLMClient()
    
    service = EngineerService(
        memory_client=mock_memory,
        llm_client=mock_llm
    )
    
    result = await service.process_task(test_task)
    assert result.status == "completed"
```

## Common Anti-Patterns to Avoid

❌ **Don't bypass Memory Server**
```python
# Bad - direct agent-to-agent communication
await critic_service.review_code(code)

# Good - route through Memory Server
await memory_client.create_task(
    task_type="code_review",
    payload={"code": code}
)
```

❌ **Don't use blocking operations**
```python
# Bad - blocks event loop
time.sleep(5)
response = requests.get(url)

# Good - async operations
await asyncio.sleep(5)
async with httpx.AsyncClient() as client:
    response = await client.get(url)
```

❌ **Don't ignore rate limits**
```python
# Bad - uncontrolled LLM calls
for task in tasks:
    await llm_client.generate(task.prompt)

# Good - respect governor limits
for task in tasks:
    if await governor.check_llm_rate():
        await llm_client.generate(task.prompt)
    else:
        await asyncio.sleep(1)
```

❌ **Don't mutate state without logging**
```python
# Bad - silent state change
task.status = TaskStatus.COMPLETED

# Good - logged state change
logger.info(f"Completing task {task.id}", extra={"agent_id": "engineer"})
task.status = TaskStatus.COMPLETED
await memory_client.update_task(task)
```