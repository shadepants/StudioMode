"""
Refinement Loop
===============
Implements iterative code refinement based on Critic feedback.

This module handles the refinement cycle where generated code is submitted
to the Critic service, feedback is parsed, and revisions are made until
approval or max iterations are reached.
"""

import asyncio
import logging
from dataclasses import dataclass
from typing import Dict, Optional, List, Any
from datetime import datetime

# Handle imports for both relative and absolute contexts
try:
    from ..models.generation_result import GenerationResult, RevisionEntry, RefinementResult
    from ..models.task import Task
    from .memory_client import AsyncMemoryClient
    from .generation_engine import GenerationEngine
    from ..config.settings import MAX_REVISION_ITERATIONS, REVISION_TIMEOUT
except (ImportError, ValueError):
    from models.generation_result import GenerationResult, RevisionEntry, RefinementResult
    from models.task import Task
    from lib.memory_client import AsyncMemoryClient
    from lib.generation_engine import GenerationEngine
    from config.settings import MAX_REVISION_ITERATIONS, REVISION_TIMEOUT

logger = logging.getLogger(__name__)


class RefinementLoop:
    """
    Manages iterative code refinement based on Critic feedback.
    
    The refinement loop implements a state machine that:
    1. Submits generated code to Critic for review
    2. Parses feedback if revision is needed
    3. Generates revised code incorporating feedback
    4. Repeats until approval or max iterations reached
    5. Escalates to user if max iterations exceeded
    
    Attributes:
        memory_client: Client for Memory Server communication
        generation_engine: Engine for code generation
        max_iterations: Maximum number of revision attempts (default: 3)
    """
    
    def __init__(
        self,
        memory_client: Optional[AsyncMemoryClient] = None,
        generation_engine: Optional[GenerationEngine] = None,
        max_iterations: int = MAX_REVISION_ITERATIONS
    ):
        """
        Initialize RefinementLoop.
        
        Args:
            memory_client: Memory Server client (creates default if None)
            generation_engine: Code generation engine (creates default if None)
            max_iterations: Maximum revision attempts before escalation
        """
        self.memory_client = memory_client or AsyncMemoryClient()
        self.generation_engine = generation_engine or GenerationEngine()
        self.max_iterations = max_iterations
        
        logger.info(
            "RefinementLoop initialized",
            extra={
                "max_iterations": max_iterations
            }
        )
    
    async def refine_until_approved(
        self,
        task: Task,
        initial_code: GenerationResult,
        agent_id: str = "engineer"
    ) -> RefinementResult:
        """
        Iteratively refine code until Critic approval or max iterations.
        
        This method implements the complete refinement cycle:
        - Submit code for review
        - Parse feedback if revision needed
        - Generate revised code
        - Track revision history
        - Escalate if max iterations exceeded
        
        Args:
            task: Original task being processed
            initial_code: Initial code generation result
            agent_id: ID of the agent performing refinement
            
        Returns:
            RefinementResult containing final code, approval status, and history
            
        Raises:
            asyncio.TimeoutError: If refinement exceeds timeout
            Exception: If critical error occurs during refinement
        """
        logger.info(
            "Starting refinement loop",
            extra={
                "task_id": task.id,
                "agent_id": agent_id,
                "max_iterations": self.max_iterations
            }
        )
        
        revision_history: List[RevisionEntry] = []
        current_code = initial_code
        iteration = 0
        
        try:
            # Execute refinement cycle with timeout
            async with asyncio.timeout(REVISION_TIMEOUT):
                while iteration < self.max_iterations:
                    iteration += 1
                    
                    logger.debug(
                        "Refinement iteration",
                        extra={
                            "task_id": task.id,
                            "iteration": iteration,
                            "max_iterations": self.max_iterations
                        }
                    )
                    
                    # Execute one revision cycle
                    result = await self._execute_revision_cycle(
                        task=task,
                        code=current_code,
                        iteration=iteration,
                        agent_id=agent_id
                    )
                    
                    # Record this revision
                    revision_entry = RevisionEntry(
                        revision_number=iteration,
                        code=result["code"].files,
                        feedback=result.get("feedback"),
                        timestamp=datetime.now().timestamp(),
                        approved=result["approved"]
                    )
                    revision_history.append(revision_entry)
                    
                    # Check if approved
                    if result["approved"]:
                        logger.info(
                            "Code approved by Critic",
                            extra={
                                "task_id": task.id,
                                "iterations": iteration
                            }
                        )
                        
                        return RefinementResult(
                            final_code=result["code"],
                            iterations=iteration,
                            critic_approved=True,
                            escalated=False,
                            revision_history=revision_history
                        )
                    
                    # Update current code for next iteration
                    current_code = result["code"]
                
                # Max iterations reached - escalate
                logger.warning(
                    "Max iterations reached, escalating to user",
                    extra={
                        "task_id": task.id,
                        "iterations": iteration
                    }
                )
                
                await self._escalate_to_user(
                    task=task,
                    final_code=current_code,
                    revision_history=revision_history,
                    agent_id=agent_id
                )
                
                return RefinementResult(
                    final_code=current_code,
                    iterations=iteration,
                    critic_approved=False,
                    escalated=True,
                    revision_history=revision_history
                )
                
        except asyncio.TimeoutError:
            logger.error(
                "Refinement timeout exceeded",
                extra={
                    "task_id": task.id,
                    "timeout": REVISION_TIMEOUT,
                    "iterations": iteration
                }
            )
            raise
        except Exception as e:
            logger.exception(
                "Refinement loop failed",
                extra={
                    "task_id": task.id,
                    "iteration": iteration,
                    "error": str(e)
                }
            )
            raise
    
    async def _execute_revision_cycle(
        self,
        task: Task,
        code: GenerationResult,
        iteration: int,
        agent_id: str
    ) -> Dict:
        """
        Execute one complete revision cycle.
        
        State transitions:
        1. Submit code to Critic for review
        2. Wait for review result
        3. Parse feedback if revision needed
        4. Generate revised code if needed
        
        Args:
            task: Task being processed
            code: Current code to review
            iteration: Current iteration number
            agent_id: Agent performing refinement
            
        Returns:
            Dict with keys:
                - code: GenerationResult (revised or original)
                - approved: bool
                - feedback: Optional[str]
                
        Raises:
            Exception: If Critic service is unavailable or review fails
        """
        logger.debug(
            "Executing revision cycle",
            extra={
                "task_id": task.id,
                "iteration": iteration,
                "agent_id": agent_id
            }
        )
        
        try:
            # State 1: Submit code to Critic for review
            logger.debug(
                "Submitting code to Critic",
                extra={
                    "task_id": task.id,
                    "iteration": iteration,
                    "file_count": len(code.files)
                }
            )
            
            review_result = await self._submit_to_critic(task, code)
            
            # State 2: Parse review result
            logger.debug(
                "Parsing Critic review result",
                extra={
                    "task_id": task.id,
                    "iteration": iteration,
                    "review_status": review_result.get("status")
                }
            )
            
            # Check if code was approved
            status = review_result.get("status")
            if status == "pass" or status == "completed":
                logger.info(
                    "Code approved by Critic",
                    extra={
                        "task_id": task.id,
                        "iteration": iteration
                    }
                )
                return {
                    "code": code,
                    "approved": True,
                    "feedback": None
                }
            
            # State 3: Parse feedback for revision
            feedback = self._parse_critic_feedback(review_result)
            
            if not feedback:
                # No actionable feedback but not approved - treat as approval
                logger.warning(
                    "No actionable feedback from Critic, treating as approval",
                    extra={
                        "task_id": task.id,
                        "iteration": iteration
                    }
                )
                return {
                    "code": code,
                    "approved": True,
                    "feedback": None
                }
            
            logger.info(
                "Revision needed, generating revised code",
                extra={
                    "task_id": task.id,
                    "iteration": iteration,
                    "feedback_length": len(feedback)
                }
            )
            
            # State 4: Generate revised code incorporating feedback
            revised_code = await self._generate_revision(
                task=task,
                current_code=code,
                feedback=feedback,
                iteration=iteration
            )
            
            logger.info(
                "Revision generated",
                extra={
                    "task_id": task.id,
                    "iteration": iteration,
                    "revised_file_count": len(revised_code.files)
                }
            )
            
            return {
                "code": revised_code,
                "approved": False,
                "feedback": feedback
            }
            
        except Exception as e:
            logger.error(
                "Revision cycle failed",
                extra={
                    "task_id": task.id,
                    "iteration": iteration,
                    "error": str(e)
                }
            )
            raise
    
    async def _submit_to_critic(
        self,
        task: Task,
        code: GenerationResult
    ) -> Dict[str, Any]:
        """
        Submit code to Critic service for review.
        
        Creates a review task in Memory Server and waits for Critic to process it.
        
        Args:
            task: Original task being processed
            code: Code to review
            
        Returns:
            Dict containing review results from Critic
            
        Raises:
            Exception: If submission fails or times out
        """
        logger.debug(
            "Submitting code to Critic service",
            extra={
                "task_id": task.id,
                "file_count": len(code.files)
            }
        )
        
        try:
            # Write code files to workspace for Critic to review
            # Critic expects files to be written to disk
            for file_path, content in code.files.items():
                await self.memory_client.write_file(file_path, content)
            
            # Prepare review metadata
            review_meta = {
                "repo_path": ".",  # Review current workspace
                "original_task_id": task.id,
                "revision_number": code.revision_number,
                "files": list(code.files.keys())
            }
            
            # Create review task for Critic
            review_task_id = await self.memory_client.create_task(
                text=f"Review code for task {task.id} (Rev {code.revision_number})",
                assignee="critic-1",
                priority="high",
                metadata=review_meta
            )
            
            if not review_task_id:
                raise Exception("Failed to create review task")
                
            logger.info(f"Review task created: {review_task_id}")
            
            # Update original task to indicate review in progress
            await self.memory_client.update_task(
                task_id=task.id,
                status="review",
                metadata={
                    "review_task_id": review_task_id,
                    "revision_number": code.revision_number
                }
            )
            
            # Poll for review completion
            start_time = datetime.now()
            while (datetime.now() - start_time).total_seconds() < 60:
                await asyncio.sleep(2)
                t_data = await self.memory_client.get_task(review_task_id)
                if not t_data:
                    continue
                
                status = t_data.get("status")
                if status in ["completed", "failed"]:
                    # Extract results from metadata
                    meta = t_data.get("metadata", {})
                    # Handle case where metadata might still be string (redundancy)
                    if isinstance(meta, str):
                        import json
                        try:
                            meta = json.loads(meta)
                        except:
                            meta = {}
                            
                    results = meta.get("review_results")
                    
                    logger.info(
                        "Code review completed",
                        extra={
                            "task_id": task.id,
                            "review_status": status,
                            "review_task_id": review_task_id
                        }
                    )
                    
                    if not results:
                        # Fallback if results missing
                        return {"status": "failed", "error": "No review results found in metadata"}
                    return results
            
            raise TimeoutError(f"Review task {review_task_id} timed out")
            
        except Exception as e:
            logger.error(
                "Failed to submit code to Critic",
                extra={
                    "task_id": task.id,
                    "error": str(e)
                }
            )
            raise
    
    async def _generate_revision(
        self,
        task: Task,
        current_code: GenerationResult,
        feedback: str,
        iteration: int
    ) -> GenerationResult:
        """
        Generate revised code incorporating Critic feedback.
        
        Uses GenerationEngine to create a new version of the code
        that addresses the issues identified in the feedback.
        
        Args:
            task: Original task
            current_code: Current code that needs revision
            feedback: Parsed feedback from Critic
            iteration: Current iteration number
            
        Returns:
            GenerationResult with revised code
            
        Raises:
            Exception: If code generation fails
        """
        logger.debug(
            "Generating code revision",
            extra={
                "task_id": task.id,
                "iteration": iteration,
                "feedback_length": len(feedback)
            }
        )
        
        try:
            # Use GenerationEngine to generate revised code
            # Pass the feedback as part of the context
            revised_code = await self.generation_engine.generate_code(
                task=task,
                context=None,  # Context already gathered in initial generation
                revision_number=iteration,
                critic_feedback=feedback
            )
            
            logger.info(
                "Code revision generated",
                extra={
                    "task_id": task.id,
                    "iteration": iteration,
                    "file_count": len(revised_code.files)
                }
            )
            
            return revised_code
            
        except Exception as e:
            logger.error(
                "Failed to generate code revision",
                extra={
                    "task_id": task.id,
                    "iteration": iteration,
                    "error": str(e)
                }
            )
            raise
    
    def _parse_critic_feedback(self, feedback_data: Dict) -> Optional[str]:
        """
        Parse Critic feedback into structured format.
        
        Extracts and classifies feedback from Critic service response:
        - Identifies feedback type (style, logic, missing feature, other)
        - Extracts specific issues and suggestions
        - Formats feedback for LLM consumption
        
        Args:
            feedback_data: Raw feedback from Critic service containing:
                - status: "pass", "failed", "issues_found", "tests_failed"
                - issues: List of ReviewIssue dicts with severity, category, message
                - errors: Legacy error messages
                - lint_score: Linting score
                - test_output: Test execution output
            
        Returns:
            Formatted feedback string or None if no actionable feedback
        """
        logger.debug(
            "Parsing critic feedback",
            extra={
                "status": feedback_data.get("status"),
                "issue_count": len(feedback_data.get("issues", []))
            }
        )
        
        # If status is "pass", no feedback needed
        if feedback_data.get("status") == "pass":
            return None
        
        # Extract issues
        issues = feedback_data.get("issues", [])
        if not issues and not feedback_data.get("errors"):
            # No structured feedback available
            return None
        
        # Build formatted feedback
        feedback_parts = []
        
        # Group issues by severity and category
        critical_issues = [i for i in issues if i.get("severity") == "CRITICAL"]
        high_issues = [i for i in issues if i.get("severity") == "HIGH"]
        medium_issues = [i for i in issues if i.get("severity") == "MEDIUM"]
        low_issues = [i for i in issues if i.get("severity") in ("LOW", "COSMETIC")]
        
        # Format critical issues (must fix)
        if critical_issues:
            feedback_parts.append("CRITICAL ISSUES (must fix):")
            for issue in critical_issues:
                feedback_parts.append(f"  - {issue.get('message')}")
                if issue.get("file"):
                    feedback_parts.append(f"    File: {issue.get('file')}")
                if issue.get("line"):
                    feedback_parts.append(f"    Line: {issue.get('line')}")
                if issue.get("suggested_fix"):
                    feedback_parts.append(f"    Suggestion: {issue.get('suggested_fix')}")
            feedback_parts.append("")
        
        # Format high priority issues (should fix)
        if high_issues:
            feedback_parts.append("HIGH PRIORITY ISSUES (should fix):")
            for issue in high_issues:
                feedback_parts.append(f"  - {issue.get('message')}")
                if issue.get("suggested_fix"):
                    feedback_parts.append(f"    Suggestion: {issue.get('suggested_fix')}")
            feedback_parts.append("")
        
        # Format medium priority issues (recommended to fix)
        if medium_issues:
            feedback_parts.append("MEDIUM PRIORITY ISSUES (recommended):")
            for issue in medium_issues:
                feedback_parts.append(f"  - {issue.get('message')}")
            feedback_parts.append("")
        
        # Format low priority issues (optional improvements)
        if low_issues:
            feedback_parts.append("LOW PRIORITY SUGGESTIONS (optional):")
            for issue in low_issues:
                feedback_parts.append(f"  - {issue.get('message')}")
            feedback_parts.append("")
        
        # Add legacy error messages if present
        errors = feedback_data.get("errors", [])
        if errors and not issues:
            # Fallback to legacy format if no structured issues
            feedback_parts.append("ERRORS:")
            for error in errors:
                if isinstance(error, str):
                    feedback_parts.append(f"  - {error}")
            feedback_parts.append("")
        
        # Add test output if tests failed
        if feedback_data.get("status") == "tests_failed":
            test_output = feedback_data.get("test_output", "")
            if test_output:
                feedback_parts.append("TEST FAILURES:")
                # Truncate test output to first 500 chars
                truncated_output = test_output[:500]
                if len(test_output) > 500:
                    truncated_output += "... (truncated)"
                feedback_parts.append(truncated_output)
                feedback_parts.append("")
        
        # Add lint score if available
        lint_score = feedback_data.get("lint_score")
        if lint_score is not None and lint_score < 10.0:
            feedback_parts.append(f"Lint Score: {lint_score}/10.0")
            feedback_parts.append("")
        
        if not feedback_parts:
            return None
        
        formatted_feedback = "\n".join(feedback_parts)
        
        logger.info(
            "Critic feedback parsed",
            extra={
                "critical_count": len(critical_issues),
                "high_count": len(high_issues),
                "medium_count": len(medium_issues),
                "low_count": len(low_issues),
                "feedback_length": len(formatted_feedback)
            }
        )
        
        return formatted_feedback
    
    async def _escalate_to_user(
        self,
        task: Task,
        final_code: GenerationResult,
        revision_history: List[RevisionEntry],
        agent_id: str
    ) -> None:
        """
        Escalate task to user after max iterations exceeded.
        
        Creates an escalation task in Memory Server with:
        - Complete revision history
        - Engineer reasoning for each attempt
        - Critic feedback for each attempt
        - Final code state
        
        The escalation task is assigned to "user" and marked with high priority
        to ensure it gets attention. All context is preserved in the task metadata
        for user review.
        
        Args:
            task: Original task
            final_code: Final code after all revisions
            revision_history: Complete revision history
            agent_id: Agent that performed refinement
            
        Raises:
            Exception: If escalation task creation fails
        """
        logger.warning(
            "Escalating to user after max iterations",
            extra={
                "task_id": task.id,
                "agent_id": agent_id,
                "revisions": len(revision_history),
                "max_iterations": self.max_iterations
            }
        )
        
        try:
            # Format revision history for user consumption
            formatted_history = self._format_revision_history(revision_history)
            
            # Build escalation message
            escalation_text = (
                f"ESCALATION: Task {task.id} requires user review\n\n"
                f"Original Task: {task.description}\n\n"
                f"Reason: Maximum revision iterations ({self.max_iterations}) exceeded\n\n"
                f"The Engineer agent attempted {len(revision_history)} revisions but was unable "
                f"to satisfy the Critic's requirements. Please review the revision history below "
                f"and provide guidance.\n\n"
                f"Revision History:\n{formatted_history}\n\n"
                f"Final Code State:\n"
            )
            
            # Add final code files to escalation text
            for file_path, content in final_code.files.items():
                escalation_text += f"\n--- {file_path} ---\n"
                # Truncate very long files
                if len(content) > 1000:
                    escalation_text += content[:1000] + "\n... (truncated)\n"
                else:
                    escalation_text += content + "\n"
            
            # Prepare metadata with full context
            escalation_metadata = {
                "escalation_type": "max_iterations_exceeded",
                "original_task_id": task.id,
                "original_task_type": task.task_type,
                "agent_id": agent_id,
                "revision_count": len(revision_history),
                "max_iterations": self.max_iterations,
                "final_code_files": list(final_code.files.keys()),
                "revision_history": [
                    {
                        "revision_number": rev.revision_number,
                        "timestamp": rev.timestamp,
                        "approved": rev.approved,
                        "feedback": rev.feedback,
                        "files": list(rev.code.keys()) if isinstance(rev.code, dict) else []
                    }
                    for rev in revision_history
                ],
                "requires_user_input": True
            }
            
            # Create escalation task in Memory Server
            escalation_task_id = await self.memory_client.create_task(
                text=escalation_text,
                assignee="user",
                priority="high",
                metadata=escalation_metadata
            )
            
            if escalation_task_id:
                logger.info(
                    "Escalation task created successfully",
                    extra={
                        "task_id": task.id,
                        "escalation_task_id": escalation_task_id,
                        "agent_id": agent_id
                    }
                )
                
                # Update original task status to indicate escalation
                await self.memory_client.update_task(
                    task_id=task.id,
                    status="needs_user_input",
                    metadata={
                        "escalated": True,
                        "escalation_task_id": escalation_task_id,
                        "escalation_reason": "max_iterations_exceeded",
                        "revision_count": len(revision_history)
                    }
                )
                
                logger.info(
                    "Original task updated with escalation status",
                    extra={
                        "task_id": task.id,
                        "escalation_task_id": escalation_task_id
                    }
                )
            else:
                logger.error(
                    "Failed to create escalation task",
                    extra={
                        "task_id": task.id,
                        "agent_id": agent_id
                    }
                )
                raise Exception("Failed to create escalation task in Memory Server")
                
        except Exception as e:
            logger.exception(
                "Escalation failed",
                extra={
                    "task_id": task.id,
                    "agent_id": agent_id,
                    "error": str(e)
                }
            )
            raise
    
    def _format_revision_history(self, revision_history: List[RevisionEntry]) -> str:
        """
        Format revision history for human-readable display.
        
        Creates a structured summary of all revision attempts including:
        - Revision number and timestamp
        - Files modified
        - Critic feedback received
        - Approval status
        
        Args:
            revision_history: List of revision entries
            
        Returns:
            Formatted string suitable for user review
        """
        if not revision_history:
            return "No revisions attempted."
        
        formatted_parts = []
        
        for rev in revision_history:
            # Format timestamp
            from datetime import datetime
            timestamp_str = datetime.fromtimestamp(rev.timestamp).strftime("%Y-%m-%d %H:%M:%S")
            
            # Build revision summary
            summary = f"\nRevision {rev.revision_number} ({timestamp_str}):\n"
            summary += f"  Status: {'APPROVED' if rev.approved else 'NEEDS REVISION'}\n"
            
            # List files
            if isinstance(rev.code, dict):
                summary += f"  Files: {', '.join(rev.code.keys())}\n"
            
            # Add feedback if present
            if rev.feedback:
                summary += f"  Critic Feedback:\n"
                # Indent feedback lines
                feedback_lines = rev.feedback.split('\n')
                for line in feedback_lines[:10]:  # Limit to first 10 lines
                    summary += f"    {line}\n"
                if len(feedback_lines) > 10:
                    summary += f"    ... ({len(feedback_lines) - 10} more lines)\n"
            else:
                summary += f"  Critic Feedback: None\n"
            
            formatted_parts.append(summary)
        
        return "\n".join(formatted_parts)
    
    async def _record_revision(
        self,
        task_id: str,
        revision: RevisionEntry
    ) -> None:
        """
        Record revision in Memory Server for history tracking.
        
        Persists revision data including:
        - Code snapshot
        - Feedback received
        - Timestamp
        - Approval status
        
        Args:
            task_id: ID of task being revised
            revision: Revision entry to record
        """
        # Placeholder - will be implemented in Task 3.5
        logger.debug(
            "Recording revision",
            extra={
                "task_id": task_id,
                "revision_number": revision.revision_number
            }
        )
        pass
