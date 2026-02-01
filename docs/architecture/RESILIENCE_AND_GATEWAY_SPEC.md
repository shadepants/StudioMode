# Resilience & Gateway Architecture Spec (Phase 8)

**Status:** Draft
**Date:** 2026-01-31
**Phase:** 8 (Resilience) & 7 (Gateway)

## 1. Overview
This document defines the architectural upgrade required to support "The Hive Gateway" (a multi-client integration layer) while robustly handling the "Quota Wall" through advanced resilience patterns.

The goal is to transform the Hive from a **fragile, single-loop poller** into a **hardened, multi-tenant service** capable of handling request spikes from Kiro, MCP, or Webhooks without crashing or getting rate-limited.

## 2. The Resilience Layer (Phase 8)

We will implement the "Senior-Level Shifts" pattern to handle API constraints.

### 2.1 Jittered Exponential Backoff
**Problem:** Currently, agents retry immediately or with fixed sleeps (`sleep(5)`), causing "thundering herd" issues and triggering spam filters.
**Solution:**
- Replace static sleeps with a `BackoffStrategy` class.
- Formula: `sleep_time = min(cap, base * 2 ** attempt) + random_jitter`.
- **Location:** `.core/lib/resilience.py` (New module).
- **Usage:** Wrap all `litellm` calls in `autonomous_agent.py` and `generation_engine.py`.

### 2.2 Token-Aware Orchestration (The "Gas Gauge")
**Problem:** We only check call frequency (`MAX_LLM_CALLS_PER_MINUTE`), ignoring token usage limits (TPM).
**Solution:**
- Enhance `ResourceGovernor` to track `token_bucket`.
- **Pre-Flight Check:** Before sending a prompt, estimate tokens (`len(text)/4`). If `current + estimate > bucket`, wait.
- **Header Sync:** After every request, parse `x-ratelimit-remaining-tokens` (if available) to sync the local bucket.

### 2.3 Provider Failover (Circuit Breaker)
**Problem:** If `gpt-4o-mini` goes down or hits a hard limit, the agent dies.
**Solution:**
- Configure `litellm` router or implement a simple failover list.
- **Primary:** `gpt-4o-mini`
- **Fallback 1:** `groq/llama-3.1-8b-instant` (Fast, Cheap)
- **Fallback 2:** `local/llama-3` (If Ollama available)
- **Logic:** If `RateLimitError` or `ServiceUnavailable` occurs -> Log warning -> Switch provider -> Retry.

## 3. The Hive Gateway (Phase 7 Refactor)

We are moving from "Kiro Integration" to "Universal Gateway".

### 3.1 Gateway Architecture
Instead of hardcoding Kiro logic, we introduce an **Adapter Pattern**.

```mermaid
flowchart LR
    Client[Kiro / MCP / Web] --> Adapter[Gateway Adapter]
    Adapter -->|Standard Task| Memory[Memory Server]
    Memory -->|Polling| Agent[Agent]
    Agent -->|Result| Memory
    Memory -->|Event/Callback| Adapter
    Adapter -->|Native Response| Client
```

### 3.2 Kiro "Direct Connect" (First Implementation)
We will keep the immediate goal of Phase 7:
- Build `kiro_adapter.py` inside `.core/integrations/`.
- It will expose a simplified endpoint that Kiro can hit.
- It will translate Kiro's JSON schema to our `TaskCreateRequest`.

### 3.3 Multi-Tenancy Resilience
With multiple input sources (Gateway), resilience becomes critical.
- **Per-Adapter Limits:** The Governor must track usage *per integration source* (e.g., Kiro gets 50% of TPM, MCP gets 30%).
- **Queue Separation:** (Future) Priority queues so Kiro tasks don't block internal Hive tasks.

## 4. Implementation Plan

### Step 1: Resilience Primitives (Phase 8 - IMMEDIATE)
1. Create `.core/lib/resilience.py` with `BackoffStrategy` and `CircuitBreaker`.
2. Update `ResourceGovernor` to support token bucket tracking.
3. Refactor `GenerationEngine` to use these new primitives.

### Step 2: Gateway Foundation (Phase 7 - PARALLEL)
1. Create `.core/integrations/base_adapter.py`.
2. Implement `kiro_adapter.py` (Direct Connect).
3. Expose Gateway endpoints in `memory_server.py`.

## 5. Success Metrics
- **Zero 429 Errors:** No rate limit exceptions bubble up to the agent logic.
- **Failover Verification:** System successfully switches to Groq when OpenAI simulates a failure.
- **Kiro Handshake:** Successfully receive a task from Kiro and return a result.
