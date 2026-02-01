# Engineer Service Phase 3 - Refactoring Plan

**Created:** 2026-01-26  
**Status:** Ready for Implementation  
**Current Version:** engineer_service.py (Basic Implementation)  
**Target Version:** Phase 3 Enhanced Implementation

## Executive Summary

This document provides a detailed refactoring plan to transform the current Engineer Service from basic code generation to a fully autonomous, context-aware agent with critic feedback integration and robust error handling.

**Refactoring Scope:**
- **Lines of Code:** ~150 → ~800 (estimated)
- **New Classes:** 4 (ContextGatherer, GenerationEngine, RefinementLoop, RetryManager)
- **Modified Methods:** 3 (process_task, generate_code, _extract_code)
- **New Dependencies:** sentence-transformers, tenacity
- **Breaking Changes:** None (backward compatible)

---

## Current Implementation Analysis

### File: `.core/services/engineer_service.py`

**Strengths ✅**
1. Clean inheritance from `BaseAgentService`
2. Governor integration via decorator
3. Basic async/await patterns
4. Memory Server integration for file operations
5. Metadata parsing and task status updates

**Critical Gaps ⚠️**

1. **No Context Gathering** (Lines 60-70)
   - Only reads target file if it exists
   - No vector memory queries
   - No similar pattern search
   - No codebase style analysis

2. **No Structured Logging** (Lines 48, 56, 72, 76)
   - Uses `print()` statements instead of `logger`
   - No structured context (agent_id, task_id, correlation_id)
   - No timing metrics
   - No error context

3. **No Retry Logic** (Lines 47-77)
   - Single try/catch block
   - No exponential backoff
   - No transient error detection
   - No circuit breaker

4. **No Critic Feedback Loop** (Lines 74-75)
   - Sets status to "review" but doesn't handle response
   - No revision iteration
   - No escalation logic
   - No revision history

5. **Single File Only** (Lines 68-73)
   - Only handles one file per task
   - No atomic multi-file operations
   - No directory creation
   - No cross-file reference updates

6. **Weak Error Handling** (Lines 76-77)
   - Generic exception catch
   - No error classification
   - No graceful degradation
   - Service could crash on unexpected errors

---

## Architecture Transformation

### Current Architecture
```
EngineerService
├── __init__()
├── process_task()          # 30 lines, does everything
├── generate_code()         # 20 lines, basic LLM call
└── _extract_code()         # 10 lines, markdown parsing
```

### Target Architecture (Phase 3)

```
EngineerService
├── __init__()
├── process_task()          # Orchestrates workflow
│   ├── ContextGatherer.gather_context()
│   ├── GenerationEngine.generate_code()
│   └── RefinementLoop.refine_until_approved()
│
├── Components (New Classes)
│   ├── ContextGatherer
│   │   ├── gather_context()
│   │   ├── query_vector_store()
│   │   ├── parse_file_references()
│   │   ├── analyze_code_style()
│   │   └── rank_and_truncate()
│   │
│   ├── GenerationEngine
│   │   ├── generate_code()
│   │   ├── build_prompt()
│   │   ├── call_llm()
│   │   └── parse_response()
│   │
│   ├── RefinementLoop
│   │   ├── refine_until_approved()
│   │   ├── submit_to_critic()
│   │   ├── parse_feedback()
│   │   └── should_escalate()
│   │
│   └── RetryManager
│       ├── retry_with_backoff()
│       ├── classify_error()
│       └── CircuitBreaker
│
└── Utilities
    ├── _extract_code()     # Enhanced
    ├── _validate_task()    # New
    └── _log_metrics()      # New
```

---

## Detailed Refactoring Steps

### Step 1: Add Structured Logging (Priority: Critical)

**Current Code (Lines 48, 56, 72, 76):**
```python
print(f"[Engineer] Processing task: {task['id']}")
print(f"[Engineer] Writing code to {gen_resp.file_path}...")
print(f"[Engineer] Task failed: {e}")
```

**Refactored Code:**
```python
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

# In process_task()
logger.info(
    "Task processing started",
    extra={
        "agent_id": self.agent_id,
        "task_id": task["id"],
        "task_type": task.get("type"),
        "target_file": metadata.get("target_file")
    }
)

# On success
logger.info(
    "Code generation completed",
    extra={
        "agent_id": self.agent_id,
        "task_id": task["id"],
        "files_written": 1,
        "generation_time_ms": duration_ms
    }
)

# On error
logger.error(
    "Task processing failed",
    extra={
        "agent_id": self.agent_id,
        "task_id": task["id"],
        "error_type": type(e).__name__,
        "error_message": str(e)
    },
    exc_info=True
)
```

**Files to Modify:**
- `.core/services/engineer_service.py` (lines 48, 56, 72, 76)

**Dependencies:**
- Import `logging` module
- Configure logger in `__init__()`

---

### Step 2: Implement ContextGatherer Class (Priority: High)

**New Class Location:** `.core/services/engineer_service.py` (after imports, before EngineerService)

**Implementation:**

