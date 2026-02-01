# Phase 6: Autonomous Hardening

**Status:** PROPOSED
**Objective:** Replace the "training wheels" (mocks) in the core orchestration loop with real, metric-driven governance, and implement resource tracking to prevent runaway costs.

---

## 1. The Critical Gap
While Phase 4 upgraded the **Critic Agent** to calculate advanced metrics (RepoReason), and Phase 5 delivered the **UI**, the **Refinement Loop** (`.core/lib/refinement_loop.py`) is still using a **mocked** interface for the Critic.

**Current State:**
```python
# .core/lib/refinement_loop.py
# Mock review result for now
review_result = { "status": "pass", ... }
```
**Consequence:** The Engineer Agent never actually receives the Critic's feedback. The "Governed Hive" is currently ungoverned in practice.

---

## 2. Core Objectives

### A. Connect the Brain (Refinement Loop)
*   **Action:** Rewrite `_submit_to_critic` in `RefinementLoop`.
*   **Logic:**
    1.  Create `REVIEW` task in Memory.
    2.  Poll Memory for `claimed_by: critic` -> `status: completed/failed`.
    3.  Retrieve the *actual* JSON payload from the completed task.
    4.  Pass this payload (with ESV/DFI metrics) back to the Engineer.

### B. Resource Governor (Task 17)
*   **Context:** Kiro Audit identified "Task 17" as a missing critical component.
*   **Action:** Implement `ResourceGovernor` class.
*   **Features:**
    *   Track Token Usage per Agent.
    *   Track File I/O operations.
    *   Enforce "Budget Caps" (e.g., stop if > 1M tokens/session).

### C. Operational Polish
*   **Feature Flag:** Add `--headless` argument to `start_hive.ps1` to run without the UI (useful for CI/CD or low-resource envs).

### D. HITL Interface (Studio Governor)
*   **Objective:** Visual control for "Human-in-the-Loop" gates.
*   **Features:**
    *   **Approval Queue:** Distinct UI for tasks in `review` or `needs_user_input`.
    *   **Action Buttons:** `APPROVE` / `REJECT` buttons that send API calls to resolve the task.

---

## 3. Implementation Plan

### Step 1: Refinement Loop Upgrade
*   Modify `.core/lib/refinement_loop.py`.
*   Replace `asyncio.sleep(2)` with a `poll_task_completion` loop.

### Step 2: Resource Governor
*   Create `.core/lib/resource_governor.py`.
*   Integrate into `BaseAgentService`.

### Step 3: Verification
*   Run "The Gauntlet" (Phase 4 test) *through the Orchestrator* to ensure the full loop rejects bad code.

### Step 4: Frontend HITL
*   Update `TaskBoard.tsx` to handle `review` status.
*   Implement `api.approveTask(taskId)` and `api.rejectTask(taskId)`.

---

## 4. Success Criteria
*   [ ] The Engineer automatically refines code when the Critic detects > 5 imports (DFI violation).
*   [ ] System halts if token budget is exceeded.
*   [ ] User can click "Approve" in UI to advance a task from `review` to `completed`.
