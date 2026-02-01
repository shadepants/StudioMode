"""
Engineer Service for Studio Mode
================================
Autonomously generates code based on specifications using the 'C.O.R.E. Engineer' persona.
Implements the 'Refinist' approach: Functional Core first, then hardening.
"""

import os
import json
import asyncio
import time
import logging
from typing import List, Optional, Dict, Any
import litellm

import sys
# Ensure we can import libraries similarly to original file
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../lib")))

from governor import governed, ActionType, get_governor

# Initialize logger
logger = logging.getLogger(__name__)

try:
    from ..config import DEFAULT_MODEL
    from ..config.settings import (
        MAX_REVISION_ITERATIONS,
        ENABLE_CONTEXT_GATHERING,
        ENABLE_REFINEMENT_LOOP,
        ENABLE_MULTI_FILE
    )
    from .base_service import BaseAgentService
    # Phase 3 component imports
    from ..lib.context_gatherer import ContextGatherer
    from ..lib.generation_engine import GenerationEngine
    from ..lib.refinement_loop import RefinementLoop
    from ..lib.metrics_collector import get_metrics_collector
    from ..models.generation_context import GenerationContext, StyleGuide
    from ..models.generation_result import GenerationResult, RefinementResult
except ImportError:
    from .core.config import DEFAULT_MODEL
    from .core.config.settings import (
        MAX_REVISION_ITERATIONS,
        ENABLE_CONTEXT_GATHERING,
        ENABLE_REFINEMENT_LOOP,
        ENABLE_MULTI_FILE
    )
    from .core.services.base_service import BaseAgentService
    # Phase 3 component imports
    from .core.lib.context_gatherer import ContextGatherer
    from .core.lib.generation_engine import GenerationEngine
    from .core.lib.refinement_loop import RefinementLoop
    from .core.lib.metrics_collector import get_metrics_collector
    from .core.models.generation_context import GenerationContext, StyleGuide
    from .core.models.generation_result import GenerationResult, RefinementResult

