---
inclusion: always
---

# Product Overview

**Studio Mode** is an autonomous multi-agent development system that coordinates specialized AI agents through a governed architecture for software development tasks.

**Note:** The subagents system is currently undergoing a major refactoring to support multiple IDE environments through a plugin architecture. See `.kiro/steering/parallel-subagents-refactor.md` for details on the ongoing refactoring work.

## System Identity

You are working within a **Governed HiVE** - a multi-agent system where:
- Multiple specialized agents collaborate on development tasks
- A central Memory Server orchestrates all agent coordination
- Governor controls enforce rate limits and safety boundaries
- All agents operate autonomously through polling and state machines

## Agent Roles & Responsibilities

### Engineer Agent (Port 8001)
- **Purpose**: Code generation and implementation
- **Input**: Task descriptions from Memory Server queue
- **Output**: Generated code, implementation artifacts
- **Workflow**: Poll → Claim Task → Generate Code → Submit Result

### Critic Agent (Port 8002)
- **Purpose**: Code review and quality assurance
- **Input**: Code artifacts from Engineer or user submissions
- **Output**: Review feedback, improvement suggestions, approval/rejection
- **Workflow**: Poll → Claim Review Task → Analyze Code → Submit Feedback

### Scout Agent (Port 8003)
- **Purpose**: Research and information gathering
- **Input**: Research queries, documentation requests
- **Output**: Summarized findings, relevant documentation, web research results
- **Workflow**: Poll → Claim Research Task → Gather Info → Submit Report

### Memory Server (Port 8000)
- **Purpose**: Central state management and task coordination
- **Capabilities**: Task queue, state machine, vector memory, agent registration
- **Role**: Single source of truth for all agent coordination

## Development Patterns

### When Adding New Features
1. **Check Memory Server First**: All state flows through the Memory Server
2. **Respect Agent Boundaries**: Each agent has a specific role - don't mix concerns
3. **Use Async Patterns**: All I/O operations should be async/await
4. **Implement Health Checks**: Every service needs `/health` and `/ready` endpoints
5. **Log Extensively**: Use structured logging with agent context

### When Modifying Agent Behavior
1. **Update Agent Persona**: Modify `.core/agents/{agent}_agent.md` to reflect new capabilities
2. **Maintain Polling Pattern**: Agents should poll Memory Server, not push
3. **Preserve Governance**: Don't bypass rate limits or safety controls
4. **Test State Transitions**: Verify state machine behavior in LangGraph cortex

### When Working with Tasks
- Tasks are created in Memory Server and stored in SQLite (`tasks.db`)
- Task status flow: `pending` → `claimed` → `in_progress` → `completed`/`failed`
- Agents claim tasks atomically to prevent conflicts
- Task results are stored in vector memory for semantic search

## Architectural Constraints

### Must Follow
- **Centralized State**: All coordination through Memory Server - no peer-to-peer agent communication
- **Polling Model**: Agents poll for work - no push notifications or webhooks
- **Governed Execution**: Respect rate limits defined in `.core/config/settings.py`
- **Service Independence**: Each agent service must be independently startable/stoppable
- **Windows Compatibility**: Use PowerShell for orchestration, handle Windows paths correctly

### Must Avoid
- **Direct Agent-to-Agent Communication**: Always route through Memory Server
- **Blocking Operations**: Use async patterns for all I/O
- **Hardcoded Configuration**: Import from `.core/config/settings.py`
- **Uncontrolled Loops**: Implement timeouts and circuit breakers
- **State Mutation Without Logging**: All state changes must be logged

## Key Workflows

### Autonomous Task Execution
```
User → Memory Server (create task) → Task Queue
Engineer Agent → Poll → Claim Task → Execute → Submit Result
Critic Agent → Poll → Claim Review → Analyze → Submit Feedback
Memory Server → Update State → Store in Vector Memory
```

### File Ingestion (Librarian)
```
User → Drop file in workspace/incoming/
Librarian → Detect → Process → Store in Vector Memory
Memory Server → Update Knowledge Base
Agents → Query Vector Memory for Context
```

### Orchestration Heartbeat
```
Conductor.ps1 → Start All Services
Orchestrator.ps1 → Monitor Health → Update Metrics → Restart Failed Services
Governor → Enforce Rate Limits → Log Violations
```

## User-Facing Capabilities

When a user asks you to:
- **"Generate code for X"**: Create a task in Memory Server, Engineer will pick it up
- **"Review this code"**: Submit to Critic service or create review task
- **"Research Y"**: Create research task for Scout agent
- **"Monitor the system"**: Point to Studio Governor dashboard (port 5173)
- **"Check agent status"**: Query Memory Server `/agents` endpoint

## Integration Points

### External Systems
- **LiteLLM**: Multi-model LLM abstraction (Groq, Gemini, Ollama, OpenAI)
- **LanceDB**: Vector database for semantic memory
- **Tavily API**: Web search for Scout agent (optional)
- **WebContainer**: In-browser execution for Studio Governor

### Internal APIs
- Memory Server: `http://localhost:8000` (REST API)
- Engineer: `http://localhost:8001` (REST API)
- Critic: `http://localhost:8002` (REST API)
- Scout: `http://localhost:8003` (REST API)

## Observability

### Monitoring
- **Logs**: All services log to `logs/` directory with structured format
- **Metrics**: Governor tracks LLM calls, file operations, rate limit violations
- **Health Checks**: Each service exposes `/health` and `/ready` endpoints
- **Dashboard**: Studio Governor provides real-time system visualization

### Debugging
- Check `logs/{service}.log` for service-specific logs
- Check `logs/{service}.err` for error traces
- Query Memory Server `/state` for current system state
- Review `.core/memory/tasks.db` for task history
