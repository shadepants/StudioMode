#!/usr/bin/env python3
"""
Autonomous Agent Executor for Studio Mode
==========================================
Polls for tasks and autonomously executes them using an LLM.
Captures output, handles errors/timeouts, and sends notifications.

Usage:
  python autonomous_agent.py --agent-id gemini-cli --poll-interval 10
  python autonomous_agent.py --agent-id gemini-cli --model gpt-4o-mini
"""

import argparse
import asyncio
import json
import os
import sys
import time
from datetime import datetime
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, asdict
from enum import Enum

import httpx

# LiteLLM for multi-model support
try:
    import litellm
    HAS_LITELLM = True
except ImportError:
    HAS_LITELLM = False
    print("[!] litellm not installed. Install with: pip install litellm")

# --- CONFIGURATION ---

# --- CONFIGURATION ---
try:
    from ..config import MEMORY_SERVER_URL, DEFAULT_MODEL, FALLBACK_MODEL, DEFAULT_TIMEOUT, OUTPUT_DIR
    from ..lib.memory_client import AsyncMemoryClient
    from ..lib.resilience import BackoffStrategy, CircuitBreaker, retry_with_backoff
    from ..lib.governor import get_governor
except ImportError:
    # Fallback for standalone execution
    import sys
    sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
    from .core.config import MEMORY_SERVER_URL, DEFAULT_MODEL, FALLBACK_MODEL, DEFAULT_TIMEOUT, OUTPUT_DIR
    from .core.lib.memory_client import AsyncMemoryClient
    from .core.lib.resilience import BackoffStrategy, CircuitBreaker, retry_with_backoff
    from .core.lib.governor import get_governor


try:
    from ..models import TaskStatus
except ImportError:
    from .core.models import TaskStatus


@dataclass
class ExecutionResult:
    """Result of task execution."""
    task_id: str
    status: TaskStatus
    output: str
    error: Optional[str] = None
    duration_seconds: float = 0.0
    model_used: str = ""
    tokens_used: int = 0
    output_path: Optional[str] = None


@dataclass
class Notification:
    """Notification for task events."""
    timestamp: str
    event: str  # completed, failed, timeout, started
    task_id: str
    task_name: str
    message: str
    details: Dict[str, Any] = None


