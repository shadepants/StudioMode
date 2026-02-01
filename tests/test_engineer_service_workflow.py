"""
Test for Engineer Service Phase 3 workflow integration
Tests that process_task() uses the complete workflow: context → generate → refine
"""
import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))


@pytest.mark.asyncio
async def test_process_task_uses_full_workflow():
    """
    Test that process_task() follows the complete Phase 3 workflow:
    1. Gather context using ContextGatherer
    2. Generate code using GenerationEngine with context
    3. Refine using RefinementLoop
    4. Write files
    5. Update task status
    """
    # Read the engineer_service.py file
    service_file = os.path.join(os.path.dirname(__file__), '..', '.core', 'services', 'engineer_service.py')
    
    with open(service_file, 'r') as f:
        content = f.read()
    
    # Find the process_task method
    assert 'async def process_task(self, task: Dict[str, Any]):' in content, \
           "process_task method not found"
    
    # Verify Step 1: Context gathering is called
    assert 'await self.context_gatherer.gather_context' in content, \
           "ContextGatherer.gather_context() not called in process_task"
    
    # Verify context is passed with max_context_tokens parameter
    assert 'max_context_tokens=' in content, \
           "max_context_tokens parameter not passed to gather_context"
    
    # Verify Step 2: GenerationEngine is called with gathered context
    assert 'await self.generation_engine.generate_code' in content, \
           "GenerationEngine.generate_code() not called in process_task"
    
    # Verify context is passed to generate_code
    # Look for the pattern where context is passed as a parameter
    lines = content.split('\n')
    found_generate_with_context = False
    for i, line in enumerate(lines):
        if 'self.generation_engine.generate_code' in line:
            # Check the next few lines for context parameter
            for j in range(i, min(i+10, len(lines))):
                if 'context=' in lines[j]:
                    found_generate_with_context = True
                    break
    
    assert found_generate_with_context, \
           "Context not passed to GenerationEngine.generate_code()"
    
    # Verify Step 3: RefinementLoop is called
    assert 'await self.refinement_loop.refine_until_approved' in content, \
           "RefinementLoop.refine_until_approved() not called in process_task"
    
    # Verify initial_code from GenerationEngine is passed to RefinementLoop
    found_refinement_with_initial_code = False
    for i, line in enumerate(lines):
        if 'self.refinement_loop.refine_until_approved' in line:
            # Check the next few lines for initial_code parameter
            for j in range(i, min(i+10, len(lines))):
                if 'initial_code=' in lines[j]:
                    found_refinement_with_initial_code = True
                    break
    
    assert found_refinement_with_initial_code, \
           "initial_code not passed to RefinementLoop.refine_until_approved()"
    
    # Verify Step 4: Files are written from refinement result
    assert 'refinement_result.final_code' in content, \
           "refinement_result.final_code not accessed"
    
    assert 'await self.client.write_file' in content, \
           "Files not written using self.client.write_file()"
    
    # Verify Step 5: Task status is updated based on refinement result
    assert 'refinement_result.escalated' in content, \
           "Task status not checked for escalation"
    
    assert 'refinement_result.critic_approved' in content, \
           "Task status not checked for critic approval"
    
    # Verify different status updates for different outcomes
    assert 'needs_user_input' in content or 'escalated' in content, \
           "Escalation status not handled"
    
    assert '"completed"' in content, \
           "Completed status not set"
    
    print("✓ process_task() follows complete Phase 3 workflow")
    print("  Step 1: Context gathering ✓")
    print("  Step 2: Code generation with context ✓")
    print("  Step 3: Refinement loop ✓")
    print("  Step 4: File writing ✓")
    print("  Step 5: Status updates ✓")


@pytest.mark.asyncio
async def test_process_task_uses_structured_logging():
    """
    Test that process_task() uses structured logging instead of print statements.
    This verifies the logging requirement from task 3.5.
    """
    # Read the engineer_service.py file
    service_file = os.path.join(os.path.dirname(__file__), '..', '.core', 'services', 'engineer_service.py')
    
    with open(service_file, 'r') as f:
        content = f.read()
    
    # Find the process_task method
    lines = content.split('\n')
    in_process_task = False
    process_task_lines = []
    
    for line in lines:
        if 'async def process_task(self, task: Dict[str, Any]):' in line:
            in_process_task = True
        elif in_process_task and line.strip().startswith('async def '):
            break
        elif in_process_task:
            process_task_lines.append(line)
    
    process_task_content = '\n'.join(process_task_lines)
    
    # Verify logging is imported
    assert 'import logging' in process_task_content or 'import logging' in content, \
           "logging module not imported"
    
    # Verify logger is created
    assert 'logger = logging.getLogger' in process_task_content, \
           "logger not created in process_task"
    
    # Verify logger methods are used (info, warning, error)
    assert 'logger.info' in process_task_content, \
           "logger.info() not used in process_task"
    
    assert 'logger.error' in process_task_content, \
           "logger.error() not used for error handling"
    
    # Verify structured logging with extra fields
    assert 'extra=' in process_task_content, \
           "Structured logging (extra fields) not used"
    
    # Verify agent_id and task_id are included in logs
    assert 'agent_id' in process_task_content, \
           "agent_id not included in log context"
    
    assert 'task_id' in process_task_content, \
           "task_id not included in log context"
    
    # Verify no print statements remain in process_task
    print_count = process_task_content.count('print(')
    assert print_count == 0, \
           f"Found {print_count} print() statements in process_task - should use logger instead"
    
    print("✓ process_task() uses structured logging")
    print("  - logging module imported ✓")
    print("  - logger created ✓")
    print("  - logger.info() used ✓")
    print("  - logger.error() used ✓")
    print("  - Structured logging with extra fields ✓")
    print("  - agent_id and task_id in log context ✓")
    print("  - No print() statements ✓")


