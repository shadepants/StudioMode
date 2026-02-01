---
description: Execute the full HiVE Map-Plan-Build-Verify lifecycle.
---

# Workflow: The HiVE Cycle

Use this workflow for any non-trivial feature implementation or bug fix.

## Phase 1: Context & Mapping (MAPPER)
1. Search code for relevant symbols and patterns.
2. Identify all files in the "blast radius" (Dependencies).
3. Check `memory_server` for related episodic memories or lessons.
4. **Calculate DFI**: If > 5, ask for decomposition.

## Phase 2: Planning & Spec (ARCHITECT)
1. Create/Update an **Implementation Plan** (artifact).
2. Ensure the plan includes specific file paths and clear reasoning.
3. Reference `docs/architecture/` for alignment.
// turbo
4. Use `notify_user` to request approval of the plan. **STOP** here and wait for the user.

## Phase 3: Construction (ENGINEER)
1. Implement the changes in THE EXACT ORDER specified in the plan.
2. Follow the "Refinist" (v0.1 -> v0.2) approach.
3. Add "Why-comments" to complex logic.

## Phase 4: Verification (CRITIC)
1. Run automated tests (if applicable).
2. Manually verify the changes (Browser, Logs, etc.).
3. **Calculate RepoReason Metrics** (ESV, MCL, DFI).
4. Create a **Walkthrough** (artifact) with proof of work (screenshots/code blocks).
// turbo
5. Use `notify_user` to signal completion and request final merge.
