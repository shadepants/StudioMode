# Phase 4: Optimization & Critic Intelligence Upgrade

**Status:** DRAFT
**Objective:** Elevate the "Critic Agent" from a simple linter to an architectural validator by implementing the **RepoReason** metrics defined in `GOVERNED_HIVE_SPEC_v2.1.md`. Additionally, optimize system performance and verify the full HITL (Human-in-the-Loop) workflow.

---

## 1. Core Objectives

### A. Critic Agent "Brain Upgrade" (RepoReason)
Transform `critic_service.py` to calculate and enforce the following metrics during the `REVIEW` phase:

1.  **ESV (Effective Sliced Volume):**
    *   *Goal:* Prevent "Context Overload".
    *   *Implementation:* Measure the number of lines of code (LOC) in the file(s) being modified vs. the number of lines changed.
    *   *Threshold:* Warn if context > 2,000 LOC.

2.  **MCL (Mutation Chain Length):**
    *   *Goal:* Prevent "State Drift" (hallucinating unnecessary steps).
    *   *Implementation:* Track the number of discrete changes/steps proposed in the `plan.md` vs. actual code changes.
    *   *Threshold:* Fail if steps > 5 (indicates complexity explosion).

3.  **DFI (Dependency Fan-in):**
    *   *Goal:* Prevent "Cognitive Crush" (breaking unknown dependents).
    *   *Implementation:* Use AST (Abstract Syntax Tree) parsing to count imports and references to the modified symbols.
    *   *Threshold:* Warn if impacted files > 5.

### B. Integration Test Harness ("The Gauntlet")
Create a robust integration test suite that moves beyond mocks:
*   **`tests/test_phase4_gauntlet.py`:** A full end-to-end test.
*   **Scenario:**
    1.  Submit a "Bad Code" payload (violates metrics).
    2.  Verify Critic rejects it and requests refinement.
    3.  Submit "Good Code".
    4.  Verify Governor pauses for User Approval (simulated).
    5.  Verify Merge.

### C. System Optimization
*   **Librarian:** optimize file polling to reduce CPU usage.
*   **Orchestrator:** Ensure clean state transitions and error recovery.

---

## 2. Implementation Plan

### Step 1: AST Analysis Module
*   Create `.core/lib/static_analysis.py`.
*   Implement `Class DependencyGraph` using Python's `ast` module.
*   Implement `calculate_metrics(file_path, code_content)`.

### Step 2: Critic Service Upgrade
*   Modify `.core/services/critic_service.py`.
*   Integrate `static_analysis.py`.
*   Update `review_task()` to return a structured JSON report including metrics.

### Step 3: The Gauntlet (Testing)
*   Create the test file.
*   Run the test suite to verify the new rejection logic.

### Step 4: Documentation & Finalize
*   Update `vizvibe.mmd` to "Phase 4: In Progress".
*   Update `PROJECT_HISTORY.md`.

---

## 3. Success Criteria
*   [ ] `critic_service.py` successfully calculates DFI for a sample Python file.
*   [ ] "Bad Code" submission triggers a `REJECT` state in the Hive.
*   [ ] All existing tests pass.
