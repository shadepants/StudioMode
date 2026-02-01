---
name: RepoReason Metrics
description: Objective quality metrics for task verification.
---

# RepoReason Metrics: Verification Protocol

The Critic Agent (and you, during self-verification) must apply these metrics to ensure the "Cognitive Load" of the system remains manageable.

## 1. ESV (Effective Sliced Volume)
- **Definition**: The number of lines of code you must read/understand to complete the task.
- **Threshold**: **Fail if > 2,000 LOC**.
- **Mitigation**: Decompose the task into smaller sub-tasks.

## 2. MCL (Mutation Chain Length)
- **Definition**: The number of sequential, dependent changes required.
- **Example**: File A depends on B, which depends on C. Changing A, B, and C is a chain of 3.
- **Threshold**: **Fail if > 5 Steps**.
- **Mitigation**: Refactor to decouple components or simplify the logic flow.

## 3. DFI (Dependency Fan-in)
- **Definition**: The number of external files/modules that impact the current target.
- **Threshold**: **Fail if > 5 Dependencies**.
- **Mitigation**: Use "Sealing" (Abstracting the dependencies behind a single interface).

## 4. Reporting
When completing a task, include a "Metric Snapshot" in your walkthrough:
```yaml
Metrics:
  ESV: 450 lines
  MCL: 2 steps
  DFI: 3 files
  Status: PASS
```
