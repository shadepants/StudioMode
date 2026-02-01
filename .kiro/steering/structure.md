# Project Structure

## Root Directory Layout

```
StudioMode/
├── .core/              # Core system components
├── .kiro/              # Kiro AI assistant configuration
├── docs/               # Documentation
├── logs/               # Service logs (generated at runtime)
├── studio-governor/    # React frontend dashboard
├── tests/              # Test suite
├── workspace/          # Agent workspace and outputs
├── start_hive.ps1      # Main startup script
└── README.md
```

## Core System (`.core/`)

The heart of Studio Mode. All Python services and libraries live here.

```
.core/
├── agents/             # Agent persona definitions (markdown)
├── cli/                # Command-line interface tools
├── config/             # Centralized configuration
│   └── settings.py     # Single source of truth for all config
├── lib/                # Shared libraries
│   ├── autonomous_agent.py      # LLM-powered task executor
│   ├── langgraph_cortex.py      # State machine orchestrator
│   ├── governor.py              # Rate limiting & safety
│   ├── memory_client.py         # Memory Server client
│   └── agent_client.py          # CLI polling interface
├── memory/             # Persistent storage
│   ├── lancedb/        # Vector database files
│   ├── tasks.db        # SQLite task queue
│   └── CONTINUITY.md   # Memory system documentation
├── models/             # Data models (Task, State, etc.)
├── services/           # Agent services (FastAPI)
│   ├── base_service.py          # Abstract base class
│   ├── memory_server.py         # Central state server (port 8000)
│   ├── engineer_service.py      # Code generation (port 8001)
│   ├── critic_service.py        # Code review (port 8002)
│   └── scout_service.py         # Research (port 8003)
├── spokes/             # Background workers
│   ├── engineer_worker.py       # Autonomous task worker
│   ├── librarian.py             # File monitoring & ingestion
│   └── orchestrator.ps1         # Heartbeat & state management
└── Conductor.ps1       # Service orchestration script
```

### Key Directories Explained

**`.core/config/`**: All configuration constants. Import from here instead of hardcoding values.

**`.core/lib/`**: Reusable libraries shared across services. Core abstractions live here.

**`.core/services/`**: Each agent runs as an independent FastAPI service. All inherit from `BaseAgentService`.

**`.core/spokes/`**: Background processes that run continuously (workers, monitors, orchestrators).

**`.core/memory/`**: Persistent storage for tasks, state, and semantic memory.

## Documentation (`.docs/`)

```
docs/
├── architecture/       # System design documents
│   ├── OVERVIEW.md
│   ├── GOVERNED_HIVE_SPEC_v2.1.md
│   └── AGENT_PERSONAS.md
├── getting-started/    # Onboarding guides
├── guides/             # How-to guides
├── reference/          # API, CLI, environment docs
├── research/           # Exploration and R&D notes
├── library/            # Reference materials
└── INDEX.md            # Documentation hub
```

## Frontend (`.studio-governor/`)

React-based monitoring dashboard.

```
studio-governor/
├── src/
│   ├── components/     # React components
│   ├── lib/            # Utilities and hooks
│   └── App.tsx         # Main application
├── public/             # Static assets
├── package.json        # Node dependencies
└── vite.config.ts      # Vite configuration
```

## Workspace (`.workspace/`)

Agent execution environment and outputs.

```
workspace/
├── agent_output/       # Generated files from agents
├── incoming/           # Files to be processed
├── processed/          # Completed ingestion files
└── workflows/          # Task workflow definitions (JSON)
```

## Tests (`.tests/`)

```
tests/
├── test_memory_server.py
├── test_engineer_service.py
├── test_critic_service.py
├── test_langgraph_cortex.py
└── conftest.py         # Pytest configuration
```

## Configuration (`.kiro/`)

Kiro AI assistant configuration.

```
.kiro/
├── hooks/              # Event-driven automation
├── settings/           # MCP and other settings
└── steering/           # Project-specific guidance (this file!)
```

## Import Patterns

### Absolute Imports (Preferred)
```python
from .core.config.settings import MEMORY_SERVER_URL
from .core.lib.memory_client import AsyncMemoryClient
from .core.models import TaskStatus
```

### Relative Imports (Within .core)
```python
from ..config.settings import MEMORY_SERVER_URL
from ..lib.memory_client import AsyncMemoryClient
```

### Fallback Pattern (For Standalone Scripts)
```python
try:
    from .core.config import settings
except ImportError:
    import sys
    sys.path.append(os.path.abspath("../.."))
    from .core.config import settings
```

## File Naming Conventions

- **Services**: `{agent_type}_service.py` (e.g., `engineer_service.py`)
- **Workers**: `{agent_type}_worker.py` (e.g., `engineer_worker.py`)
- **Libraries**: `{purpose}.py` (e.g., `memory_client.py`, `governor.py`)
- **Scripts**: `{action}_{target}.ps1` (e.g., `start_hive.ps1`)
- **Tests**: `test_{module}.py` (e.g., `test_memory_server.py`)
- **Docs**: `UPPERCASE.md` for major docs, `lowercase.md` for guides

## Generated Directories

These are created at runtime and should not be committed:

- `logs/` - Service logs
- `workspace/agent_output/` - Generated files
- `.core/memory/lancedb/` - Vector database files
- `studio-governor/dist/` - Frontend build output
- `studio-governor/node_modules/` - Node dependencies
- `.venv/` - Python virtual environment
- `__pycache__/` - Python bytecode cache

## Key Entry Points

| File | Purpose |
|------|---------|
| `start_hive.ps1` | Main system launcher with logging |
| `.core/Conductor.ps1` | Service orchestration (no logging) |
| `.core/services/memory_server.py` | Central state server |
| `.core/lib/autonomous_agent.py` | Standalone agent executor |
| `.core/spokes/orchestrator.ps1` | Background heartbeat loop |
| `studio-governor/src/main.tsx` | Frontend entry point |