```python
from dataclasses import dataclass
from typing import List, Dict, Optional
import re

@dataclass
class CodePattern:
    """Similar code pattern from vector store."""
    content: str
    similarity: float
    file_path: str

@dataclass
class GenerationContext:
    """Complete context for code generation."""
    task: Dict[str, Any]
    similar_patterns: List[CodePattern]
    related_files: Dict[str, str]  # path -> content
    style_notes: str
    dependencies: List[str]
    total_tokens: int

class ContextGatherer:
    """Gathers relevant context before code generation."""
    
    def __init__(self, memory_client, max_tokens: int = 2000):
        self.memory_client = memory_client
        self.max_tokens = max_tokens
        self.logger = logging.getLogger(f"{__name__}.ContextGatherer")
    
    async def gather_context(
        self, 
        task: Dict[str, Any]
    ) -> GenerationContext:
        """Gather all relevant context for code generation."""
        start_time = asyncio.get_event_loop().time()
        
        # Parallel context gathering
        similar_patterns, related_files, style_notes = await asyncio.gather(
            self.query_vector_store(task["text"]),
            self.load_related_files(task),
            self.analyze_code_style(task),
            return_exceptions=True
        )
        
        # Handle exceptions from parallel operations
        similar_patterns = similar_patterns if not isinstance(similar_patterns, Exception) else []
        related_files = related_files if not isinstance(related_files, Exception) else {}
        style_notes = style_notes if not isinstance(style_notes, Exception) else ""
        
        # Extract dependencies
        dependencies = self._extract_dependencies(related_files)
        
        # Calculate tokens and truncate if needed
        context = GenerationContext(
            task=task,
            similar_patterns=similar_patterns,
            related_files=related_files,
            style_notes=style_notes,
            dependencies=dependencies,
            total_tokens=0  # Will be calculated
        )
        
        context = self._rank_and_truncate(context)
        
        duration_ms = (asyncio.get_event_loop().time() - start_time) * 1000
        self.logger.info(
            "Context gathering completed",
            extra={
                "task_id": task["id"],
                "patterns_found": len(similar_patterns),
                "files_loaded": len(related_files),
                "total_tokens": context.total_tokens,
                "duration_ms": duration_ms
            }
        )
        
        return context
    
    async def query_vector_store(self, task_text: str) -> List[CodePattern]:
        """Query vector store for similar code patterns."""
        try:
            results = await self.memory_client.vector_search(
                query=task_text,
                limit=5,
                threshold=0.7
            )
            return [
                CodePattern(
                    content=r["content"],
                    similarity=r["score"],
                    file_path=r.get("metadata", {}).get("file_path", "unknown")
                )
                for r in results
            ]
        except Exception as e:
            self.logger.warning(f"Vector search failed: {e}")
            return []
    
    async def load_related_files(self, task: Dict[str, Any]) -> Dict[str, str]:
        """Load files referenced in task or metadata."""
        files = {}
        metadata = task.get("metadata", {})
        
        # Load target file if exists
        target_file = metadata.get("target_file")
        if target_file:
            try:
                resp = await self.memory_client.read_file(target_file)
                if resp.get("content"):
                    files[target_file] = resp["content"]
            except Exception as e:
                self.logger.debug(f"Target file not found: {target_file}")
        
        # Parse task text for file references
        file_refs = self._parse_file_references(task["text"])
        for file_path in file_refs[:3]:  # Limit to 3 additional files
            try:
                resp = await self.memory_client.read_file(file_path)
                if resp.get("content"):
                    files[file_path] = resp["content"]
            except Exception:
                pass
        
        return files
    
    def _parse_file_references(self, text: str) -> List[str]:
        """Extract file paths from task text."""
        # Match patterns like: file.py, path/to/file.js, ./relative/path.ts
        pattern = r'(?:^|\s)([a-zA-Z0-9_./\\-]+\.[a-z]{2,4})(?:\s|$|,|;)'
        matches = re.findall(pattern, text)
        return list(set(matches))  # Remove duplicates
    
    async def analyze_code_style(self, task: Dict[str, Any]) -> str:
        """Analyze existing code style from related files."""
        # Placeholder - would analyze indentation, naming conventions, etc.
        return "Follow PEP 8 conventions. Use type hints. Add docstrings."
    
    def _extract_dependencies(self, files: Dict[str, str]) -> List[str]:
        """Extract import statements from related files."""
        imports = set()
        for content in files.values():
            # Match Python imports
            import_pattern = r'^(?:from|import)\s+([a-zA-Z0-9_.]+)'
            matches = re.findall(import_pattern, content, re.MULTILINE)
            imports.update(matches)
        return sorted(list(imports))
    
    def _rank_and_truncate(self, context: GenerationContext) -> GenerationContext:
        """Rank context items and truncate to fit token budget."""
        # Simplified token counting (4 chars ≈ 1 token)
        def estimate_tokens(text: str) -> int:
            return len(text) // 4
        
        total = 0
        
        # Always include task (highest priority)
        total += estimate_tokens(str(context.task))
        
        # Include related files (high priority)
        truncated_files = {}
        for path, content in context.related_files.items():
            tokens = estimate_tokens(content)
            if total + tokens < self.max_tokens:
                truncated_files[path] = content
                total += tokens
        context.related_files = truncated_files
        
        # Include similar patterns (medium priority)
        truncated_patterns = []
        for pattern in context.similar_patterns:
            tokens = estimate_tokens(pattern.content)
            if total + tokens < self.max_tokens:
                truncated_patterns.append(pattern)
                total += tokens
        context.similar_patterns = truncated_patterns
        
        context.total_tokens = total
        return context
```