class EngineerService(BaseAgentService):
    def __init__(self):
        super().__init__(agent_id="engineer-1", agent_type="engineer", capabilities=["code-generation", "refactoring", "polishing"])
        self.governor = get_governor()
        self.metrics = get_metrics_collector()
        
        # Validate configuration on startup
        self._validate_configuration()
        
        # Log feature flag status
        logger.info(
            "Engineer Service initialized with feature flags",
            extra={
                "agent_id": self.agent_id,
                "ENABLE_CONTEXT_GATHERING": ENABLE_CONTEXT_GATHERING,
                "ENABLE_REFINEMENT_LOOP": ENABLE_REFINEMENT_LOOP,
                "ENABLE_MULTI_FILE": ENABLE_MULTI_FILE
            }
        )
        
        # Initialize Phase 3 components
        # ContextGatherer: Gathers relevant context from vector memory and codebase
        self.context_gatherer = ContextGatherer(
            memory_client=self.client,  # Reuse the AsyncMemoryClient from BaseAgentService
            vector_store=None  # Will be initialized from DB_URI in ContextGatherer
        )
        
        # GenerationEngine: Handles code generation with context awareness
        self.generation_engine = GenerationEngine(
            llm_client=litellm,
            governor=self.governor
        )
        
        # RefinementLoop: Handles iterative refinement based on Critic feedback
        self.refinement_loop = RefinementLoop(
            memory_client=self.client,  # Reuse the AsyncMemoryClient from BaseAgentService
            generation_engine=self.generation_engine,  # Reuse the GenerationEngine instance
            max_iterations=MAX_REVISION_ITERATIONS  # From settings.py (default: 3)
        )
    
    def _validate_configuration(self) -> None:
        """
        Validate configuration on service startup.
        
        Raises:
            ValueError: If configuration is invalid
        """
        # Check for configuration conflicts
        if not ENABLE_CONTEXT_GATHERING and not ENABLE_REFINEMENT_LOOP:
            logger.warning(
                "Both context gathering and refinement loop are disabled - service will use basic generation mode",
                extra={"agent_id": self.agent_id}
            )
        
        if ENABLE_MULTI_FILE and not ENABLE_CONTEXT_GATHERING:
            logger.warning(
                "Multi-file generation enabled without context gathering - may produce inconsistent results",
                extra={"agent_id": self.agent_id}
            )
        
        # Validate numeric settings
        if MAX_REVISION_ITERATIONS < 1:
            raise ValueError(f"MAX_REVISION_ITERATIONS must be >= 1, got {MAX_REVISION_ITERATIONS}")
        
        logger.info(
            "Configuration validation passed",
            extra={"agent_id": self.agent_id}
        )

    async def process_task(self, task: Dict[str, Any]):
        """
        Process tasks assigned to the engineer using the Phase 3 workflow.
        
        Workflow:
        1. Gather context using ContextGatherer (if ENABLE_CONTEXT_GATHERING=True)
        2. Generate initial code using GenerationEngine with gathered context
        3. Refine code using RefinementLoop (if ENABLE_REFINEMENT_LOOP=True)
        4. Write generated files to filesystem (single file if ENABLE_MULTI_FILE=False)
        5. Update task status based on refinement result
        
        Task Types:
        - "implementation": standard code gen
        - "polishing": refinement
        
        Args:
            task: Task dictionary with id, text, metadata, etc.
        """
        task_id = task['id']
        task_start_time = time.time()
        
        logger.info(
            f"Processing task: {task_id}",
            extra={
                "agent_id": self.agent_id,
                "task_id": task_id,
                "task_type": task.get("type", "unknown"),
                "context_gathering_enabled": ENABLE_CONTEXT_GATHERING,
                "refinement_loop_enabled": ENABLE_REFINEMENT_LOOP,
                "multi_file_enabled": ENABLE_MULTI_FILE
            }
        )
        
        await self.update_task(task_id, "in_progress")

        try:
            # Parse metadata
            metadata = task.get("metadata", {})
            if isinstance(metadata, str):
                try:
                    metadata = json.loads(metadata)
                except json.JSONDecodeError:
                    logger.warning(
                        f"Failed to parse metadata as JSON",
                        extra={"agent_id": self.agent_id, "task_id": task_id}
                    )
                    metadata = {}

            # Step 1: Gather context (if enabled)
            if ENABLE_CONTEXT_GATHERING:
                context_start_time = time.time()
                logger.info(
                    "Gathering context for task",
                    extra={"agent_id": self.agent_id, "task_id": task_id}
                )
                
                try:
                    context = await self.context_gatherer.gather_context(
                        task=task,
                        max_context_tokens=2000  # From settings.CONTEXT_MAX_TOKENS
                    )
                    
                    context_duration_ms = (time.time() - context_start_time) * 1000
                    self.metrics.record_operation("context_gathering", context_duration_ms, success=True)
                    
                    logger.info(
                        f"Context gathered successfully",
                        extra={
                            "agent_id": self.agent_id,
                            "task_id": task_id,
                            "similar_patterns_count": len(context.similar_patterns),
                            "related_files_count": len(context.related_files),
                            "total_tokens": context.total_tokens,
                            "duration_ms": round(context_duration_ms, 2)
                        }
                    )
                except Exception as e:
                    context_duration_ms = (time.time() - context_start_time) * 1000
                    self.metrics.record_operation("context_gathering", context_duration_ms, success=False)
                    logger.warning(
                        f"Context gathering failed, using empty context: {str(e)}",
                        extra={"agent_id": self.agent_id, "task_id": task_id}
                    )
                    # Fallback to empty context
                    context = GenerationContext(
                        task=task,
                        similar_patterns=[],
                        related_files={},
                        style_guide=StyleGuide(),
                        dependencies=[],
                        total_tokens=0
                    )
            else:
                logger.info(
                    "Context gathering disabled, using empty context",
                    extra={"agent_id": self.agent_id, "task_id": task_id}
                )
                # Use empty context when feature is disabled
                context = GenerationContext(
                    task=task,
                    similar_patterns=[],
                    related_files={},
                    style_guide=StyleGuide(),
                    dependencies=[],
                    total_tokens=0
                )

            # Step 2: Generate initial code using GenerationEngine with context
            generation_start_time = time.time()
            logger.info(
                "Generating initial code",
                extra={"agent_id": self.agent_id, "task_id": task_id}
            )
            
            gen_result = await self.generation_engine.generate_code(
                task=task,
                context=context,
                revision_number=0,
                critic_feedback=None
            )

            generation_duration_ms = (time.time() - generation_start_time) * 1000
            
            if not gen_result.success:
                self.metrics.record_operation("code_generation", generation_duration_ms, success=False)
                error_msg = f"Generation failed: {gen_result.error_message}"
                logger.error(
                    error_msg,
                    extra={"agent_id": self.agent_id, "task_id": task_id}
                )
                raise Exception(error_msg)
            
            self.metrics.record_operation("code_generation", generation_duration_ms, success=True)
            
            logger.info(
                f"Initial code generated successfully",
                extra={
                    "agent_id": self.agent_id,
                    "task_id": task_id,
                    "files_count": len(gen_result.files),
                    "duration_ms": round(generation_duration_ms, 2)
                }
            )

            # Step 3: Refine code using RefinementLoop (if enabled)
            if ENABLE_REFINEMENT_LOOP:
                refinement_start_time = time.time()
                logger.info(
                    "Starting refinement loop",
                    extra={"agent_id": self.agent_id, "task_id": task_id}
                )
                
                try:
                    refinement_result = await self.refinement_loop.refine_until_approved(
                        task=task,
                        initial_code=gen_result,
                        max_iterations=MAX_REVISION_ITERATIONS
                    )
                    
                    refinement_duration_ms = (time.time() - refinement_start_time) * 1000
                    self.metrics.record_operation("refinement", refinement_duration_ms, success=True)
                    self.metrics.record_refinement_iterations(refinement_result.iterations)
                    
                    logger.info(
                        f"Refinement completed",
                        extra={
                            "agent_id": self.agent_id,
                            "task_id": task_id,
                            "iterations": refinement_result.iterations,
                            "critic_approved": refinement_result.critic_approved,
                            "escalated": refinement_result.escalated,
                            "duration_ms": round(refinement_duration_ms, 2)
                        }
                    )
                except Exception as e:
                    refinement_duration_ms = (time.time() - refinement_start_time) * 1000
                    self.metrics.record_operation("refinement", refinement_duration_ms, success=False)
                    logger.warning(
                        f"Refinement failed, using initial code: {str(e)}",
                        extra={"agent_id": self.agent_id, "task_id": task_id}
                    )
                    # Fallback to initial code without refinement
                    refinement_result = RefinementResult(
                        final_code=gen_result,
                        iterations=0,
                        critic_approved=False,
                        escalated=False,
                        revision_history=[]
                    )
            else:
                logger.info(
                    "Refinement loop disabled, using initial code",
                    extra={"agent_id": self.agent_id, "task_id": task_id}
                )
                # Skip refinement when feature is disabled
                refinement_result = RefinementResult(
                    final_code=gen_result,
                    iterations=0,
                    critic_approved=False,
                    escalated=False,
                    revision_history=[]
                )

            # Step 4: Write generated files (respect ENABLE_MULTI_FILE flag)
            final_code = refinement_result.final_code
            files_to_write = final_code.files
            
            if not ENABLE_MULTI_FILE and len(files_to_write) > 1:
                logger.warning(
                    f"Multi-file generation disabled, writing only first file",
                    extra={
                        "agent_id": self.agent_id,
                        "task_id": task_id,
                        "total_files": len(files_to_write)
                    }
                )
                # Only write the first file when multi-file is disabled
                first_file = list(files_to_write.keys())[0]
                files_to_write = {first_file: files_to_write[first_file]}
            
            for file_path, code_content in files_to_write.items():
                logger.info(
                    f"Writing code to {file_path}",
                    extra={"agent_id": self.agent_id, "task_id": task_id, "file_path": file_path}
                )
                
                success = await self.client.write_file(file_path, code_content)
                if not success:
                    error_msg = f"FileSystem Write Failed for {file_path}"
                    logger.error(
                        error_msg,
                        extra={"agent_id": self.agent_id, "task_id": task_id, "file_path": file_path}
                    )
                    raise Exception(error_msg)

            # Step 5: Update task status based on refinement result
            primary_file = list(files_to_write.keys())[0] if files_to_write else None
            task_duration_ms = (time.time() - task_start_time) * 1000
            
            if refinement_result.escalated:
                # Task escalated to user after max iterations
                logger.warning(
                    "Task escalated to user after max iterations",
                    extra={
                        "agent_id": self.agent_id,
                        "task_id": task_id,
                        "total_duration_ms": round(task_duration_ms, 2)
                    }
                )
                self.metrics.record_operation("task_completion", task_duration_ms, success=False)
                await self.update_task(task_id, "needs_user_input", {
                    "output_path": primary_file,
                    "engineer_explanation": final_code.explanation,
                    "files_generated": list(files_to_write.keys()),
                    "escalation_reason": "Max revision iterations exceeded",
                    "iterations": refinement_result.iterations,
                    "revision_history": [
                        {
                            "revision_number": entry.revision_number,
                            "feedback": entry.feedback,
                            "changes_made": entry.changes_made
                        }
                        for entry in refinement_result.revision_history
                    ]
                })
            elif refinement_result.critic_approved:
                # Task completed successfully with Critic approval
                logger.info(
                    "Task completed with Critic approval",
                    extra={
                        "agent_id": self.agent_id,
                        "task_id": task_id,
                        "total_duration_ms": round(task_duration_ms, 2)
                    }
                )
                self.metrics.record_operation("task_completion", task_duration_ms, success=True)
                await self.update_task(task_id, "completed", {
                    "output_path": primary_file,
                    "engineer_explanation": final_code.explanation,
                    "files_generated": list(files_to_write.keys()),
                    "iterations": refinement_result.iterations,
                    "critic_approved": True
                })
            else:
                # Task completed without Critic review (review status for backward compatibility)
                logger.info(
                    "Task completed, awaiting review",
                    extra={
                        "agent_id": self.agent_id,
                        "task_id": task_id,
                        "total_duration_ms": round(task_duration_ms, 2)
                    }
                )
                self.metrics.record_operation("task_completion", task_duration_ms, success=True)
                await self.update_task(task_id, "review", {
                    "output_path": primary_file,
                    "engineer_explanation": final_code.explanation,
                    "files_generated": list(files_to_write.keys()),
                    "iterations": refinement_result.iterations
                })
            
        except Exception as e:
            task_duration_ms = (time.time() - task_start_time) * 1000
            self.metrics.record_operation("task_completion", task_duration_ms, success=False)
            logger.error(
                f"Task failed: {str(e)}",
                extra={
                    "agent_id": self.agent_id,
                    "task_id": task_id,
                    "total_duration_ms": round(task_duration_ms, 2)
                },
                exc_info=True
            )
            await self.update_task(task_id, "failed", {"error": str(e)})
    
    def get_metrics(self) -> Dict[str, Any]:
        """
        Get current service metrics.
        
        Returns:
            Dictionary containing all collected metrics including:
            - context_gathering: timing and success rate
            - code_generation: timing and success rate
            - refinement: timing and success rate
            - refinement_iterations: average iterations per task
            - task_completion: overall task timing and success rate
        """
        return self.metrics.get_metrics()

if __name__ == "__main__":
    service = EngineerService()
    asyncio.run(service.start())
