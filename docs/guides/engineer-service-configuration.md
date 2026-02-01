# Engineer Service Configuration Guide

## Overview

The Engineer Service supports Phase 3 features that can be independently enabled or disabled using feature flags. This allows for safe rollout and graceful degradation when needed.

## Feature Flags

All feature flags are configured via environment variables and default to safe/conservative settings.

### ENABLE_CONTEXT_GATHERING

**Default:** `true`

Controls whether the Engineer Service gathers context from vector memory and the codebase before generating code.

**When enabled:**
- Queries vector store for similar code patterns
- Retrieves related files mentioned in task description
- Analyzes existing code style and conventions
- Provides rich context to the LLM for better code generation

**When disabled:**
- Uses empty context for code generation
- Falls back to basic generation mode
- Faster but less context-aware code generation

**Environment variable:**
```bash
export ENABLE_CONTEXT_GATHERING=true   # Enable (default)
export ENABLE_CONTEXT_GATHERING=false  # Disable
```

**Use cases for disabling:**
- Debugging context gathering issues
- Reducing latency for simple tasks
- Testing basic generation without context

### ENABLE_REFINEMENT_LOOP

**Default:** `true`

Controls whether the Engineer Service uses the refinement loop to iteratively improve code based on Critic feedback.

**When enabled:**
- Submits generated code to Critic for review
- Parses Critic feedback and makes revisions
- Iterates up to MAX_REVISION_ITERATIONS times (default: 3)
- Escalates to user if unable to satisfy Critic

**When disabled:**
- Skips refinement loop entirely
- Returns initial generated code without Critic review
- Task status set to "review" for manual review

**Environment variable:**
```bash
export ENABLE_REFINEMENT_LOOP=true   # Enable (default)
export ENABLE_REFINEMENT_LOOP=false  # Disable
```

**Use cases for disabling:**
- Critic service unavailable
- Faster iteration during development
- Manual review preferred over automated refinement

### ENABLE_MULTI_FILE

**Default:** `false`

Controls whether the Engineer Service can generate multiple files in a single task.

**When enabled:**
- Supports generating up to MAX_FILES_PER_TASK files (default: 5)
- Maintains consistency across generated files
- Updates cross-file references and imports

**When disabled:**
- Only writes the first generated file
- Logs warning if multiple files were generated
- Safer for initial rollout

**Environment variable:**
```bash
export ENABLE_MULTI_FILE=true   # Enable
export ENABLE_MULTI_FILE=false  # Disable (default)
```

**Use cases for enabling:**
- Complex features requiring multiple files
- After validating single-file generation works well
- When confident in multi-file consistency

## Configuration Validation

The Engineer Service validates configuration on startup and logs warnings for potential issues:

### Warning: Both context gathering and refinement disabled
```
Both context gathering and refinement loop are disabled - service will use basic generation mode
```
This configuration is valid but results in minimal Phase 3 functionality.

### Warning: Multi-file without context gathering
```
Multi-file generation enabled without context gathering - may produce inconsistent results
```
Multi-file generation works best with context gathering enabled to maintain consistency.

### Error: Invalid MAX_REVISION_ITERATIONS
```
MAX_REVISION_ITERATIONS must be >= 1, got 0
```
The service will fail to start if MAX_REVISION_ITERATIONS is invalid.

## Metrics Collection

The Engineer Service collects metrics for all Phase 3 operations:

### Available Metrics

**context_gathering:**
- `count`: Total context gathering operations
- `avg_time_ms`: Average time in milliseconds
- `success_count`: Successful operations
- `failure_count`: Failed operations
- `success_rate`: Success rate (0.0 to 1.0)

**code_generation:**
- `count`: Total code generation operations
- `avg_time_ms`: Average time in milliseconds
- `success_count`: Successful generations
- `failure_count`: Failed generations
- `success_rate`: Success rate (0.0 to 1.0)

**refinement:**
- `count`: Total refinement operations
- `avg_time_ms`: Average time in milliseconds
- `success_count`: Successful refinements
- `failure_count`: Failed refinements
- `success_rate`: Success rate (0.0 to 1.0)

**refinement_iterations:**
- `total_tasks`: Total tasks that went through refinement
- `total_iterations`: Total refinement iterations across all tasks
- `avg_iterations`: Average iterations per task

**task_completion:**
- `count`: Total tasks processed
- `avg_time_ms`: Average total task time in milliseconds
- `success_count`: Successfully completed tasks
- `failure_count`: Failed tasks
- `success_rate`: Success rate (0.0 to 1.0)

### Accessing Metrics

Metrics can be accessed programmatically:

```python
from .core.services.engineer_service import EngineerService

service = EngineerService()
metrics = service.get_metrics()
print(metrics)
```

## Structured Logging

All Phase 3 operations emit structured logs with consistent fields:

### Log Fields

