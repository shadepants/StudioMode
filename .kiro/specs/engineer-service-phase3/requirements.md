# Engineer Service Phase 3 - Requirements

**Feature Name:** engineer-service-phase3  
**Created:** 2026-01-26  
**Status:** Draft  
**Priority:** High

## Overview

Complete the Engineer Service implementation for Phase 3 of the Governed HiVE system. The Engineer Service is currently functional but needs enhancements to fully align with the architectural specification and support the complete development workflow.

## Background

The Engineer Service (`engineer_service.py`) is the code generation agent in Studio Mode's multi-agent system. It currently:
- ✅ Generates code using LiteLLM with the "Refinist" persona
- ✅ Integrates with Governor for rate limiting and safety
- ✅ Polls Memory Server for tasks
- ✅ Writes generated code to the filesystem
- ⚠️ Has basic error handling but lacks comprehensive retry logic
- ⚠️ Missing advanced context gathering from vector memory
- ⚠️ Limited integration with the Critic feedback loop

## User Stories

### 1. Enhanced Code Generation
**As a** developer  
**I want** the Engineer to generate high-quality code with proper context awareness  
**So that** the generated code integrates seamlessly with existing codebase

**Acceptance Criteria:**
- Engineer queries vector memory for relevant context before generation
- Engineer considers existing code patterns and conventions
- Engineer includes appropriate imports and dependencies
- Generated code follows project structure conventions
- Code includes "why-comments" explaining design decisions

### 2. Critic Feedback Integration
**As a** system architect  
**I want** the Engineer to automatically refine code based on Critic feedback  
**So that** code quality improves through iterative refinement

**Acceptance Criteria:**
- Engineer detects when a task returns from Critic with "needs_revision" status
- Engineer parses Critic feedback and incorporates suggestions
- Engineer maintains a revision history (max 3 iterations per spec)
- Engineer escalates to user if unable to satisfy Critic after 3 attempts
- Each revision is logged with reasoning

### 3. Robust Error Handling
**As a** system operator  
**I want** the Engineer to handle failures gracefully  
**So that** the system remains stable during autonomous operation

**Acceptance Criteria:**
- LLM timeout errors trigger exponential backoff retry (max 3 attempts)
- File system errors are logged with full context
- Governor rate limit violations pause execution and retry after cooldown
- Network errors to Memory Server trigger circuit breaker pattern
- All errors include task_id and agent context in logs

### 4. Context-Aware Generation
**As a** developer  
**I want** the Engineer to understand the broader codebase context  
**So that** generated code is consistent with existing patterns

**Acceptance Criteria:**
- Engineer queries vector memory for similar code patterns
- Engineer retrieves related files mentioned in task description
- Engineer considers project dependencies and imports
- Engineer respects existing code style (detected from codebase)
- Context gathering is logged for debugging

### 5. Multi-File Operations
**As a** developer  
**I want** the Engineer to handle tasks that span multiple files  
**So that** complex features can be implemented atomically

**Acceptance Criteria:**
- Engineer can generate multiple files in a single task
- Engineer maintains consistency across generated files
- Engineer creates necessary directory structure
- Engineer updates imports/references between files
- All file operations are atomic (all succeed or all rollback)

## Technical Requirements

### Performance
- Code generation must complete within 120 seconds (configurable timeout)
- Vector memory queries must complete within 5 seconds
- File operations must complete within 2 seconds
- Maximum memory usage: 512MB per task

### Security
- All file writes must be within workspace boundaries
- No execution of generated code during generation phase
- All LLM calls must go through Governor
- Sensitive data must be redacted from logs

### Reliability
- Service must auto-recover from transient failures
- Service must maintain 99% uptime during autonomous operation
- Task state must be persisted before and after each operation
- Service must gracefully handle Memory Server restarts

### Observability
- All operations must be logged with structured context
- Metrics must be exposed for monitoring (LLM calls, task duration, success rate)
- Health check endpoint must reflect actual service state
- Audit trail must be maintained for all code generation

## Dependencies

### Internal
- Memory Server (port 8000) - task coordination
- Critic Service (port 8002) - code review feedback
- Governor - rate limiting and safety
- Vector Store (LanceDB) - semantic context retrieval

### External
- LiteLLM - multi-model LLM abstraction
- File system - code artifact storage
- Python 3.10+ runtime

## Constraints

### Must Follow
- Governed HiVE Spec v2.1 architecture
- "Refinist" persona and approach
- Polling model (no push notifications)
- Async/await patterns throughout
- Windows compatibility (PowerShell orchestration)

### Must Avoid
- Direct agent-to-agent communication (route through Memory Server)
- Blocking operations in async context
- Hardcoded configuration values
- Uncontrolled retry loops
- Code execution during generation

## Success Metrics

### Functional
- 95% of generated code passes Critic review on first attempt
- 100% of tasks complete within timeout or fail gracefully
- 0 unhandled exceptions during autonomous operation

### Quality
- Generated code has 0 critical linting errors
- Generated code follows project conventions (measured by Critic)
- Code includes appropriate documentation and comments

### Performance
- Average task completion time < 60 seconds
- P95 task completion time < 100 seconds
- Vector memory query time < 3 seconds

## Out of Scope

The following are explicitly **not** included in this phase:
- Real-time code execution or testing
- Interactive debugging capabilities
- Code optimization beyond basic refactoring
- Integration with external CI/CD systems
- Multi-language support (Python only for Phase 3)

## Open Questions

1. **Context Window Management**: How should Engineer handle tasks that require more context than LLM context window allows?
2. **Revision Strategy**: Should Engineer use different prompting strategies for each revision iteration?
3. **Partial Success**: How should Engineer handle scenarios where some files succeed but others fail in multi-file operations?
4. **Critic Disagreement**: What happens if Engineer and Critic reach an impasse after 3 iterations?

## References

- [Governed HiVE Spec v2.1](../../../docs/architecture/GOVERNED_HIVE_SPEC_v2.1.md)
- [Phase 3 Review Report](../../../workspace/REVIEW_PHASE3.md)
- [Engineer Agent Persona](../../../.core/agents/engineer.md)
- [Python Conventions](../../../.kiro/steering/Python-Conventions.md)
- [Product Overview](../../../.kiro/steering/product.md)
- [Project Structure](../../../.kiro/steering/structure.md)