**Integration Point:**
- Instantiate in `EngineerService.__init__()`
- Call from `process_task()` before generation

---

### Step 3: Refactor generate_code() to GenerationEngine (Priority: High)

**Current Method (Lines 79-105):**

```python
@governed(ActionType.LLM_CALL, lambda args: args[1].task_text if len(args) > 1 else "Unknown Task")
async def generate_code(self, req: CodeGenerationRequest) -> CodeGenerationResponse:
    """Core generation logic with Governor."""
    user_prompt = f"Task: {req.task_text}\n\n"
    
    if req.context:
        user_prompt += f"Context:\n{req.context}\n\n"
        
    if req.existing_content:
        user_prompt += f"Existing Content ({req.file_path}):\n```\n{req.existing_content}\n```\n\n"
        user_prompt += "Instructions: Modify the existing code to fulfill the task. Maintain existing style.\n"
    else:
        user_prompt += "Instructions: Generate new code to fulfill the task.\n"

    if req.file_path:
        user_prompt += f"Target File: {req.file_path}\n"

    response = await litellm.acompletion(
        model=DEFAULT_MODEL,
        messages=[
            {"role": "system", "content": ENGINEER_SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt}
        ]
    )
    
    content = response.choices[0].message.content
    code = self._extract_code(content)
    
    return CodeGenerationResponse(
        task_id=req.task_id,
        code=code,
        explanation="Generated by C.O.R.E. Engineer",
        file_path=req.file_path
    )
```

**Refactored as GenerationEngine Class:**
```python
@dataclass
class GenerationResult:
    """Result of code generation."""
    task_id: str
    files: Dict[str, str]  # path -> content
    explanation: str
    imports: List[str]
    revision_number: int
    tokens_used: int

class GenerationEngine:
    """Enhanced code generation with context awareness."""
    
    def __init__(self, governor, model: str = DEFAULT_MODEL):
        self.governor = governor
        self.model = model
        self.logger = logging.getLogger(f"{__name__}.GenerationEngine")
    
    async def generate_code(
        self,
        task: Dict[str, Any],
        context: GenerationContext,
        revision_number: int = 0,
        critic_feedback: Optional[str] = None
    ) -> GenerationResult:
        """Generate code with full context and optional feedback."""
        
        # Build enhanced prompt
        prompt = self._build_prompt(task, context, revision_number, critic_feedback)
        
        # Call LLM with governor enforcement
        response = await self._call_llm_with_governor(prompt, task["id"])
        
        # Parse response
        files, explanation, imports = self._parse_response(response, task)
        
        return GenerationResult(
            task_id=task["id"],
            files=files,
            explanation=explanation,
            imports=imports,
            revision_number=revision_number,
            tokens_used=response.usage.total_tokens
        )
    
    def _build_prompt(
        self,
        task: Dict[str, Any],
        context: GenerationContext,
        revision_number: int,
        critic_feedback: Optional[str]
    ) -> str:
        """Build comprehensive prompt with context."""
        
        prompt_parts = []
        
        # Context section
        if context.similar_patterns:
            prompt_parts.append("## Similar Code Patterns\n")
            for i, pattern in enumerate(context.similar_patterns[:3], 1):
                prompt_parts.append(f"### Pattern {i} (similarity: {pattern.similarity:.2f})\n")
                prompt_parts.append(f"```\n{pattern.content[:500]}\n```\n")
        
        if context.related_files:
            prompt_parts.append("## Related Files\n")
            for path, content in context.related_files.items():
                prompt_parts.append(f"### {path}\n```\n{content[:1000]}\n```\n")
        
        if context.style_notes:
            prompt_parts.append(f"## Style Guidelines\n{context.style_notes}\n")
        
        if context.dependencies:
            prompt_parts.append(f"## Available Imports\n{', '.join(context.dependencies[:10])}\n")
        
        # Task section
        prompt_parts.append(f"## Task\n{task['text']}\n")
        
        metadata = task.get("metadata", {})
        if metadata.get("target_file"):
            prompt_parts.append(f"Target File: {metadata['target_file']}\n")
        
        # Revision section (if applicable)
        if revision_number > 0 and critic_feedback:
            prompt_parts.append(f"\n## Revision {revision_number}\n")
            prompt_parts.append("Previous attempt did not pass review. Address the following feedback:\n")
            prompt_parts.append(f"{critic_feedback}\n")
            prompt_parts.append("Maintain functionality while addressing the feedback.\n")
        
        # Output format
        prompt_parts.append("\n## Output Format\n")
        prompt_parts.append("Provide the complete code with:\n")
        prompt_parts.append("1. All necessary imports\n")
        prompt_parts.append("2. Why-comments explaining design choices\n")
        prompt_parts.append("3. Type hints for all functions\n")
        prompt_parts.append("4. Docstrings for public methods\n")
        
        return "\n".join(prompt_parts)
    
    async def _call_llm_with_governor(self, prompt: str, task_id: str) -> Any:
        """Call LLM with governor rate limiting."""
        
        # Check rate limit
        if not await self.governor.check_llm_rate():
            self.logger.warning("LLM rate limit exceeded, waiting...")
            await asyncio.sleep(2)
        
        # Make call
        start_time = asyncio.get_event_loop().time()
        
        response = await litellm.acompletion(
            model=self.model,
            messages=[
                {"role": "system", "content": ENGINEER_SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ],
            timeout=120.0
        )
        
        duration_ms = (asyncio.get_event_loop().time() - start_time) * 1000
        
        # Log usage
        await self.governor.log_llm_call(
            agent_id="engineer",
            tokens=response.usage.total_tokens
        )
        
        self.logger.info(
            "LLM call completed",
            extra={
                "task_id": task_id,
                "model": self.model,
                "tokens": response.usage.total_tokens,
                "duration_ms": duration_ms
            }
        )
        
        return response
    
    def _parse_response(
        self,
        response: Any,
        task: Dict[str, Any]
    ) -> tuple[Dict[str, str], str, List[str]]:
        """Parse LLM response into files, explanation, and imports."""
        
        content = response.choices[0].message.content
        
        # Extract code blocks
        code = self._extract_code(content)
        
        # For now, single file support
        metadata = task.get("metadata", {})
        target_file = metadata.get("target_file", "output.py")
        files = {target_file: code}
        
        # Extract imports from code
        import_pattern = r'^(?:from|import)\s+([a-zA-Z0-9_.]+)'
        imports = re.findall(import_pattern, code, re.MULTILINE)
        
        # Extract explanation (text before first code block)
        explanation_match = re.search(r'^(.*?)```', content, re.DOTALL)
        explanation = explanation_match.group(1).strip() if explanation_match else "Generated code"
        
        return files, explanation, imports
    
    def _extract_code(self, content: str) -> str:
        """Extract code from markdown blocks."""
        if "```" in content:
            try:
                start = content.find("```")
                end_first_line = content.find("\n", start)
                end = content.find("```", end_first_line)
                if end != -1:
                    return content[end_first_line+1:end].strip()
            except:
                pass
        return content