class AutonomousAgent:
    """
    Autonomous agent that polls for tasks and executes them via LLM.
    """
    
    def __init__(
        self,
        agent_id: str,
        model: str = DEFAULT_MODEL,
        fallback_model: str = FALLBACK_MODEL,
        timeout: int = DEFAULT_TIMEOUT,
        server_url: str = MEMORY_SERVER_URL
    ):
        self.agent_id = agent_id
        self.model = model
        self.fallback_model = fallback_model
        self.timeout = timeout
        self.server_url = server_url
        self.client = AsyncMemoryClient(base_url=server_url, timeout=30.0)
        self.governor = get_governor()
        self.notifications: List[Notification] = []
        self.running = False
        
        # Resilience Primitives
        self.backoff = BackoffStrategy(base=2.0, cap=60.0, jitter_range=0.15)
        self.circuit = CircuitBreaker(name=f"agent-{agent_id}-{model}", failure_threshold=3)
        
        os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    async def register(self) -> bool:
        """Register agent with Memory Server."""
        success = await self.client.register(
            self.agent_id, 
            "autonomous", 
            ["code", "research", "analysis", "autonomous"]
        )
        if success:
            self._notify("registered", "", "Agent Registration", f"Agent '{self.agent_id}' registered successfully")
            return True
        print(f"[ERR] Registration failed")
        return False
    
    async def heartbeat(self) -> bool:
        """Send heartbeat to server."""
        return await self.client.heartbeat(self.agent_id)
    
    async def get_next_task(self) -> Optional[Dict[str, Any]]:
        """Poll for next available task."""
        return await self.client.get_next_task(self.agent_id)
    
    async def update_task(self, task_id: str, status: str, metadata: Dict = None) -> bool:
        """Update task status."""
        return await self.client.update_task(task_id, status, metadata)
    
    async def add_memory(self, text: str, mem_type: str = "episodic", metadata: Dict = None) -> bool:
        """Add entry to Memory Server."""
        return await self.client.add_memory(text, mem_type, metadata)
    
    def _notify(self, event: str, task_id: str, task_name: str, message: str, details: Dict = None):
        """Create and store a notification."""
        notification = Notification(
            timestamp=datetime.utcnow().isoformat(),
            event=event,
            task_id=task_id,
            task_name=task_name,
            message=message,
            details=details or {}
        )
        self.notifications.append(notification)
        
        # Print to console with text indicators (Windows compatible)
        icons = {
            "started": "[>>]",
            "completed": "[OK]",
            "failed": "[ERR]",
            "timeout": "[TIME]",
            "registered": "[REG]"
        }
        icon = icons.get(event, "[*]")
        print(f"\n{icon} [{event.upper()}] {message}")
        if details:
            for k, v in details.items():
                print(f"   {k}: {v}")
    
    async def execute_task(self, task: Dict[str, Any]) -> ExecutionResult:
        """Execute a task using the LLM with Resilience (Phase 8)."""
        task_id = task["id"]
        task_text = task["text"]
        metadata = json.loads(task.get("metadata", "{}"))
        description = metadata.get("description", "")
        
        self._notify(
            "started", task_id, task_text,
            f"Starting task: {task_text[:50]}...",
            {"model": self.model, "timeout": f"{self.timeout}s"}
        )
        
        start_time = time.time()
        
        # Build prompt
        system_prompt = f"You are an autonomous AI agent named '{self.agent_id}'."
        user_prompt = f"## Task\n{task_text}\n\n## Description\n{description}"

        # Phase 8: Token-Aware Gas Gauge Pre-check
        estimated_tokens = (len(user_prompt) // 4) + 1000

        async def _make_completion_call():
            # --- Phase 8: Provider Failover ---
            current_model = self.model
            if not self.circuit.can_attempt() and self.fallback_model:
                print(f"[Resilience] Circuit OPEN. Failing over to {self.fallback_model}")
                current_model = self.fallback_model

            # 1. Pre-flight check
            if not await self.governor.check_llm_rate(self.agent_id, estimated_tokens):
                raise RuntimeError("Quota/Rate Limit Pre-check failed")

            # 2. Actual Call
            return await asyncio.to_thread(
                litellm.completion,
                model=current_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                max_tokens=4000,
                timeout=self.timeout
            )

        try:
            if not HAS_LITELLM:
                raise RuntimeError("litellm not installed")
            
            # Execute with Jittered Backoff and Circuit Breaker
            from litellm.exceptions import RateLimitError, ServiceUnavailableError
            retry_exceptions = (RateLimitError, ServiceUnavailableError, RuntimeError, asyncio.TimeoutError)
            
            response = await retry_with_backoff(
                func=_make_completion_call,
                max_attempts=3,
                backoff=self.backoff,
                circuit=self.circuit,
                retry_on_exceptions=retry_exceptions
            )
            
            output = response.choices[0].message.content
            tokens = response.usage.total_tokens if response.usage else 0
            duration = time.time() - start_time
            
            # Sync Actual Usage to Governor
            await self.governor.log_llm_call(self.agent_id, tokens)
            
            # Save output to file
            output_path = os.path.join(OUTPUT_DIR, f"{task_id[:8]}_{int(time.time())}.md")
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(f"# Task: {task_text}\n\n")
                f.write(f"**Agent:** {self.agent_id}\n")
                f.write(f"**Model:** {self.model}\n")
                f.write(output)
            
            result = ExecutionResult(
                task_id=task_id,
                status=TaskStatus.COMPLETED,
                output=output,
                duration_seconds=duration,
                model_used=self.model,
                tokens_used=tokens,
                output_path=output_path
            )
            
            self._notify("completed", task_id, task_text, f"Task completed", {"duration": f"{duration:.2f}s"})
            return result
            
        except Exception as e:
            duration = time.time() - start_time
            error_msg = str(e)
            result = ExecutionResult(
                task_id=task_id,
                status=TaskStatus.FAILED,
                output="",
                error=error_msg,
                duration_seconds=duration,
                model_used=self.model
            )
            self._notify("failed", task_id, task_text, f"Task failed", {"error": error_msg[:100]})
            return result
    
    async def process_task(self, task: Dict[str, Any]) -> ExecutionResult:
        """Process a single task end-to-end."""
        task_id = task["id"]
        
        # Execute
        result = await self.execute_task(task)
        
        # Update task status in Memory Server
        status_map = {
            TaskStatus.COMPLETED: "completed",
            TaskStatus.FAILED: "failed",
            TaskStatus.TIMEOUT: "failed"
        }
        
        await self.update_task(
            task_id,
            status_map.get(result.status, "failed"),
            metadata={
                "output_path": result.output_path,
                "duration": result.duration_seconds,
                "model": result.model_used,
                "tokens": result.tokens_used,
                "error": result.error
            }
        )
        
        # Log to memory
        await self.add_memory(
            f"Agent '{self.agent_id}' {result.status.value} task: {task['text'][:50]}...",
            mem_type="episodic",
            metadata={"task_id": task_id, "status": result.status.value}
        )
        
        return result
    
    async def run_loop(self, poll_interval: int = 10, max_tasks: int = 0):
        """
        Main autonomous execution loop.
        
        Args:
            poll_interval: Seconds between polls
            max_tasks: Maximum tasks to process (0 = unlimited)
        """
        self.running = True
        tasks_processed = 0
        
        print(f"\n[AGENT] Autonomous Agent '{self.agent_id}' Starting...")
        print(f"   Model: {self.model}")
        print(f"   Timeout: {self.timeout}s")
        print(f"   Poll Interval: {poll_interval}s")
        print(f"   Press Ctrl+C to stop\n")
        
        while self.running:
            try:
                # Heartbeat
                await self.heartbeat()
                
                # Poll for task
                task = await self.get_next_task()
                
                if task:
                    # Process the task
                    result = await self.process_task(task)
                    tasks_processed += 1
                    
                    if max_tasks > 0 and tasks_processed >= max_tasks:
                        print(f"\n[DONE] Processed {tasks_processed} tasks. Stopping.")
                        break
                else:
                    # No task available
                    print(f"[...] Polling... ({datetime.now().strftime('%H:%M:%S')})", end="\r")
                
                await asyncio.sleep(poll_interval)
                
            except KeyboardInterrupt:
                print("\n\n[BYE] Stopping autonomous agent...")
                break
            except Exception as e:
                print(f"\n[ERR] Loop error: {e}")
                await asyncio.sleep(poll_interval)
        
        self.running = False
        print(f"\n[SUMMARY] Session Summary: Processed {tasks_processed} tasks")
    
    async def close(self):
        """Cleanup resources."""
        await self.client.aclose()


async def main():
    parser = argparse.ArgumentParser(description="Autonomous Agent Executor")
    parser.add_argument("--agent-id", default="autonomous-agent", help="Agent identifier")
    parser.add_argument("--model", default=DEFAULT_MODEL, help="LLM model to use")
    parser.add_argument("--fallback-model", default=FALLBACK_MODEL, help="Fallback model if primary fails")
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT, help="Task timeout (seconds)")
    parser.add_argument("--poll-interval", type=int, default=10, help="Poll interval (seconds)")
    parser.add_argument("--max-tasks", type=int, default=0, help="Max tasks (0=unlimited)")
    parser.add_argument("--server", default=MEMORY_SERVER_URL, help="Memory Server URL")
    
    args = parser.parse_args()
    
    agent = AutonomousAgent(
        agent_id=args.agent_id,
        model=args.model,
        fallback_model=args.fallback_model,
        timeout=args.timeout,
        server_url=args.server
    )
    
    try:
        if not await agent.register():
            print("Failed to register. Is the Memory Server running?")
            sys.exit(1)
        
        await agent.run_loop(
            poll_interval=args.poll_interval,
            max_tasks=args.max_tasks
        )
    finally:
        await agent.close()


if __name__ == "__main__":
    asyncio.run(main())
