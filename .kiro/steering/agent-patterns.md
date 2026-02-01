---
inclusion: fileMatch
fileMatchPattern: ['**/.core/services/*.py', '**/.core/lib/*.py', '**/.core/spokes/*.py']
---

# Agent Development Patterns

## Agent Service Architecture

### Base Service Pattern
- All agent services MUST inherit from `BaseAgentService` in `.core/services/base_service.py`
- Implement required abstract methods: `process_task()`, `health_check()`
- Use FastAPI for REST endpoints with standard routes: `/health`, `/process`, `/status`
- Run each service on its designated port (Engineer: 8001, Critic: 8002, Scout: 8003)

### Service Initialization
```python
class MyAgentService(BaseAgentService):
    def __init__(self):
        super().__init__(agent_id="my-agent", port=8004)
        self.memory_client = AsyncMemoryClient()
        # Initialize resources with lazy loading
```

## State-Driven Communication

### Memory Server as Single Source of Truth
- ALL inter-agent communication flows through Memory Server (port 8000)
- Never implement direct agent-to-agent communication
- Use `AsyncMemoryClient` from `.core/lib/memory_client.py` for all state operations
- Poll for tasks using `get_next_task(agent_type)` endpoint
- Update task status through `update_task_status(task_id, status, result)`

### Task Lifecycle
1. **Claim**: Agent polls and claims task atomically
2. **Process**: Execute task logic with timeout enforcement
3. **Report**: Update task with result or error
4. **Release**: Ensure task is released on failure for retry

```python
async def process_task(self, task: Task) -> TaskResult:
    try:
        # Claim task
        await self.memory_client.update_task_status(
            task.id, TaskStatus.IN_PROGRESS
        )
        
        # Process with timeout
        result = await asyncio.wait_for(
            self._execute_task(task),
            timeout=task.timeout or 120
        )
        
        # Report success
        await self.memory_client.update_task_status(
            task.id, TaskStatus.COMPLETED, result
        )
        return result
        
    except asyncio.TimeoutError:
        await self.memory_client.update_task_status(
            task.id, TaskStatus.FAILED, "Task timeout"
        )
        raise
    except Exception as e:
        await self.memory_client.update_task_status(
            task.id, TaskStatus.FAILED, str(e)
        )
        raise
```

## Structured Logging

### Required Context
- Always include `agent_id` in log context
- Use `task_id` when processing tasks
- Include `correlation_id` for request tracing
- Log to both file (`logs/{agent}.log`) and stderr

### Log Levels
- **DEBUG**: Internal state changes, polling activity
- **INFO**: Task start/completion, service lifecycle
- **WARNING**: Retries, degraded performance, rate limiting
- **ERROR**: Task failures, service errors, unhandled exceptions

```python
import logging

logger = logging.getLogger(__name__)
logger.info(
    "Task completed",
    extra={
        "agent_id": self.agent_id,
        "task_id": task.id,
        "duration_ms": duration,
        "result_size": len(result)
    }
)
```

## Memory System Integration

### Health Checks
- Check Memory Server health before EVERY operation
- Implement circuit breaker pattern (3 failures = open circuit for 30s)
- Degrade gracefully: cache last known state, queue operations for retry

```python
async def ensure_memory_available(self):
    if not await self.memory_client.health_check():
        if self.circuit_breaker.is_open():
            raise ServiceUnavailableError("Memory Server unavailable")
        self.circuit_breaker.record_failure()
        raise MemoryServerError("Health check failed")
    self.circuit_breaker.record_success()
```

### Vector Store Usage
- Use vector store for semantic search (embeddings via `sentence-transformers`)
- Store task context, code snippets, research findings
- Query with similarity threshold >= 0.7 for relevance
- Limit results to top 5 for performance

### Structured Storage
- Use SQLite (`tasks.db`) for task queue and state
- Use LanceDB for vector embeddings and semantic memory
- Never bypass Memory Server to access databases directly

## Error Recovery & Resilience

### Retry Strategy
- Implement exponential backoff: 1s, 2s, 4s, 8s, 16s (max 5 retries)
- Retry on transient errors: network timeouts, 503 responses, connection refused
- Do NOT retry on: 400 Bad Request, 401 Unauthorized, task validation errors
- Log each retry attempt with attempt number and delay