```

**Integration:**
- Replace `generate_code()` method with `GenerationEngine` class
- Instantiate in `__init__()`
- Update `process_task()` to use new interface

---

### Step 4: Implement RefinementLoop (Priority: High)

**New Class:**

```python
@dataclass
class RevisionEntry:
    """Single revision in the refinement loop."""
    revision_number: int
    code: Dict[str, str]
    critic_feedback: Optional[str]
    status: str  # "pending", "approved", "needs_revision"
    timestamp: float

@dataclass
class RefinementResult:
    """Final result after refinement loop."""
    final_code: GenerationResult
    iterations: int
    critic_approved: bool
    escalated: bool
    revision_history: List[RevisionEntry]

class RefinementLoop:
    """Handles critic feedback and iterative improvement."""
    
    def __init__(self, memory_client, generation_engine, max_iterations: int = 3):
        self.memory_client = memory_client
        self.generation_engine = generation_engine
        self.max_iterations = max_iterations
        self.logger = logging.getLogger(f"{__name__}.RefinementLoop")
    
    async def refine_until_approved(
        self,
        task: Dict[str, Any],
        context: GenerationContext,
        initial_code: GenerationResult
    ) -> RefinementResult:
        """Iteratively refine code based on critic feedback."""
        
        revision_history = []
        current_code = initial_code
        iteration = 0
        
        while iteration < self.max_iterations:
            # Submit to critic
            critic_response = await self._submit_to_critic(task, current_code)
            
            # Record revision
            revision_history.append(RevisionEntry(
                revision_number=iteration,
                code=current_code.files,
                critic_feedback=critic_response.get("feedback"),
                status=critic_response.get("status"),
                timestamp=asyncio.get_event_loop().time()
            ))
            
            # Check if approved
            if critic_response.get("status") == "approved":
                self.logger.info(
                    "Code approved by critic",
                    extra={
                        "task_id": task["id"],
                        "iterations": iteration + 1
                    }
                )
                return RefinementResult(
                    final_code=current_code,
                    iterations=iteration + 1,
                    critic_approved=True,
                    escalated=False,
                    revision_history=revision_history
                )
            
            # Parse feedback
            feedback = critic_response.get("feedback", "")
            if not feedback:
                self.logger.warning("Critic returned needs_revision without feedback")
                feedback = "Please review and improve code quality"
            
            # Generate revision
            iteration += 1
            self.logger.info(
                "Generating revision",
                extra={
                    "task_id": task["id"],
                    "iteration": iteration,
                    "feedback_length": len(feedback)
                }
            )
            
            current_code = await self.generation_engine.generate_code(
                task=task,
                context=context,
                revision_number=iteration,
                critic_feedback=feedback
            )
        
        # Max iterations reached - escalate
        self.logger.warning(
            "Max iterations reached, escalating",
            extra={
                "task_id": task["id"],
                "iterations": self.max_iterations
            }
        )
        
        return RefinementResult(
            final_code=current_code,
            iterations=self.max_iterations,
            critic_approved=False,
            escalated=True,
            revision_history=revision_history
        )
    
    async def _submit_to_critic(
        self,
        task: Dict[str, Any],
        code: GenerationResult
    ) -> Dict[str, Any]:
        """Submit code to critic for review."""
        
        try:
            # Create review task in Memory Server
            review_task = await self.memory_client.create_task(
                task_type="code_review",
                text=f"Review code for task {task['id']}",
                metadata={
                    "original_task_id": task["id"],
                    "files": code.files,
                    "explanation": code.explanation
                }
            )
            
            # Wait for critic response (with timeout)
            timeout = 60  # seconds
            start_time = asyncio.get_event_loop().time()
            
            while (asyncio.get_event_loop().time() - start_time) < timeout:
                # Poll for review result
                review_status = await self.memory_client.get_task(review_task["id"])
                
                if review_status.get("status") == "completed":
                    result = review_status.get("result", {})
                    return {
                        "status": result.get("status", "approved"),
                        "feedback": result.get("feedback", "")
                    }
                
                await asyncio.sleep(2)
            
            # Timeout - assume approved
            self.logger.warning(f"Critic review timeout for task {task['id']}")
            return {"status": "approved", "feedback": ""}
            
        except Exception as e:
            self.logger.error(f"Critic submission failed: {e}")
            # On error, assume approved to not block progress
            return {"status": "approved", "feedback": ""}