**Always included:**
- `agent_id`: Agent identifier (e.g., "engineer-1")
- `task_id`: Task identifier
- `timestamp`: ISO 8601 timestamp

**Operation-specific:**
- `operation_type`: Type of operation (context_gathering, code_generation, refinement)
- `duration_ms`: Operation duration in milliseconds
- `success`: Whether operation succeeded
- `similar_patterns_count`: Number of similar patterns found (context gathering)
- `related_files_count`: Number of related files retrieved (context gathering)
- `files_count`: Number of files generated (code generation)
- `iterations`: Number of refinement iterations
- `critic_approved`: Whether Critic approved the code
- `escalated`: Whether task was escalated to user

### Log Levels

- **DEBUG**: Internal state changes, detailed operation info
- **INFO**: Task start/completion, operation success
- **WARNING**: Feature disabled, fallback to degraded mode, escalations
- **ERROR**: Operation failures, task failures

### Example Log Output

```
INFO: Processing task: task-123 [agent_id=engineer-1, task_id=task-123, context_gathering_enabled=True, refinement_loop_enabled=True]
INFO: Gathering context for task [agent_id=engineer-1, task_id=task-123]
INFO: Context gathered successfully [agent_id=engineer-1, task_id=task-123, similar_patterns_count=3, related_files_count=2, total_tokens=1847, duration_ms=2341.23]
INFO: Generating initial code [agent_id=engineer-1, task_id=task-123]
INFO: Initial code generated successfully [agent_id=engineer-1, task_id=task-123, files_count=1, duration_ms=3421.45]
INFO: Starting refinement loop [agent_id=engineer-1, task_id=task-123]
INFO: Refinement completed [agent_id=engineer-1, task_id=task-123, iterations=1, critic_approved=True, escalated=False, duration_ms=5234.67]
INFO: Task completed with Critic approval [agent_id=engineer-1, task_id=task-123, total_duration_ms=11023.45]
```

## Rollout Strategy

### Phase 1: Initial Deployment (Current)
```bash
export ENABLE_CONTEXT_GATHERING=true
export ENABLE_REFINEMENT_LOOP=true
export ENABLE_MULTI_FILE=false
```
- Context gathering and refinement enabled
- Multi-file disabled for safety
- Monitor metrics and logs

### Phase 2: Enable Multi-File (After Validation)
```bash
export ENABLE_CONTEXT_GATHERING=true
export ENABLE_REFINEMENT_LOOP=true
export ENABLE_MULTI_FILE=true
```
- Enable multi-file generation
- Monitor for consistency issues
- Validate cross-file references

### Phase 3: Full Production (After Stabilization)
- All features enabled
- Remove feature flags in future version
- Metrics show stable performance

## Troubleshooting

### Context gathering is slow
- Check vector store performance
- Reduce CONTEXT_MAX_TOKENS (default: 2000)
- Reduce VECTOR_SEARCH_LIMIT (default: 5)
- Consider disabling temporarily: `ENABLE_CONTEXT_GATHERING=false`

### Refinement loop taking too long
- Check Critic service availability
- Reduce MAX_REVISION_ITERATIONS (default: 3)
- Consider disabling temporarily: `ENABLE_REFINEMENT_LOOP=false`

### Multi-file generation producing inconsistent code
- Ensure ENABLE_CONTEXT_GATHERING=true
- Check logs for cross-file reference issues
- Consider disabling: `ENABLE_MULTI_FILE=false`

### Service fails to start
- Check configuration validation errors in logs
- Verify all numeric settings are valid
- Ensure Memory Server is accessible

## Related Configuration

### Context Gathering Settings
```bash
CONTEXT_MAX_TOKENS=2000              # Max tokens for context
VECTOR_SIMILARITY_THRESHOLD=0.7      # Similarity threshold for vector search
VECTOR_SEARCH_LIMIT=5                # Max similar patterns to retrieve
MAX_RELATED_FILES=3                  # Max related files to include
```

### Refinement Settings
```bash
MAX_REVISION_ITERATIONS=3            # Max refinement iterations
REVISION_TIMEOUT=120                 # Timeout per revision (seconds)
```

### Multi-File Settings
```bash
MAX_FILES_PER_TASK=5                 # Max files per task
FILE_OPERATION_TIMEOUT=2             # Timeout per file write (seconds)
```

## Best Practices

1. **Start Conservative**: Use default settings initially
2. **Monitor Metrics**: Track success rates and timing
3. **Enable Gradually**: Enable features one at a time
4. **Test Thoroughly**: Validate each configuration change
5. **Document Changes**: Log configuration changes and reasons
6. **Have Rollback Plan**: Know how to disable features quickly

## Support

For issues or questions:
- Check logs in `logs/engineer.log` and `logs/engineer.err`
- Review metrics via `service.get_metrics()`
- Consult [Engineer Service Phase 3 Design](../../.kiro/specs/engineer-service-phase3/design.md)
- Report issues with full logs and metrics