```python
async def retry_with_backoff(self, func, max_retries=5):
    for attempt in range(max_retries):
        try:
            return await func()
        except TransientError as e:
            if attempt == max_retries - 1:
                raise
            delay = 2 ** attempt
            logger.warning(f"Retry {attempt+1}/{max_retries} after {delay}s: {e}")
            await asyncio.sleep(delay)
```

### Circuit Breaker Pattern
- Open circuit after 3 consecutive failures
- Half-open after 30 seconds to test recovery
- Close circuit after 2 successful requests
- Apply to: Memory Server calls, LLM API calls, external services

### Graceful Degradation
- Cache last successful state for 5 minutes
- Queue failed operations for retry when service recovers
- Return partial results when possible
- Never crash the service on external dependency failure

## Governor Integration

### Rate Limiting
- Respect governor limits from `.core/config/settings.py`:
  - `GOVERNOR_LLM_RATE`: Max LLM calls per minute (default: 30)
  - `GOVERNOR_FILE_RATE`: Max file operations per minute (default: 60)
- Use `Governor` class from `.core/lib/governor.py` for enforcement
- Implement token bucket algorithm for smooth rate limiting

### Safety Controls
- Check escalation threshold before expensive operations
- Validate task parameters before execution
- Enforce timeout limits (default: 120s per task)
- Monitor resource usage (CPU, memory, disk I/O)

```python
from .core.lib.governor import Governor

governor = Governor()

async def call_llm(self, prompt: str):
    await governor.check_llm_rate()  # Blocks if rate exceeded
    return await self.llm_client.generate(prompt)
```

## Autonomous Agent Pattern

### Polling Loop
- Poll Memory Server every 5-10 seconds for new tasks
- Use `agent_type` filter to get relevant tasks only
- Implement jitter (±2s) to prevent thundering herd
- Exit gracefully on shutdown signal (SIGTERM, SIGINT)

```python
async def run_polling_loop(self):
    while not self.shutdown_event.is_set():
        try:
            task = await self.memory_client.get_next_task(self.agent_type)
            if task:
                await self.process_task(task)
            else:
                await asyncio.sleep(5 + random.uniform(-2, 2))
        except Exception as e:
            logger.error(f"Polling loop error: {e}")
            await asyncio.sleep(10)
```

### Task Execution
- Validate task schema before processing
- Set task status to IN_PROGRESS immediately
- Execute with timeout enforcement
- Store intermediate results for long-running tasks
- Clean up resources in finally block

## LLM Integration

### Model Selection
- Use `LiteLLM` for multi-provider support (Groq, Gemini, Ollama, OpenAI)
- Default model: `gpt-4o-mini` (configurable via `LLM_MODEL` env var)
- Implement fallback chain: primary → secondary → local model

### Prompt Engineering
- Use system prompts from `.core/agents/{agent_type}.md` persona files
- Include task context, constraints, and expected output format
- Limit prompt size to 4000 tokens for performance
- Cache system prompts to reduce token usage

### Response Handling
- Parse structured outputs (JSON, code blocks) with error handling
- Validate LLM responses against expected schema
- Retry on malformed responses (max 2 retries)
- Log token usage for cost tracking

## Testing Patterns

### Unit Tests
- Mock Memory Server with `AsyncMock` from `unittest.mock`
- Test error paths: timeouts, service unavailable, invalid responses
- Verify retry logic with controlled failures
- Test circuit breaker state transitions

### Integration Tests
- Use `pytest` fixtures for service lifecycle
- Test full task execution flow end-to-end
- Verify state transitions in Memory Server
- Test concurrent task processing

## Performance Optimization

### Connection Pooling
- Reuse HTTP connections with `httpx.AsyncClient` session
- Set connection pool limits: max 10 connections per service
- Configure timeouts: connect=5s, read=30s, pool=10s

### Caching
- Cache LLM responses for identical prompts (TTL: 1 hour)
- Cache vector search results (TTL: 5 minutes)
- Cache service health status (TTL: 10 seconds)
- Use LRU cache with max 100 entries

### Resource Management
- Use `async with` for automatic cleanup
- Close database connections in finally blocks
- Implement connection pooling for database access
- Monitor memory usage and implement backpressure when > 80%
