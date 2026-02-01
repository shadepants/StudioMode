# Architectural Refactor: Core + Plugin Separation

## Objective
To decouple the generic Multi-Agent "Engine" from the specific "Kiro Studio Mode" implementation. This allows the system to be used in non-Kiro projects while maintaining strict support for Kiro's toolbelt and conventions via a plugin.

## Division of Labor
*   **Gemini/User (Core Team):** Responsible for `core/` (Coordination, Locking, State).
*   **Kiro Agent (Plugin Team):** **STRICTLY** responsible for `plugins/kiro/` and the Adapter Interfaces.

---

## 1. Architecture Definitions

### The Core (Generic Engine)
*Located in `subagents/core/`*
*   **TaskCoordinator:** Generic priority queue & dependency graph.
*   **FileLockManager:** Atomic path-based locking.
*   **ConflictResolver:** Generic intersection logic.
*   **Models:** `Task`, `TaskResult` (No Kiro specifics).

### The Interfaces (The Contract)
*Located in `subagents/interfaces/`*
You must define these Abstract Base Classes (ABCs):
1.  **`ContextProvider`:** Interface for loading steering/config.
    *   `get_context(key: str) -> str`
2.  **`FileSystemAdapter`:** Interface for I/O.
    *   `read_file(path: str) -> str`
    *   `write_file(path: str, content: str) -> bool`
3.  **`CodeGeneratorStrategy`:** Interface for templating.
    *   `generate_service(description: str) -> str`
    *   `generate_agent(description: str) -> str`

### The Plugin (Kiro Implementation)
*Located in `subagents/plugins/kiro/`*
1.  **`KiroContextProvider`:** Implements `ContextProvider`.
    *   Reads from `.kiro/steering/*.md`.
2.  **`KiroFileSystem`:** Implements `FileSystemAdapter`.
    *   Wraps Kiro tools (`fsWrite`, `strReplace`) or simulates them.
3.  **`StudioModeTemplates`:** Implements `CodeGeneratorStrategy`.
    *   Contains the specific f-strings for `BaseAgentService`, `AsyncMemoryClient`, etc.

---

## 2. Instructions for Kiro IDE Agent

**Your Goal:** Refactor the existing agents to use **Dependency Injection** instead of hardcoded paths.

### Step 1: Define Interfaces
Create `subagents/interfaces.py`. Define the `ContextProvider`, `FileSystemAdapter`, and `CodeGeneratorStrategy` ABCs.

### Step 2: Implement Kiro Adapters
Create the directory `subagents/plugins/kiro/`.
*   **Task:** Move the logic from `SpecializedSubagent._load_studio_mode_context` into `plugins/kiro/context.py` (class `KiroContextProvider`).
*   **Task:** Move the f-string templates from `ImplementationAgent` into `plugins/kiro/templates.py` (class `StudioModeTemplates`).

### Step 3: Refactor Agents (Dependency Injection)
Modify `subagents/agents/specialized_subagent.py` and `implementation_agent.py`.
*   **Change `__init__`**: Accept `context_provider` and `generator_strategy` as arguments.
*   **Remove Hardcoding:**
    *   Delete hardcoded paths (`.kiro/steering/...`).
    *   Delete hardcoded imports (`from .core.config...`).
    *   Replace them with calls to `self.context_provider.get_context()` and `self.generator_strategy.generate_service()`.

### Step 4: Update Factories
Update the entry point (or create a factory) that instantiates the agents with the **Kiro** versions of these adapters by default, ensuring backward compatibility.

---

## 3. Constraints
1.  **DO NOT** modify `coordination/task_coordinator.py` or `file_lock_manager.py`. (These are Core).
2.  **DO NOT** introduce Kiro-specific imports into `subagents/interfaces.py`.
3.  **DO** ensure that `ImplementationAgent` will crash if a Strategy is not provided (fail fast).

## 4. Verification
*   Verify that `ImplementationAgent` can theoretically generate a Flask app if given a `FlaskTemplates` strategy (even if we don't build that strategy yet).
*   Verify that `SpecializedSubagent` can run without a `.kiro` folder if given a `LocalConfigProvider`.
