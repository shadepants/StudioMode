# Phase 5: Production Polish & UI Integration

**Status:** DRAFT
**Objective:** Finalize the "Studio Mode" experience by integrating the `studio-governor` (Flight Deck) UI with the backend services and providing a unified startup sequence.

---

## 1. Core Objectives

### A. Frontend Integration ("The Flight Deck")
*   **Setup:** Ensure `studio-governor` dependencies are installed.
*   **Verify:** Ensure the React application builds without TypeScript errors.
*   **Connect:** Verify that the UI successfully polls the `http://localhost:8000` backend.

### B. Unified Launch Sequence
*   **Script:** Update `start_hive.ps1` to include the frontend service.
*   **Experience:** One click to start the Brain (Python), the Pulse (Orchestrator), and the Face (React UI).

### C. Documentation & Artifacts
*   **Quick Start:** Update guides to reflect the new UI access point (`http://localhost:5173`).
*   **Architecture:** Finalize the system diagram to show the UI layer.

---

## 2. Implementation Steps

### Step 1: Frontend Prep
*   Run `npm install` in `studio-governor/`.
*   Run `npm run build` to verify type safety.

### Step 2: Launcher Update
*   Modify `start_hive.ps1`:
    *   Add check for `node`.
    *   Add background process for `npm run dev` in `studio-governor/`.
    *   Log UI output to `logs/governor_ui.log`.

### Step 3: Validation
*   Launch the full stack.
*   Open browser to `http://localhost:5173`.
*   Confirm "System State" is Online.
*   Confirm "Agent Feed" shows real-time logs.

### Step 4: Final Polish
*   Update `vizvibe.mmd` to "Phase 5: In Progress".
*   Archive this plan.

---

## 3. Success Criteria
*   [ ] `start_hive.ps1` launches all 4 components (Memory, Agents, Orchestrator, UI).
*   [ ] UI shows "ONLINE" status without manual refresh.
*   [ ] No console errors in the browser.
