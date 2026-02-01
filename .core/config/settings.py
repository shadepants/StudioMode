"""
Studio Mode - Centralized Configuration
========================================
Single source of truth for all configuration constants.
Import this module instead of defining constants inline.

Usage:
    from .core.config.settings import MEMORY_SERVER_URL, DEFAULT_MODEL
    # Or with relative import:
    from ..config.settings import MEMORY_SERVER_URL
"""

import os

# --- Server URLs ---
# Memory Server: Central state, tasks, and memory management
MEMORY_SERVER_URL = os.getenv("MEMORY_SERVER_URL", "http://127.0.0.1:8000")

# Agent Services
ENGINEER_SERVICE_URL = os.getenv("ENGINEER_SERVICE_URL", "http://127.0.0.1:8001")
CRITIC_SERVICE_URL = os.getenv("CRITIC_SERVICE_URL", "http://127.0.0.1:8002")
SCOUT_SERVICE_URL = os.getenv("SCOUT_SERVICE_URL", "http://127.0.0.1:8003")

# --- LLM Configuration ---
DEFAULT_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")
FALLBACK_MODEL = os.getenv("FALLBACK_MODEL", "groq/llama-3.1-8b-instant")
DEFAULT_TIMEOUT = int(os.getenv("AGENT_TIMEOUT", "120"))  # seconds

# --- Directories ---
WORKSPACE_DIR = os.path.abspath("./workspace")
OUTPUT_DIR = os.path.join(WORKSPACE_DIR, "agent_output")
INCOMING_DIR = os.path.join(WORKSPACE_DIR, "incoming")
PROCESSED_DIR = os.path.join(WORKSPACE_DIR, "processed")
DOCS_DIR = os.path.abspath("./docs")

# --- Database Paths ---
DB_URI = os.path.abspath("./.core/memory/lancedb")
SQLITE_DB = os.path.abspath("./.core/memory/tasks.db")

# --- API Keys (optional) ---
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "")
SERP_API_KEY = os.getenv("SERP_API_KEY", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

# --- Governor Settings ---
MAX_LLM_CALLS_PER_MINUTE = int(os.getenv("GOVERNOR_LLM_RATE", "30"))
MAX_FILE_OPS_PER_MINUTE = int(os.getenv("GOVERNOR_FILE_RATE", "60"))
GOVERNOR_TPM_LIMIT = int(os.getenv("GOVERNOR_TPM_LIMIT", "40000"))
ESCALATION_THRESHOLD = float(os.getenv("GOVERNOR_ESCALATION_THRESHOLD", "0.7"))

# --- Polling / Timing ---
DEFAULT_POLL_INTERVAL = 10  # seconds
HEARTBEAT_TIMEOUT = 60  # seconds

# --- Vector Store ---
EMBEDDING_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
SYNC_INTERVAL = 60  # Seconds between doc syncs
BUFFER_SIZE = 5     # Auto-flush memory buffer after N items
DECAY_RATE = 0.0001 # OpenMemory decay factor

# --- Context Gathering (Phase 3) ---
CONTEXT_MAX_TOKENS = int(os.getenv("CONTEXT_MAX_TOKENS", "2000"))
VECTOR_SIMILARITY_THRESHOLD = float(os.getenv("VECTOR_SIMILARITY_THRESHOLD", "0.7"))
VECTOR_SEARCH_LIMIT = int(os.getenv("VECTOR_SEARCH_LIMIT", "5"))
MAX_RELATED_FILES = int(os.getenv("MAX_RELATED_FILES", "3"))

# --- Refinement (Phase 3) ---
MAX_REVISION_ITERATIONS = int(os.getenv("MAX_REVISION_ITERATIONS", "3"))
REVISION_TIMEOUT = int(os.getenv("REVISION_TIMEOUT", "120"))

# --- Error Handling (Phase 3) ---
RETRY_MAX_ATTEMPTS = int(os.getenv("RETRY_MAX_ATTEMPTS", "5"))
RETRY_BACKOFF_BASE = float(os.getenv("RETRY_BACKOFF_BASE", "1.0"))
CIRCUIT_BREAKER_THRESHOLD = int(os.getenv("CIRCUIT_BREAKER_THRESHOLD", "3"))
CIRCUIT_BREAKER_TIMEOUT = int(os.getenv("CIRCUIT_BREAKER_TIMEOUT", "30"))

# --- Multi-File Operations (Phase 3) ---
MAX_FILES_PER_TASK = int(os.getenv("MAX_FILES_PER_TASK", "5"))
FILE_OPERATION_TIMEOUT = int(os.getenv("FILE_OPERATION_TIMEOUT", "2"))

# --- Feature Flags (Phase 3) ---
# Enable/disable Phase 3 features independently for safe rollout

# Controls whether Engineer Service gathers context from vector memory and existing codebase
# before code generation. When disabled, generation uses only task description.
ENABLE_CONTEXT_GATHERING = os.getenv("ENABLE_CONTEXT_GATHERING", "true").lower() in ("true", "1", "yes")

# Controls whether Engineer Service uses the refinement loop to iteratively improve code
# based on Critic feedback. When disabled, code is submitted once without revision.
ENABLE_REFINEMENT_LOOP = os.getenv("ENABLE_REFINEMENT_LOOP", "true").lower() in ("true", "1", "yes")

# Controls whether Engineer Service can generate multiple files in a single task.
# When disabled, only single-file generation is allowed (safer for initial rollout).
ENABLE_MULTI_FILE = os.getenv("ENABLE_MULTI_FILE", "false").lower() in ("true", "1", "yes")