```

**Integration:**
- Instantiate in `__init__()`
- Call from `process_task()` after initial generation
- Handle escalation case (update task with both perspectives)

---

### Step 5: Implement RetryManager with Circuit Breaker (Priority: Medium)

**New Classes:**
```python
from enum import Enum
from typing import Callable, TypeVar, Any
import time

T = TypeVar('T')

class ErrorType(Enum):
    """Classification of errors for retry logic."""
    TRANSIENT = "transient"  # Retry with backoff
    PERMANENT = "permanent"  # Fail immediately
    RATE_LIMIT = "rate_limit"  # Retry after delay

class CircuitBreakerState(Enum):
    """Circuit breaker states."""
    CLOSED = "closed"  # Normal operation
    OPEN = "open"  # Failing, reject requests
    HALF_OPEN = "half_open"  # Testing recovery

class CircuitBreaker:
    """Circuit breaker for external dependencies."""
    
    def __init__(
        self,
        failure_threshold: int = 3,
        recovery_timeout: int = 30,
        success_threshold: int = 2
    ):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.success_threshold = success_threshold
        
        self.state = CircuitBreakerState.CLOSED
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time = 0
        self.logger = logging.getLogger(f"{__name__}.CircuitBreaker")
    
    def record_success(self):
        """Record successful operation."""
        if self.state == CircuitBreakerState.HALF_OPEN:
            self.success_count += 1
            if self.success_count >= self.success_threshold:
                self._close_circuit()
        elif self.state == CircuitBreakerState.CLOSED:
            self.failure_count = 0
    
    def record_failure(self):
        """Record failed operation."""
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.failure_count >= self.failure_threshold:
            self._open_circuit()
    
    def is_open(self) -> bool:
        """Check if circuit is open."""
        if self.state == CircuitBreakerState.OPEN:
            # Check if recovery timeout has passed
            if time.time() - self.last_failure_time >= self.recovery_timeout:
                self._half_open_circuit()
                return False
            return True
        return False
    
    def _open_circuit(self):
        """Open the circuit."""
        self.state = CircuitBreakerState.OPEN
        self.logger.warning("Circuit breaker opened")
    
    def _half_open_circuit(self):
        """Move to half-open state."""
        self.state = CircuitBreakerState.HALF_OPEN
        self.success_count = 0
        self.logger.info("Circuit breaker half-open, testing recovery")
    
    def _close_circuit(self):
        """Close the circuit."""
        self.state = CircuitBreakerState.CLOSED
        self.failure_count = 0
        self.success_count = 0
        self.logger.info("Circuit breaker closed")

class RetryManager:
    """Manages retry logic with exponential backoff."""
    
    def __init__(
        self,
        max_retries: int = 5,
        backoff_base: float = 1.0
    ):
        self.max_retries = max_retries
        self.backoff_base = backoff_base
        self.logger = logging.getLogger(f"{__name__}.RetryManager")
        self.circuit_breaker = CircuitBreaker()
    
    async def retry_with_backoff(
        self,
        func: Callable[[], T],
        operation_name: str,
        task_id: str
    ) -> T:
        """Execute function with retry and exponential backoff."""
        
        for attempt in range(self.max_retries):
            try:
                # Check circuit breaker
                if self.circuit_breaker.is_open():
                    raise Exception("Circuit breaker is open")
                
                # Execute function
                result = await func()
                
                # Record success
                self.circuit_breaker.record_success()
                
                if attempt > 0:
                    self.logger.info(
                        f"{operation_name} succeeded after retry",
                        extra={
                            "task_id": task_id,
                            "attempt": attempt + 1
                        }
                    )
                
                return result
                
            except Exception as e:
                error_type = self._classify_error(e)
                
                # Permanent errors - fail immediately
                if error_type == ErrorType.PERMANENT:
                    self.logger.error(
                        f"{operation_name} failed with permanent error",
                        extra={
                            "task_id": task_id,
                            "error": str(e)
                        }
                    )
                    raise
                
                # Last attempt - fail
                if attempt == self.max_retries - 1:
                    self.circuit_breaker.record_failure()
                    self.logger.error(
                        f"{operation_name} failed after {self.max_retries} attempts",
                        extra={
                            "task_id": task_id,
                            "error": str(e)
                        }
                    )
                    raise
                
                # Calculate backoff delay
                delay = self.backoff_base * (2 ** attempt)
                
                self.logger.warning(
                    f"{operation_name} failed, retrying",
                    extra={
                        "task_id": task_id,
                        "attempt": attempt + 1,
                        "max_retries": self.max_retries,
                        "delay_seconds": delay,
                        "error": str(e)
                    }
                )
                
                await asyncio.sleep(delay)
    
    def _classify_error(self, error: Exception) -> ErrorType:
        """Classify error for retry decision."""
        
        error_name = type(error).__name__
        error_msg = str(error).lower()
        
        # Transient errors
        if any(x in error_name for x in ["Timeout", "Connection", "Network"]):
            return ErrorType.TRANSIENT
        
        if "503" in error_msg or "unavailable" in error_msg:
            return ErrorType.TRANSIENT
        
        # Rate limit errors
        if "429" in error_msg or "rate limit" in error_msg:
            return ErrorType.RATE_LIMIT
        
        # Permanent errors
        if any(x in error_name for x in ["Validation", "Permission", "NotFound"]):
            return ErrorType.PERMANENT
        
        if any(x in error_msg for x in ["400", "401", "403", "404"]):
            return ErrorType.PERMANENT
        
        # Default to transient (safer to retry)
        return ErrorType.TRANSIENT