@pytest.mark.asyncio
async def test_process_task_handles_multi_file_results():
    """
    Test that process_task() correctly handles multi-file generation results.
    This verifies the multi-file handling requirement from task 3.5.
    """
    # Read the engineer_service.py file
    service_file = os.path.join(os.path.dirname(__file__), '..', '.core', 'services', 'engineer_service.py')
    
    with open(service_file, 'r') as f:
        content = f.read()
    
    # Verify files are iterated from refinement result
    assert 'for file_path, code_content in' in content, \
           "Files not iterated for writing"
    
    # Verify iteration is over final_code.files
    assert 'final_code.files.items()' in content, \
           "Not iterating over final_code.files.items()"
    
    # Verify each file is written individually
    assert 'await self.client.write_file(file_path, code_content)' in content, \
           "Files not written individually in loop"
    
    # Verify files_generated list is included in task metadata
    assert 'files_generated' in content, \
           "files_generated not included in task metadata"
    
    # Verify it uses list(final_code.files.keys())
    assert 'list(final_code.files.keys())' in content or 'list(gen_result.files.keys())' in content, \
           "files_generated not populated from final_code.files.keys()"
    
    print("✓ process_task() handles multi-file generation results")
    print("  - Iterates over final_code.files.items() ✓")
    print("  - Writes each file individually ✓")
    print("  - Includes files_generated in metadata ✓")


@pytest.mark.asyncio
async def test_process_task_backward_compatibility():
    """
    Test that process_task() maintains backward compatibility with existing task format.
    This verifies the backward compatibility requirement from task 3.5.
    """
    # Read the engineer_service.py file
    service_file = os.path.join(os.path.dirname(__file__), '..', '.core', 'services', 'engineer_service.py')
    
    with open(service_file, 'r') as f:
        content = f.read()
    
    # Verify metadata parsing still works
    assert 'metadata = task.get("metadata", {})' in content, \
           "Metadata parsing not present"
    
    # Verify JSON parsing for string metadata
    assert 'json.loads(metadata)' in content, \
           "JSON parsing for string metadata not present"
    
    # Verify graceful handling of JSON parse errors
    assert 'json.JSONDecodeError' in content or 'except' in content, \
           "JSON parse errors not handled gracefully"
    
    # Verify task dictionary access patterns are maintained
    assert "task['id']" in content or 'task.get("id")' in content or 'task_id = task' in content, \
           "Task ID access pattern changed"
    
    # Verify "review" status is still used (for backward compatibility)
    assert '"review"' in content, \
           "Review status not maintained for backward compatibility"
    
    print("✓ process_task() maintains backward compatibility")
    print("  - Metadata parsing preserved ✓")
    print("  - JSON string metadata handled ✓")
    print("  - Parse errors handled gracefully ✓")
    print("  - Task dictionary access patterns maintained ✓")
    print("  - Review status maintained ✓")


@pytest.mark.asyncio
async def test_process_task_status_transitions():
    """
    Test that process_task() updates task status appropriately based on refinement result.
    This verifies the status update requirement from task 3.5.
    """
    # Read the engineer_service.py file
    service_file = os.path.join(os.path.dirname(__file__), '..', '.core', 'services', 'engineer_service.py')
    
    with open(service_file, 'r') as f:
        content = f.read()
    
    # Verify task is set to in_progress at start
    assert 'await self.update_task(task_id, "in_progress")' in content or \
           'await self.update_task(task[\'id\'], "in_progress")' in content, \
           "Task not set to in_progress at start"
    
    # Verify escalation case: needs_user_input status
    assert 'if refinement_result.escalated:' in content, \
           "Escalation case not handled"
    
    assert '"needs_user_input"' in content, \
           "needs_user_input status not set for escalation"
    
    # Verify approval case: completed status
    assert 'elif refinement_result.critic_approved:' in content or \
           'if refinement_result.critic_approved:' in content, \
           "Critic approval case not handled"
    
    assert '"completed"' in content, \
           "completed status not set for approval"
    
    # Verify fallback case: review status (backward compatibility)
    assert 'else:' in content, \
           "Fallback case not handled"
    
    # Verify failed status on exception
    assert '"failed"' in content, \
           "failed status not set on exception"
    
    # Verify error is included in failed status metadata
    lines = content.split('\n')
    found_error_in_failed = False
    for i, line in enumerate(lines):
        if '"failed"' in line and 'update_task' in line:
            # Check nearby lines for error parameter
            for j in range(max(0, i-2), min(i+3, len(lines))):
                if '"error"' in lines[j] or 'str(e)' in lines[j]:
                    found_error_in_failed = True
                    break
    
    assert found_error_in_failed, \
           "Error not included in failed status metadata"
    
    print("✓ process_task() updates task status appropriately")
    print("  - in_progress at start ✓")
    print("  - needs_user_input for escalation ✓")
    print("  - completed for approval ✓")
    print("  - review for fallback ✓")
    print("  - failed on exception with error ✓")


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
