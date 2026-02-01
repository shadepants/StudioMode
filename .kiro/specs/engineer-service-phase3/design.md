# Engineer Service Phase 3 - Design Document

**Feature Name:** engineer-service-phase3  
**Created:** 2026-01-26  
**Status:** Draft  
**Version:** 1.0

## Executive Summary

This design enhances the existing Engineer Service to fully implement the Phase 3 requirements of the Governed HiVE architecture. The current implementation provides basic code generation but lacks context awareness, critic feedback integration, and robust error handling needed for autonomous operation.

## Current State Analysis

### What Exists ✅
1. **Basic Service Structure**
   - Inherits from `BaseAgentService`
   - Implements polling loop and heartbeat
   - Registers with Memory Server
   - Uses Governor decorator for LLM calls

2. **Code Generation**
   - LiteLLM integration with configurable models
   - Basic prompt construction with task text and context
   - Code extraction from markdown blocks
   - File system write operations via Memory Server

3. **Task Processing**
   - Polls Memory Server for tasks
   - Updates task status (in_progress, review, failed)
   - Handles metadata parsing
   - Reads existing file content for modifications

### What's Missing ⚠️

1. **Context Awareness**
   - No vector memory queries for similar code patterns
   - No codebase analysis for existing conventions
   - No dependency/import detection
   - Limited context gathering (only target file)

2. **Critic Feedback Loop**
   - No handling of "needs_revision" status
   - No iterative refinement based on feedback
   - No revision history tracking
   - No escalation after max attempts

3. **Error Handling**
   - Basic try/catch but no retry logic
   - No exponential backoff for transient failures
   - No circuit breaker for Memory Server
   - Print statements instead of structured logging

4. **Multi-File Operations**
   - Only handles single file per task
   - No atomic multi-file transactions
   - No directory structure creation
   - No cross-file reference updates

## Architecture Design

### Component Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    Engineer Service                          │
│                                                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │   Context    │  │  Generation  │  │  Refinement  │     │
│  │   Gatherer   │→ │   Engine     │→ │   Loop       │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
│         ↓                  ↓                  ↓             │
│  ┌──────────────────────────────────────────────────┐     │
│  │           Error Handler & Retry Manager           │     │
│  └──────────────────────────────────────────────────┘     │
│         ↓                  ↓                  ↓             │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │   Governor   │  │ Memory Client│  │ Vector Store │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
└─────────────────────────────────────────────────────────────┘
```

### Core Components

#### 1. Context Gatherer
**Purpose:** Collect relevant context before code generation

**Responsibilities:**
- Query vector store for similar code patterns
- Retrieve related files mentioned in task
- Analyze existing code style and conventions
- Gather project dependencies and imports
- Build comprehensive context for LLM

**Interface:**
```python
class ContextGatherer:
    async def gather_context(
        self, 
        task: Task,
        max_context_tokens: int = 2000
    ) -> GenerationContext:
        """Gather all relevant context for code generation."""
        pass
```

**Implementation Strategy:**
1. Parse task description for file/module references
2. Query vector store with task text (similarity threshold: 0.7)
3. Read referenced files from filesystem
4. Analyze code style from existing files
5. Rank and truncate context to fit token budget

#### 2. Generation Engine
**Purpose:** Generate code using LLM with enhanced prompting

**Enhancements:**
- Multi-file generation support
- Style-aware prompting
- Dependency injection
- Why-comments generation

**Interface:**
```python
class GenerationEngine:
    async def generate_code(
        self,
        task: Task,
        context: GenerationContext,
        revision_number: int = 0,
        critic_feedback: Optional[str] = None
    ) -> GenerationResult:
        """Generate code with context and optional feedback."""
        pass
```

**Prompt Structure:**
```
System: [Engineer Persona + Style Guidelines]

Context:
- Similar Code Patterns: [vector search results]
- Related Files: [file contents]
- Project Conventions: [detected patterns]
- Dependencies: [import statements]

Task: [task description]

[If revision > 0]
Previous Attempt: [previous code]
Critic Feedback: [feedback text]
Instructions: Address the feedback while maintaining functionality.
[End if]

Output Format: [file structure specification]
```

#### 3. Refinement Loop
**Purpose:** Handle critic feedback and iterative improvement

**State Machine:**
```
┌─────────┐
│ Generate│
└────┬────┘
     │
     ↓