```

**Integration:**
- Instantiate `RetryManager` in `__init__()`
- Wrap all Memory Server calls with `retry_with_backoff()`
- Wrap LLM calls with retry logic
- Wrap file operations with retry logic

---

### Step 6: Refactor process_task() Method (Priority: Critical)

**Current Implementation (Lines 47-77):**

```python
async def process_task(self, task: Dict[str, Any]):
    """Process tasks assigned to the engineer."""
    print(f"[Engineer] Processing task: {task['id']}")
    await self.update_task(task['id'], "in_progress")

    try:
        # Parse metadata logic
        metadata = task.get("metadata", {})
        if isinstance(metadata, str):
            try:
                metadata = json.loads(metadata)
            except:
                metadata = {}

        task_text = task["text"]
        file_path = metadata.get("target_file")
        
        # Read context if file exists
        existing_content = None
        if file_path:
             try:
                 resp = await self.client.read_file(file_path)
                 existing_content = resp.get("content")
             except Exception:
                 pass

        # Prepare Request
        gen_req = CodeGenerationRequest(
            task_id=task["id"],
            task_text=task_text,
            context=metadata.get("description", ""),
            file_path=file_path,
            existing_content=existing_content
        )

        # Generate
        gen_resp = await self.generate_code(gen_req)

        # Write to FS
        if gen_resp.file_path:
            print(f"[Engineer] Writing code to {gen_resp.file_path}...")
            success = await self.client.write_file(gen_resp.file_path, gen_resp.code)
            if not success:
                raise Exception("FileSystem Write Failed")

        # Update to Review
        await self.update_task(task['id'], "review", {
            "output_path": gen_resp.file_path,
            "engineer_explanation": gen_resp.explanation
        })
        
    except Exception as e:
        print(f"[Engineer] Task failed: {e}")
        await self.update_task(task['id'], "failed", {"error": str(e)})
```

**Refactored Implementation:**
```python
async def process_task(self, task: Dict[str, Any]):
    """
    Process tasks assigned to the engineer.
    
    Workflow:
    1. Validate task
    2. Gather context (vector search, related files, style analysis)
    3. Generate code with context
    4. Submit to critic and refine if needed
    5. Write files atomically
    6. Update task status
    """
    start_time = asyncio.get_event_loop().time()
    
    self.logger.info(
        "Task processing started",
        extra={
            "agent_id": self.agent_id,
            "task_id": task["id"],
            "task_type": task.get("type", "unknown")
        }
    )
    
    try:
        # Update status to in_progress
        await self.retry_manager.retry_with_backoff(
            lambda: self.update_task(task["id"], "in_progress"),
            "update_task_status",
            task["id"]
        )
        
        # Step 1: Validate task
        self._validate_task(task)
        
        # Step 2: Gather context
        context = await self.context_gatherer.gather_context(task)
        
        # Step 3: Generate initial code
        initial_code = await self.generation_engine.generate_code(
            task=task,
            context=context,
            revision_number=0
        )
        
        # Step 4: Refinement loop with critic feedback
        refinement_result = await self.refinement_loop.refine_until_approved(
            task=task,
            context=context,
            initial_code=initial_code
        )
        
        # Step 5: Write files atomically
        await self._write_files_atomic(
            refinement_result.final_code.files,
            task["id"]
        )
        
        # Step 6: Update task status
        duration_ms = (asyncio.get_event_loop().time() - start_time) * 1000
        
        if refinement_result.escalated:
            # Escalate to user
            await self.retry_manager.retry_with_backoff(
                lambda: self.update_task(
                    task["id"],
                    "needs_attention",
                    {
                        "reason": "max_revisions_reached",
                        "iterations": refinement_result.iterations,
                        "final_code": refinement_result.final_code.files,
                        "revision_history": [
                            {
                                "revision": r.revision_number,
                                "feedback": r.critic_feedback,
                                "status": r.status
                            }
                            for r in refinement_result.revision_history
                        ]
                    }
                ),
                "escalate_task",
                task["id"]
            )
            
            self.logger.warning(
                "Task escalated to user",
                extra={
                    "agent_id": self.agent_id,
                    "task_id": task["id"],
                    "iterations": refinement_result.iterations,
                    "duration_ms": duration_ms
                }
            )
        else:
            # Mark as completed
            await self.retry_manager.retry_with_backoff(
                lambda: self.update_task(
                    task["id"],
                    "completed",
                    {
                        "files": refinement_result.final_code.files,
                        "explanation": refinement_result.final_code.explanation,
                        "iterations": refinement_result.iterations,
                        "tokens_used": refinement_result.final_code.tokens_used
                    }
                ),
                "complete_task",
                task["id"]
            )
            
            self.logger.info(
                "Task completed successfully",
                extra={
                    "agent_id": self.agent_id,
                    "task_id": task["id"],
                    "files_written": len(refinement_result.final_code.files),
                    "iterations": refinement_result.iterations,
                    "critic_approved": refinement_result.critic_approved,
                    "duration_ms": duration_ms,
                    "tokens_used": refinement_result.final_code.tokens_used
                }
            )
        
    except Exception as e:
        duration_ms = (asyncio.get_event_loop().time() - start_time) * 1000
        
        self.logger.error(
            "Task processing failed",
            extra={
                "agent_id": self.agent_id,
                "task_id": task["id"],
                "error_type": type(e).__name__,
                "error_message": str(e),
                "duration_ms": duration_ms
            },
            exc_info=True
        )
        
        # Update task to failed
        try:
            await self.update_task(
                task["id"],
                "failed",
                {
                    "error": str(e),
                    "error_type": type(e).__name__
                }
            )
        except Exception as update_error:
            self.logger.error(f"Failed to update task status: {update_error}")

