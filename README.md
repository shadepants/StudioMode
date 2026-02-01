# Studio Mode: The Governed HiVE

**Studio Mode** is a sophisticated multi-agent software engineering system designed for autonomous code generation, review, and research. It implements a "Governed Hive" architecture where autonomous agents (Engineer, Critic, Scout) collaborate under strict safety guardrails.

## 🚀 Quick Start

1.  **Install Dependencies:**
    ```powershell
    ./scripts/install.ps1
    ```

2.  **Start the Hive:**
    ```powershell
    ./start_hive.ps1
    ```
    This launches the Memory Server (Port 8000), Agents, Orchestrator, and the Studio Governor UI.

3.  **Access the Dashboard:**
    Open `http://localhost:5173` to view the Task Board and Agent Feed.

## 📚 Documentation

The documentation has been reorganized into `docs/`.

*   **[Documentation Index](docs/INDEX.md)** - Start here.
*   **[System Overview](docs/architecture/OVERVIEW.md)** - High-level architecture.
*   **[Multi-Agent Guide](docs/guides/MULTI_AGENT_GUIDE.md)** - How the agents work.
*   **[Resilience & Gateway Spec](docs/architecture/RESILIENCE_AND_GATEWAY_SPEC.md)** - Recent Phase 7/8 upgrades.

## 🏗️ Core Components

*   **Memory Server (`.core/services/memory_server.py`):** The central nervous system (FastAPI + LanceDB).
*   **Engineer Agent (`.core/services/engineer_service.py`):** Code generation specialist.
*   **Critic Agent (`.core/services/critic_service.py`):** QA and policy enforcement.
*   **Scout Agent (`.core/services/scout_service.py`):** Research and web scraping.
*   **The Gateway (`.core/integrations/`):** Universal adapter layer for Kiro and MCP.

## 🤝 Contributing

See **[Contributing Guide](docs/guides/CONTRIBUTING.md)**.

---
*Powered by Gemini CLI & Kiro*