┌─────────┐     Pass      ┌──────────┐
│ Submit  │──────────────→│ Complete │
│ to      │               └──────────┘
│ Critic  │
└────┬────┘
     │ Needs Revision
     ↓
┌─────────┐
│ Parse   │
│Feedback │
└────┬────┘
     │
     ↓
┌─────────┐
│Revise   │←──┐
│(max 3x) │   │
└────┬────┘   │
     │        │
     ├────────┘ (retry)
     │
     ↓ (max attempts)
┌─────────┐
│Escalate │
│ to User │
└─────────┘
```

**Interface:**
```python
class RefinementLoop:
    async def refine_until_approved(
        self,
        task: Task,
        initial_code: GenerationResult,
        max_iterations: int = 3
    ) -> RefinementResult:
        """Iteratively refine code based on critic feedback."""
        pass
```

#### 4. Error Handler & Retry Manager
**Purpose:** Robust error handling with intelligent retry

**Retry Strategy:**
```python
class RetryStrategy:
    # Transient errors (retry with backoff)
    TRANSIENT_ERRORS = [
        asyncio.TimeoutError,
        httpx.ConnectTimeout,
        httpx.ReadTimeout,
        MemoryServerUnavailable
    ]
    
    # Permanent errors (fail immediately)
    PERMANENT_ERRORS = [
        ValidationError,
        PermissionError,
        GovernorRejection
    ]
    
    # Backoff schedule: 1s, 2s, 4s, 8s, 16s
    BACKOFF_BASE = 1.0
    MAX_RETRIES = 5
```

**Circuit Breaker:**
```python
class CircuitBreaker:
    FAILURE_THRESHOLD = 3
    RECOVERY_TIMEOUT = 30  # seconds
    SUCCESS_THRESHOLD = 2
    
    states = ["CLOSED", "OPEN", "HALF_OPEN"]
```

### Data Models

#### GenerationContext
```python
@dataclass
class GenerationContext:
    task: Task
    similar_patterns: List[CodePattern]
    related_files: Dict[str, str]  # path -> content
    style_guide: StyleGuide
    dependencies: List[str]
    total_tokens: int
```

#### GenerationResult
```python
@dataclass
class GenerationResult:
    task_id: str
    files: Dict[str, str]  # path -> content
    explanation: str
    imports: List[str]
    revision_number: int
    context_used: GenerationContext
```

#### RefinementResult
```python
@dataclass
class RefinementResult:
    final_code: GenerationResult
    iterations: int
    critic_approved: bool
    escalated: bool
    revision_history: List[RevisionEntry]
```

## Implementation Plan

### Phase 1: Context Gathering (Priority: High)

**Tasks:**
1. Implement `ContextGatherer` class
2. Add vector store query method
3. Implement file reference parser
4. Add code style analyzer
5. Implement context ranking and truncation

**Acceptance Criteria:**
- Context gathering completes in < 5 seconds
- Vector queries return top 5 relevant patterns
- Context fits within 2000 token budget
- All operations logged with timing

### Phase 2: Enhanced Generation (Priority: High)

**Tasks:**
1. Refactor `generate_code()` to use `GenerationEngine`
2. Implement multi-file generation support
3. Add style-aware prompt construction
4. Implement why-comments generation
5. Add dependency injection logic

**Acceptance Criteria:**
- Supports generating up to 5 files per task
- Generated code includes why-comments
- Imports are automatically added
- Style matches existing codebase

### Phase 3: Refinement Loop (Priority: High)

**Tasks:**
1. Implement `RefinementLoop` class
2. Add critic feedback parser
3. Implement revision state machine
4. Add escalation logic
5. Implement revision history tracking

**Acceptance Criteria:**
- Handles up to 3 revision iterations
- Parses critic feedback correctly
- Escalates after max attempts
- Maintains complete revision history

### Phase 4: Error Handling (Priority: Medium)

**Tasks:**
1. Implement `RetryManager` with exponential backoff
2. Add `CircuitBreaker` for Memory Server
3. Replace print statements with structured logging
4. Add error classification logic
5. Implement graceful degradation

**Acceptance Criteria:**
- Retries transient errors up to 5 times
- Circuit breaker opens after 3 failures
- All errors logged with full context
- Service never crashes on external failure

### Phase 5: Multi-File Operations (Priority: Medium)

**Tasks:**
1. Implement atomic file transaction manager
2. Add directory structure creation
3. Implement cross-file reference updater
4. Add rollback on partial failure
5. Implement file operation batching

**Acceptance Criteria:**
- All files written atomically (all or none)
- Directories created as needed
- Cross-file imports updated correctly
- Rollback works on any failure

## Technical Specifications

### Configuration

**New Settings (`.core/config/settings.py`):**
```python
# Context Gathering
CONTEXT_MAX_TOKENS = 2000
VECTOR_SIMILARITY_THRESHOLD = 0.7
VECTOR_SEARCH_LIMIT = 5
MAX_RELATED_FILES = 3