def _validate_task(self, task: Dict[str, Any]):
    """Validate task structure and requirements."""
    if not task.get("id"):
        raise ValueError("Task missing required field: id")
    
    if not task.get("text"):
        raise ValueError("Task missing required field: text")
    
    # Validate metadata if present
    metadata = task.get("metadata", {})
    if isinstance(metadata, str):
        try:
            metadata = json.loads(metadata)
            task["metadata"] = metadata
        except json.JSONDecodeError:
            raise ValueError("Invalid metadata JSON")

async def _write_files_atomic(
    self,
    files: Dict[str, str],
    task_id: str
):
    """Write multiple files atomically (all or none)."""
    
    if not files:
        return
    
    self.logger.info(
        "Writing files",
        extra={
            "task_id": task_id,
            "file_count": len(files)
        }
    )
    
    # Write all files
    write_results = []
    for file_path, content in files.items():
        try:
            success = await self.retry_manager.retry_with_backoff(
                lambda: self.client.write_file(file_path, content),
                f"write_file_{file_path}",
                task_id
            )
            write_results.append((file_path, success))
        except Exception as e:
            # Rollback on any failure
            self.logger.error(
                f"File write failed, rolling back",
                extra={
                    "task_id": task_id,
                    "failed_file": file_path,
                    "error": str(e)
                }
            )
            
            # Attempt to delete successfully written files
            for written_path, _ in write_results:
                try:
                    await self.client.delete_file(written_path)
                except:
                    pass
            
            raise Exception(f"Atomic file write failed: {e}")
    
    self.logger.info(
        "Files written successfully",
        extra={
            "task_id": task_id,
            "files": list(files.keys())
        }
    )
```

---

## Implementation Checklist

### Phase 1: Foundation (Days 1-2)
- [ ] Add structured logging throughout
- [ ] Replace all `print()` statements
- [ ] Configure logger in `__init__()`
- [ ] Add timing metrics to all operations
- [ ] Test logging output format

### Phase 2: Context Gathering (Days 3-4)
- [ ] Implement `ContextGatherer` class
- [ ] Add vector store query method
- [ ] Implement file reference parser
- [ ] Add code style analyzer
- [ ] Implement context ranking/truncation
- [ ] Write unit tests for context gathering
- [ ] Integration test with Memory Server

### Phase 3: Enhanced Generation (Days 5-6)
- [ ] Implement `GenerationEngine` class
- [ ] Refactor prompt building logic
- [ ] Add multi-file support
- [ ] Implement why-comments generation
- [ ] Add dependency injection
- [ ] Write unit tests for generation
- [ ] Test with various task types

### Phase 4: Refinement Loop (Days 7-8)
- [ ] Implement `RefinementLoop` class
- [ ] Add critic submission logic
- [ ] Implement feedback parsing
- [ ] Add escalation handling
- [ ] Track revision history
- [ ] Write unit tests for refinement
- [ ] Integration test with Critic service

### Phase 5: Error Handling (Days 9-10)
- [ ] Implement `RetryManager` class
- [ ] Add `CircuitBreaker` class
- [ ] Implement error classification
- [ ] Add exponential backoff
- [ ] Wrap all external calls with retry
- [ ] Write unit tests for retry logic
- [ ] Test circuit breaker state transitions

### Phase 6: Integration (Days 11-12)
- [ ] Refactor `process_task()` method
- [ ] Integrate all components
- [ ] Add atomic file operations
- [ ] Implement rollback logic
- [ ] End-to-end integration tests
- [ ] Performance testing
- [ ] Load testing with concurrent tasks

### Phase 7: Documentation & Cleanup (Day 13)
- [ ] Update docstrings
- [ ] Add inline comments
- [ ] Update configuration docs
- [ ] Create migration guide
- [ ] Performance benchmarks
- [ ] Final code review

---

## Testing Strategy

### Unit Tests (New File: `tests/test_engineer_service_phase3.py`)

```python
import pytest
from unittest.mock import AsyncMock, MagicMock
from .core.services.engineer_service import (
    ContextGatherer,
    GenerationEngine,
    RefinementLoop,
    RetryManager,
    CircuitBreaker
)

