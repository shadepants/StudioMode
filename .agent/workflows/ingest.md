---
description: Ingest research or code patterns into the Studio Mode memory.
---

# Workflow: Research Ingestion

Use this when you need to "harvest" technical patterns from external repositories or documentation.

## 1. Preparation
1. Identify the source (URL or local path).
2. Create a folder in `workspace/incoming/` for the raw data.

## 2. Extraction
1. Copy relevant files or snippets to `workspace/incoming/`.
2. The **Librarian Service** should auto-detect and index these.
3. Check `logs/librarian.log` to verify ingestion.

## 3. Distillation (Omniscient Auteur style)
1. Query the `memory_server` for a "summary" of the new data.
2. Create a "Distilled Brief" in `docs/library/` summarizing the core patterns.
3. Tag the brief with relevant categories (e.g., `feature:auth`, `ui:glassmorphism`).

## 4. Verification
1. Run a test query against `memory_server` to ensure the patterns are searchable.
```bash
# Example
curl -X POST "http://localhost:8000/memory/query" -H "Content-Type: application/json" -d '{"text": "authentication patterns", "limit": 3}'
```