# Refinement
MAX_REVISION_ITERATIONS = 3
REVISION_TIMEOUT = 120  # seconds

# Error Handling
RETRY_MAX_ATTEMPTS = 5
RETRY_BACKOFF_BASE = 1.0
CIRCUIT_BREAKER_THRESHOLD = 3
CIRCUIT_BREAKER_TIMEOUT = 30

# Multi-File
MAX_FILES_PER_TASK = 5
FILE_OPERATION_TIMEOUT = 2  # seconds per file
```

### Logging

**Structured Log Format:**
```python
logger.info(
    "Code generation completed",
    extra={
        "agent_id": "engineer-1",
        "task_id": task.id,
        "revision_number": 0,
        "files_generated": 2,
        "context_tokens": 1847,
        "generation_time_ms": 3421,
        "llm_tokens": 1234
    }
)
```

**Log Levels:**
- DEBUG: Context gathering, vector queries, retry attempts
- INFO: Task start/complete, generation success, file writes
- WARNING: Rate limits, circuit breaker state changes, escalations
- ERROR: Generation failures, file write errors, critic rejections

### Metrics

**Exposed Metrics:**
```python
{
    "tasks_processed": 142,
    "tasks_succeeded": 135,
    "tasks_failed": 7,
    "avg_generation_time_ms": 3200,
    "p95_generation_time_ms": 5100,
    "critic_approval_rate": 0.95,
    "avg_revisions": 0.3,
    "context_cache_hit_rate": 0.72,
    "circuit_breaker_state": "CLOSED",
    "retry_count_total": 23
}
```

## Testing Strategy

### Unit Tests

**Test Coverage:**
1. Context gathering with various task types
2. Code generation with/without context
3. Refinement loop state transitions
4. Retry logic with different error types
5. Circuit breaker state machine
6. Multi-file atomic operations

**Mock Strategy:**
- Mock Memory Server responses
- Mock LiteLLM API calls
- Mock vector store queries
- Mock file system operations

### Integration Tests

**Test Scenarios:**
1. End-to-end task execution (happy path)
2. Critic feedback loop (1-3 iterations)
3. Escalation after max attempts
4. Memory Server failure recovery
5. Concurrent task processing
6. Multi-file generation with rollback

### Property-Based Tests

**Properties to Test:**
1. Context gathering always completes within timeout
2. Generated code always includes required imports
3. Revision history is always complete and ordered
4. File operations are always atomic
5. Retry count never exceeds maximum

## Performance Considerations

### Optimization Strategies

1. **Context Caching**
   - Cache vector search results (TTL: 5 minutes)
   - Cache file contents (TTL: 2 minutes)
   - Cache style analysis (TTL: 10 minutes)

2. **Connection Pooling**
   - Reuse HTTP client for Memory Server
   - Maintain persistent LiteLLM session
   - Pool vector store connections

3. **Parallel Operations**
   - Gather context in parallel (vector + files)
   - Write multiple files concurrently
   - Query multiple vector indices simultaneously

4. **Token Budget Management**
   - Truncate context intelligently (keep most relevant)
   - Use smaller prompts for simple tasks
   - Cache system prompts

### Resource Limits

```python
# Memory
MAX_CONTEXT_SIZE_MB = 10
MAX_GENERATION_SIZE_MB = 5

# CPU
MAX_CONCURRENT_TASKS = 3
CONTEXT_GATHERING_THREADS = 2

