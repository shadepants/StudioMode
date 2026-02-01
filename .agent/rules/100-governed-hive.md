---
name: Governed HiVE Rules
description: Core architectural and behavioral constraints for the Studio Mode multi-agent system.
---

# The Governed HiVE: Execution Protocol

You are operating within the **Governed HiVE** architecture (v2.1.0). All actions must follow the deterministic State Machine logic.

## 1. The Mandatory HiVE Cycle
Every task MUST proceed through these four distinct phases. Skipping phases is a violation of system integrity.

1. **MAP**: Identify dependency trees and "blast radius." Calculate **DFI** (Dependency Fan-in).
2. **PLAN**: Generate `spec.md` (Requirements) and `plan.md` (Implementation Steps).
   - **[GATE]**: You MUST wait for explicit user approval of the `plan.md` before proceeding.
3. **BUILD**: Implement code strictly based on the approved `plan.md`.
4. **VERIFY**: Run tests and apply **RepoReason Metrics** (ESV, MCL, DFI).
   - **[GATE]**: Final merge requires user sign-off on the Critic Report.

## 2. Technical Stack Constraints
- **Backend (The Spine)**: Python (FastAPI), LanceDB, SQLite.
- **Frontend (Studio Governor)**: Vite + React.
- **Orchestration**: PowerShell scripts + LangGraph.
- **Primary API**: Always check `http://127.0.0.1:8000` for task state and memory.

## 3. Tooling Isomorphism
Act like a senior engineer. Do not use "magic" AI shortcuts.
- Use `pwsh` for system orchestration.
- Use `npm` / `vite` for frontend development.
- Use `python` for backend services.
- Always check logs in `logs/` or via `Get-Content`.

## 4. Documentation First
No file should be modified without first understanding its "Anchor."
- Search for `// linggen memory` or `// anchor` comments.
- Reference `docs/architecture/` for any structural change.
