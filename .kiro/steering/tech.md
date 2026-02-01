# Technology Stack

## Backend

### Core Technologies
- **Python 3.10+**: Primary backend language
- **FastAPI**: REST API framework for agent services
- **LangGraph**: State machine orchestration
- **LiteLLM**: Multi-model LLM abstraction (supports Groq, Gemini, Ollama, OpenAI)
- **PowerShell 7+**: Windows orchestration and automation

### Data & Memory
- **LanceDB**: Vector database for semantic memory
- **SQLite**: Structured task queue and state management
- **sentence-transformers**: Embedding model (all-MiniLM-L6-v2)

### Key Libraries
- `httpx`: Async HTTP client
- `pydantic`: Data validation and settings
- `asyncio`: Async/await patterns throughout

## Frontend

### Studio Governor Dashboard
- **Vite**: Build tool and dev server
- **React 19**: UI framework
- **TypeScript**: Type-safe JavaScript
- **Tailwind CSS**: Utility-first styling
- **WebContainer API**: In-browser container runtime
- **xterm.js**: Terminal emulation

## Development Environment

### Prerequisites
```bash
# Python 3.10+
python --version

# PowerShell 7+
pwsh --version

# Node.js 18+ (for Studio Governor)
node --version
```

### Installation
```bash
# Install Python dependencies
pip install -r requirements.txt

# Install frontend dependencies (optional)
cd studio-governor
npm install
```

## Common Commands

### Starting the System
```powershell
# Launch all services with logging
.\start_hive.ps1

# Or use the conductor directly
.\.core\Conductor.ps1
```

### Running Individual Services
```bash
# Memory Server (port 8000)
python .core/services/memory_server.py

# Engineer Service (port 8001)
python .core/services/engineer_service.py

# Critic Service (port 8002)
python .core/services/critic_service.py

# Scout Service (port 8003)
python .core/services/scout_service.py
```

### Autonomous Agent Execution
```bash
# Run autonomous agent with custom settings
python .core/lib/autonomous_agent.py \
  --agent-id my-agent \
  --model gpt-4o-mini \
  --poll-interval 10 \
  --timeout 120
```

### Frontend Development
```bash
cd studio-governor
npm run dev      # Start dev server
npm run build    # Production build
npm run lint     # Run linter
```

### Testing
```bash
# Run test suite
pytest tests/

# Run specific test file
pytest tests/test_memory_server.py

# Run with coverage
pytest --cov=.core tests/
```

## Service Ports

| Service | Port | Purpose |
|---------|------|---------|
| Memory Server | 8000 | Central state & task management |
| Engineer | 8001 | Code generation service |
| Critic | 8002 | Code review service |
| Scout | 8003 | Research & web scraping |
| Health Check | 8080 | Service monitoring dashboard |
| Studio Governor | 5173 | Frontend dev server (Vite) |

## Configuration

### Environment Variables
Configuration is centralized in `.core/config/settings.py`:

```python
# LLM Configuration
LLM_MODEL=gpt-4o-mini
AGENT_TIMEOUT=120

# API Keys (optional)
GROQ_API_KEY=your_key_here
TAVILY_API_KEY=your_key_here

# Governor Settings
GOVERNOR_LLM_RATE=30        # Max LLM calls per minute
GOVERNOR_FILE_RATE=60       # Max file ops per minute
GOVERNOR_ESCALATION_THRESHOLD=0.7
```

### Database Paths
- Vector DB: `.core/memory/lancedb/`
- Task DB: `.core/memory/tasks.db`
- Logs: `logs/` directory

## Build System

### Python Package Management
- No formal package structure (direct script execution)
- Dependencies managed via `requirements.txt`
- Relative imports used throughout (`.core.lib`, `.core.config`)

### Frontend Build
- Vite handles bundling and optimization
- TypeScript compilation via `tsc`
- Tailwind CSS processing via PostCSS

## Logging

All services log to `logs/` directory:
- `memory.log` / `memory.err`
- `engineer.log` / `engineer.err`
- `critic.log` / `critic.err`
- `scout.log` / `scout.err`
- `orchestrator.log` / `orchestrator.err`

Logs use structured format with timestamps and agent context.