# Network
HTTP_CONNECTION_POOL_SIZE = 10
HTTP_TIMEOUT_CONNECT = 5
HTTP_TIMEOUT_READ = 30
```

## Security Considerations

### Input Validation

1. **Task Validation**
   - Validate task schema before processing
   - Sanitize file paths (prevent directory traversal)
   - Limit task text length (max 10KB)
   - Validate metadata structure

2. **Context Validation**
   - Verify vector search results
   - Sanitize file contents before inclusion
   - Validate code patterns before use
   - Check file size limits

### Output Validation

1. **Generated Code**
   - Scan for sensitive data patterns
   - Validate file paths are within workspace
   - Check for malicious code patterns
   - Verify imports are from allowed packages

2. **File Operations**
   - All writes go through Governor
   - Respect workspace boundaries
   - Validate file permissions
   - Log all file operations

## Migration Strategy

### Backward Compatibility

**Existing Functionality:**
- Current `process_task()` method remains functional
- Existing task format is supported
- No breaking changes to Memory Server API
- Governor integration unchanged

**Gradual Rollout:**
1. Deploy new code with feature flags disabled
2. Enable context gathering (flag: `ENABLE_CONTEXT_GATHERING`)
3. Enable refinement loop (flag: `ENABLE_REFINEMENT_LOOP`)
4. Enable multi-file support (flag: `ENABLE_MULTI_FILE`)
5. Remove feature flags after validation

### Rollback Plan

**If Issues Arise:**
1. Disable feature flags via environment variables
2. Service reverts to basic generation mode
3. No data loss (all state in Memory Server)
4. Logs preserved for debugging

## Open Questions & Decisions

### Q1: Context Window Management
**Question:** How to handle tasks requiring more context than LLM window?

**Options:**
1. Truncate context intelligently (keep most relevant)
2. Use multiple LLM calls with different context slices
3. Reject task and escalate to user

**Decision:** Option 1 - Implement intelligent truncation with ranking
- Rank context by relevance score
- Keep highest ranked items within token budget
- Log truncation for debugging

### Q2: Revision Strategy
**Question:** Should different prompting strategies be used for each revision?

**Options:**
1. Same prompt with feedback appended
2. Different system prompt per iteration
3. Adaptive strategy based on feedback type

**Decision:** Option 3 - Adaptive strategy
- Parse feedback to identify issue type (style, logic, missing feature)
- Adjust system prompt emphasis accordingly
- Track which strategies work best

### Q3: Partial Success Handling
**Question:** How to handle partial success in multi-file operations?

**Options:**
1. All-or-nothing (rollback all on any failure)
2. Keep successful files, report failures
3. Retry failed files independently

**Decision:** Option 1 - All-or-nothing with rollback
- Ensures consistency across files
- Prevents partial implementations
- Simpler error handling
- Can retry entire task if needed

### Q4: Critic Disagreement
**Question:** What if Engineer and Critic reach impasse after 3 iterations?

**Options:**
1. Escalate to user with both perspectives
2. Accept Engineer's final version
3. Reject task entirely

**Decision:** Option 1 - Escalate with context
- Provide user with full revision history
- Include both Engineer reasoning and Critic feedback
- Let user make final decision
- Learn from user's choice for future tasks

## Success Criteria

### Functional Requirements
- ✅ 95% of generated code passes Critic review on first attempt
- ✅ 100% of tasks complete within timeout or fail gracefully
- ✅ 0 unhandled exceptions during autonomous operation
- ✅ Context gathering completes in < 5 seconds
- ✅ Multi-file operations are atomic

### Quality Requirements
- ✅ Generated code has 0 critical linting errors
- ✅ Code follows project conventions (measured by Critic)
- ✅ All code includes appropriate why-comments
- ✅ Imports are correct and complete

### Performance Requirements
- ✅ Average task completion time < 60 seconds
- ✅ P95 task completion time < 100 seconds
- ✅ Vector memory query time < 3 seconds
- ✅ Service maintains 99% uptime

## References

- [Requirements Document](./requirements.md)
- [Governed HiVE Spec v2.1](../../../docs/architecture/GOVERNED_HIVE_SPEC_v2.1.md)
- [Phase 3 Review Report](../../../workspace/REVIEW_PHASE3.md)
- [Engineer Agent Persona](../../../.core/agents/engineer.md)
- [Python Conventions](../../../.kiro/steering/Python-Conventions.md)
- [Product Overview](../../../.kiro/steering/product.md)
- [Project Structure](../../../.kiro/steering/structure.md)