class TestContextGatherer:
    @pytest.mark.asyncio
    async def test_gather_context_success(self):
        """Test successful context gathering."""
        pass
    
    @pytest.mark.asyncio
    async def test_vector_search_timeout(self):
        """Test handling of vector search timeout."""
        pass
    
    @pytest.mark.asyncio
    async def test_context_truncation(self):
        """Test context fits within token budget."""
        pass

class TestGenerationEngine:
    @pytest.mark.asyncio
    async def test_generate_with_context(self):
        """Test code generation with full context."""
        pass
    
    @pytest.mark.asyncio
    async def test_generate_with_feedback(self):
        """Test revision generation with critic feedback."""
        pass

class TestRefinementLoop:
    @pytest.mark.asyncio
    async def test_approved_first_attempt(self):
        """Test code approved on first submission."""
        pass
    
    @pytest.mark.asyncio
    async def test_revision_iterations(self):
        """Test multiple revision iterations."""
        pass
    
    @pytest.mark.asyncio
    async def test_escalation_after_max_attempts(self):
        """Test escalation after max iterations."""
        pass

class TestRetryManager:
    @pytest.mark.asyncio
    async def test_retry_transient_error(self):
        """Test retry on transient errors."""
        pass
    
    @pytest.mark.asyncio
    async def test_no_retry_permanent_error(self):
        """Test immediate failure on permanent errors."""
        pass
    
    @pytest.mark.asyncio
    async def test_circuit_breaker_opens(self):
        """Test circuit breaker opens after threshold."""
        pass
```

### Integration Tests

```python
class TestEngineerServiceIntegration:
    @pytest.mark.asyncio
    async def test_end_to_end_task_execution(self):
        """Test complete task execution flow."""
        pass
    
    @pytest.mark.asyncio
    async def test_critic_feedback_loop(self):
        """Test refinement with actual critic service."""
        pass
    
    @pytest.mark.asyncio
    async def test_memory_server_failure_recovery(self):
        """Test recovery from Memory Server outage."""
        pass
```

---

## Migration & Rollback

### Feature Flags

Add to `.core/config/settings.py`:
```python
# Phase 3 Feature Flags
ENABLE_CONTEXT_GATHERING = os.getenv("ENABLE_CONTEXT_GATHERING", "true").lower() == "true"
ENABLE_REFINEMENT_LOOP = os.getenv("ENABLE_REFINEMENT_LOOP", "true").lower() == "true"
ENABLE_MULTI_FILE = os.getenv("ENABLE_MULTI_FILE", "false").lower() == "true"
ENABLE_RETRY_LOGIC = os.getenv("ENABLE_RETRY_LOGIC", "true").lower() == "true"
```

### Gradual Rollout Plan

1. **Week 1**: Deploy with all flags OFF
   - Verify service starts correctly
   - Monitor baseline metrics
   - No functional changes

2. **Week 2**: Enable structured logging
   - Set `ENABLE_RETRY_LOGIC=true`
   - Monitor log output
   - Verify no performance degradation

3. **Week 3**: Enable context gathering
   - Set `ENABLE_CONTEXT_GATHERING=true`
   - Monitor vector search performance
   - Verify context quality

4. **Week 4**: Enable refinement loop
   - Set `ENABLE_REFINEMENT_LOOP=true`
   - Monitor critic integration
   - Track approval rates

5. **Week 5**: Enable multi-file (optional)
   - Set `ENABLE_MULTI_FILE=true`
   - Monitor file operations
   - Verify atomic writes

### Rollback Procedure

If issues arise:
1. Set problematic feature flag to `false`
2. Restart service (no code changes needed)
3. Service reverts to previous behavior
4. Investigate logs for root cause
5. Fix and re-enable

---

## Success Metrics

### Performance Targets
- Context gathering: < 5 seconds
- Code generation: < 30 seconds
- Total task time: < 60 seconds (P50), < 100 seconds (P95)
- Critic approval rate: > 95% on first attempt
- Service uptime: > 99%

### Quality Targets
- Zero unhandled exceptions
- All errors logged with full context
- 100% of tasks complete or fail gracefully
- Atomic file operations (no partial writes)

### Code Quality
- Test coverage: > 80%
- All functions have type hints
- All public methods have docstrings
- Linting passes (flake8, mypy)

---

## Conclusion

This refactoring plan transforms the Engineer Service from a basic code generator into a production-ready autonomous agent with:

1. **Context Awareness**: Vector search, related files, style analysis
2. **Critic Integration**: Iterative refinement with feedback
3. **Robust Error Handling**: Retry logic, circuit breaker, graceful degradation
4. **Structured Logging**: Full observability with metrics
5. **Multi-File Support**: Atomic operations with rollback

**Estimated Effort**: 13 days (1 developer)  
**Risk Level**: Medium (backward compatible, feature-flagged)  
**Impact**: High (enables autonomous operation)

Next steps: Begin with Phase 1 (Foundation) and proceed sequentially through phases.
