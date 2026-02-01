"""
Unit tests for RefinementLoop
==============================
Tests for iterative code refinement with Critic feedback.
"""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime
import sys
import os

# Add project root and .core to path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
core_dir = os.path.join(project_root, ".core")
if project_root not in sys.path:
    sys.path.insert(0, project_root)
if core_dir not in sys.path:
    sys.path.insert(0, core_dir)

# Import using absolute imports from .core
from lib.refinement_loop import RefinementLoop
from models.generation_result import GenerationResult, RevisionEntry, RefinementResult
from models.task import Task


@pytest.fixture
def mock_memory_client():
    """Create mock Memory Server client."""
    client = AsyncMock()
    client.health_check = AsyncMock(return_value=True)
    return client


@pytest.fixture
def mock_generation_engine():
    """Create mock GenerationEngine."""
    engine = AsyncMock()
    return engine


@pytest.fixture
def sample_task():
    """Create sample task for testing."""
    return Task(
        id="task-123",
        task_type="code_generation",
        description="Implement user authentication",
        metadata={}
    )


@pytest.fixture
def sample_code():
    """Create sample GenerationResult."""
    return GenerationResult(
        task_id="task-123",
        files={"auth.py": "def authenticate(user): pass"},
        explanation="Basic authentication function",
        imports=["import hashlib"],
        revision_number=0
    )


class TestRefinementLoopInitialization:
    """Test RefinementLoop initialization."""
    
    def test_init_with_defaults(self):
        """Test initialization with default parameters."""
        loop = RefinementLoop()
        
        assert loop.memory_client is not None
        assert loop.generation_engine is not None
        assert loop.max_iterations == 3  # Default from settings
    
    def test_init_with_custom_clients(self, mock_memory_client, mock_generation_engine):
        """Test initialization with custom clients."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine,
            max_iterations=5
        )
        
        assert loop.memory_client is mock_memory_client
        assert loop.generation_engine is mock_generation_engine
        assert loop.max_iterations == 5
    
    def test_init_logs_configuration(self, caplog):
        """Test that initialization logs configuration."""
        with caplog.at_level("INFO"):
            loop = RefinementLoop(max_iterations=4)
        
        assert "RefinementLoop initialized" in caplog.text
        # Verify structured logging - check extra fields in log records
        assert len(caplog.records) > 0
        init_record = caplog.records[0]
        assert hasattr(init_record, 'max_iterations')
        assert init_record.max_iterations == 4


class TestRefineUntilApproved:
    """Test refine_until_approved method."""
    
    @pytest.mark.asyncio
    async def test_immediate_approval(
        self,
        mock_memory_client,
        mock_generation_engine,
        sample_task,
        sample_code
    ):
        """Test refinement when code is approved immediately."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine
        )
        
        # Mock immediate approval
        loop._execute_revision_cycle = AsyncMock(return_value={
            "code": sample_code,
            "approved": True,
            "feedback": None
        })
        
        result = await loop.refine_until_approved(
            task=sample_task,
            initial_code=sample_code,
            agent_id="engineer-1"
        )
        
        assert isinstance(result, RefinementResult)
        assert result.critic_approved is True
        assert result.escalated is False
        assert result.iterations == 1
        assert len(result.revision_history) == 1
        assert result.revision_history[0].approved is True
    
    @pytest.mark.asyncio
    async def test_approval_after_revisions(
        self,
        mock_memory_client,
        mock_generation_engine,
        sample_task,
        sample_code
    ):
        """Test refinement with multiple revisions before approval."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine,
            max_iterations=3
        )
        
        # Mock 2 rejections then approval
        call_count = 0
        async def mock_cycle(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                return {
                    "code": sample_code,
                    "approved": False,
                    "feedback": f"Revision {call_count} needed"
                }
            return {
                "code": sample_code,
                "approved": True,
                "feedback": None
            }
        
        loop._execute_revision_cycle = mock_cycle
        
        result = await loop.refine_until_approved(
            task=sample_task,
            initial_code=sample_code,
            agent_id="engineer-1"
        )
        
        assert result.critic_approved is True
        assert result.escalated is False
        assert result.iterations == 3
        assert len(result.revision_history) == 3
        assert result.revision_history[0].approved is False
        assert result.revision_history[1].approved is False
        assert result.revision_history[2].approved is True
    
    @pytest.mark.asyncio
    async def test_max_iterations_escalation(
        self,
        mock_memory_client,
        mock_generation_engine,
        sample_task,
        sample_code
    ):
        """Test escalation when max iterations reached."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine,
            max_iterations=2
        )
        
        # Mock always rejected
        loop._execute_revision_cycle = AsyncMock(return_value={
            "code": sample_code,
            "approved": False,
            "feedback": "Still needs work"
        })
        
        loop._escalate_to_user = AsyncMock()
        
        result = await loop.refine_until_approved(
            task=sample_task,
            initial_code=sample_code,
            agent_id="engineer-1"
        )
        
        assert result.critic_approved is False
        assert result.escalated is True
        assert result.iterations == 2
        assert len(result.revision_history) == 2
        
        # Verify escalation was called
        loop._escalate_to_user.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_timeout_handling(
        self,
        mock_memory_client,
        mock_generation_engine,
        sample_task,
        sample_code
    ):
        """Test timeout during refinement."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine
        )
        
        # Mock slow revision cycle
        async def slow_cycle(*args, **kwargs):
            await asyncio.sleep(200)  # Exceeds REVISION_TIMEOUT
            return {"code": sample_code, "approved": True, "feedback": None}
        
        loop._execute_revision_cycle = slow_cycle
        
        with pytest.raises(asyncio.TimeoutError):
            await loop.refine_until_approved(
                task=sample_task,
                initial_code=sample_code,
                agent_id="engineer-1"
            )
    
    @pytest.mark.asyncio
    async def test_exception_handling(
        self,
        mock_memory_client,
        mock_generation_engine,
        sample_task,
        sample_code
    ):
        """Test exception handling during refinement."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine
        )
        
        # Mock exception in revision cycle
        loop._execute_revision_cycle = AsyncMock(
            side_effect=Exception("Critic service unavailable")
        )
        
        with pytest.raises(Exception) as exc_info:
            await loop.refine_until_approved(
                task=sample_task,
                initial_code=sample_code,
                agent_id="engineer-1"
            )
        
        assert "Critic service unavailable" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_revision_history_tracking(
        self,
        mock_memory_client,
        mock_generation_engine,
        sample_task,
        sample_code
    ):
        """Test that revision history is properly tracked."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine,
            max_iterations=3
        )
        
        # Mock 3 revisions with different feedback
        call_count = 0
        async def mock_cycle(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            return {
                "code": GenerationResult(
                    task_id=sample_task.id,
                    files={"auth.py": f"# Revision {call_count}\npass"},
                    explanation=f"Revision {call_count}",
                    revision_number=call_count
                ),
                "approved": call_count == 3,
                "feedback": f"Feedback {call_count}" if call_count < 3 else None
            }
        
        loop._execute_revision_cycle = mock_cycle
        
        result = await loop.refine_until_approved(
            task=sample_task,
            initial_code=sample_code,
            agent_id="engineer-1"
        )
        
        # Verify history
        assert len(result.revision_history) == 3
        for i, entry in enumerate(result.revision_history, 1):
            assert entry.revision_number == i
            assert f"Revision {i}" in entry.code["auth.py"]
            if i < 3:
                assert entry.feedback == f"Feedback {i}"
                assert entry.approved is False
            else:
                assert entry.feedback is None
                assert entry.approved is True
            assert entry.timestamp > 0


class TestExecuteRevisionCycle:
    """Test _execute_revision_cycle method."""
    
    @pytest.mark.asyncio
    async def test_revision_cycle_placeholder(
        self,
        mock_memory_client,
        mock_generation_engine,
        sample_task,
        sample_code
    ):
        """Test revision cycle placeholder implementation."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine
        )
        
        result = await loop._execute_revision_cycle(
            task=sample_task,
            code=sample_code,
            iteration=1,
            agent_id="engineer-1"
        )
        
        # Verify placeholder returns expected structure
        assert "code" in result
        assert "approved" in result
        assert "feedback" in result
        assert result["approved"] is True  # Mock approval
    
    @pytest.mark.asyncio
    async def test_revision_cycle_approved_code(
        self,
        mock_memory_client,
        mock_generation_engine,
        sample_task,
        sample_code
    ):
        """Test revision cycle when code is approved by Critic."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine
        )
        
        # Mock Critic approval
        loop._submit_to_critic = AsyncMock(return_value={
            "status": "pass",
            "issues": [],
            "lint_score": 10.0
        })
        
        result = await loop._execute_revision_cycle(
            task=sample_task,
            code=sample_code,
            iteration=1,
            agent_id="engineer-1"
        )
        
        assert result["approved"] is True
        assert result["feedback"] is None
        assert result["code"] == sample_code
        
        # Verify Critic was called
        loop._submit_to_critic.assert_called_once_with(sample_task, sample_code)
    
    @pytest.mark.asyncio
    async def test_revision_cycle_needs_revision(
        self,
        mock_memory_client,
        mock_generation_engine,
        sample_task,
        sample_code
    ):
        """Test revision cycle when code needs revision."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine
        )
        
        # Mock Critic rejection with feedback
        loop._submit_to_critic = AsyncMock(return_value={
            "status": "failed",
            "issues": [
                {
                    "severity": "HIGH",
                    "category": "CODE",
                    "message": "Missing error handling",
                    "suggested_fix": "Add try-except blocks",
                    "blocks": True
                }
            ]
        })
        
        # Mock revised code generation
        revised_code = GenerationResult(
            task_id=sample_task.id,
            files={"auth.py": "def authenticate(user): try: pass\nexcept: pass"},
            explanation="Added error handling",
            revision_number=1
        )
        loop._generate_revision = AsyncMock(return_value=revised_code)
        
        result = await loop._execute_revision_cycle(
            task=sample_task,
            code=sample_code,
            iteration=1,
            agent_id="engineer-1"
        )
        
        assert result["approved"] is False
        assert result["feedback"] is not None
        assert "Missing error handling" in result["feedback"]
        assert result["code"] == revised_code
        
        # Verify revision was generated
        loop._generate_revision.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_revision_cycle_no_actionable_feedback(
        self,
        mock_memory_client,
        mock_generation_engine,
        sample_task,
        sample_code
    ):
        """Test revision cycle when Critic returns no actionable feedback."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine
        )
        
        # Mock Critic with no actionable feedback
        loop._submit_to_critic = AsyncMock(return_value={
            "status": "issues_found",
            "issues": [],  # No issues
            "lint_score": 9.5
        })
        
        result = await loop._execute_revision_cycle(
            task=sample_task,
            code=sample_code,
            iteration=1,
            agent_id="engineer-1"
        )
        
        # Should treat as approval when no actionable feedback
        assert result["approved"] is True
        assert result["feedback"] is None
        assert result["code"] == sample_code
    
    @pytest.mark.asyncio
    async def test_revision_cycle_critic_unavailable(
        self,
        mock_memory_client,
        mock_generation_engine,
        sample_task,
        sample_code
    ):
        """Test revision cycle when Critic service is unavailable."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine
        )
        
        # Mock Critic service failure
        loop._submit_to_critic = AsyncMock(
            side_effect=Exception("Critic service unavailable")
        )
        
        with pytest.raises(Exception) as exc_info:
            await loop._execute_revision_cycle(
                task=sample_task,
                code=sample_code,
                iteration=1,
                agent_id="engineer-1"
            )
        
        assert "Critic service unavailable" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_revision_cycle_generation_failure(
        self,
        mock_memory_client,
        mock_generation_engine,
        sample_task,
        sample_code
    ):
        """Test revision cycle when code generation fails."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine
        )
        
        # Mock Critic rejection
        loop._submit_to_critic = AsyncMock(return_value={
            "status": "failed",
            "issues": [
                {
                    "severity": "CRITICAL",
                    "category": "CODE",
                    "message": "Tests failed",
                    "blocks": True
                }
            ]
        })
        
        # Mock generation failure
        loop._generate_revision = AsyncMock(
            side_effect=Exception("LLM timeout")
        )
        
        with pytest.raises(Exception) as exc_info:
            await loop._execute_revision_cycle(
                task=sample_task,
                code=sample_code,
                iteration=1,
                agent_id="engineer-1"
            )
        
        assert "LLM timeout" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_revision_cycle_logging(
        self,
        mock_memory_client,
        mock_generation_engine,
        sample_task,
        sample_code,
        caplog
    ):
        """Test that revision cycle logs all state transitions."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine
        )
        
        # Mock Critic approval
        loop._submit_to_critic = AsyncMock(return_value={
            "status": "pass",
            "issues": []
        })
        
        with caplog.at_level("DEBUG"):
            await loop._execute_revision_cycle(
                task=sample_task,
                code=sample_code,
                iteration=1,
                agent_id="engineer-1"
            )
        
        # Verify logging
        assert "Executing revision cycle" in caplog.text
        assert "Submitting code to Critic" in caplog.text
        assert "Parsing Critic review result" in caplog.text
        assert "Code approved by Critic" in caplog.text


class TestParseCriticFeedback:
    """Test _parse_critic_feedback method."""
    
    def test_parse_pass_status_returns_none(
        self,
        mock_memory_client,
        mock_generation_engine
    ):
        """Test that 'pass' status returns None (no feedback needed)."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine
        )
        
        feedback_data = {
            "status": "pass",
            "issues": [],
            "lint_score": 10.0
        }
        
        result = loop._parse_critic_feedback(feedback_data)
        assert result is None
    
    def test_parse_empty_feedback_returns_none(
        self,
        mock_memory_client,
        mock_generation_engine
    ):
        """Test that empty feedback returns None."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine
        )
        
        feedback_data = {
            "status": "issues_found",
            "issues": [],
            "errors": []
        }
        
        result = loop._parse_critic_feedback(feedback_data)
        assert result is None
    
    def test_parse_critical_issues(
        self,
        mock_memory_client,
        mock_generation_engine
    ):
        """Test parsing of CRITICAL severity issues."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine
        )
        
        feedback_data = {
            "status": "failed",
            "issues": [
                {
                    "severity": "CRITICAL",
                    "category": "SECURITY",
                    "message": "SQL injection vulnerability detected",
                    "file": "auth.py",
                    "line": 42,
                    "suggested_fix": "Use parameterized queries",
                    "blocks": True
                }
            ]
        }
        
        result = loop._parse_critic_feedback(feedback_data)
        
        assert result is not None
        assert "CRITICAL ISSUES (must fix):" in result
        assert "SQL injection vulnerability detected" in result
        assert "File: auth.py" in result
        assert "Line: 42" in result
        assert "Suggestion: Use parameterized queries" in result
    
    def test_parse_multiple_severity_levels(
        self,
        mock_memory_client,
        mock_generation_engine
    ):
        """Test parsing of issues with multiple severity levels."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine
        )
        
        feedback_data = {
            "status": "issues_found",
            "issues": [
                {
                    "severity": "CRITICAL",
                    "category": "CODE",
                    "message": "Tests failed",
                    "file": "test_auth.py",
                    "blocks": True
                },
                {
                    "severity": "HIGH",
                    "category": "CODE",
                    "message": "Missing error handling",
                    "suggested_fix": "Add try-except blocks",
                    "blocks": True
                },
                {
                    "severity": "MEDIUM",
                    "category": "CODE",
                    "message": "Function too complex",
                    "blocks": True
                },
                {
                    "severity": "LOW",
                    "category": "CODE",
                    "message": "Consider adding docstring",
                    "blocks": False
                },
                {
                    "severity": "COSMETIC",
                    "category": "CODE",
                    "message": "Inconsistent spacing",
                    "blocks": False
                }
            ]
        }
        
        result = loop._parse_critic_feedback(feedback_data)
        
        assert result is not None
        assert "CRITICAL ISSUES (must fix):" in result
        assert "Tests failed" in result
        assert "HIGH PRIORITY ISSUES (should fix):" in result
        assert "Missing error handling" in result
        assert "MEDIUM PRIORITY ISSUES (recommended):" in result
        assert "Function too complex" in result
        assert "LOW PRIORITY SUGGESTIONS (optional):" in result
        assert "Consider adding docstring" in result
        assert "Inconsistent spacing" in result
    
    def test_parse_legacy_error_format(
        self,
        mock_memory_client,
        mock_generation_engine
    ):
        """Test parsing of legacy error format (backwards compatibility)."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine
        )
        
        feedback_data = {
            "status": "failed",
            "issues": [],  # No structured issues
            "errors": [
                "Flake8 errors detected",
                "Import statement not found"
            ]
        }
        
        result = loop._parse_critic_feedback(feedback_data)
        
        assert result is not None
        assert "ERRORS:" in result
        assert "Flake8 errors detected" in result
        assert "Import statement not found" in result
    
    def test_parse_test_failures(
        self,
        mock_memory_client,
        mock_generation_engine
    ):
        """Test parsing of test failures with output."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine
        )
        
        test_output = "FAILED test_auth.py::test_login - AssertionError: Expected True but got False\n" * 20
        
        feedback_data = {
            "status": "tests_failed",
            "issues": [
                {
                    "severity": "CRITICAL",
                    "category": "CODE",
                    "message": "Tests failed",
                    "blocks": True
                }
            ],
            "test_output": test_output
        }
        
        result = loop._parse_critic_feedback(feedback_data)
        
        assert result is not None
        assert "TEST FAILURES:" in result
        assert "FAILED test_auth.py::test_login" in result
        # Verify truncation
        assert "... (truncated)" in result
        assert len(result) < len(test_output) + 1000  # Should be truncated
    
    def test_parse_lint_score(
        self,
        mock_memory_client,
        mock_generation_engine
    ):
        """Test parsing of lint score."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine
        )
        
        feedback_data = {
            "status": "issues_found",
            "issues": [
                {
                    "severity": "HIGH",
                    "category": "CODE",
                    "message": "Lint errors detected",
                    "blocks": True
                }
            ],
            "lint_score": 7.5
        }
        
        result = loop._parse_critic_feedback(feedback_data)
        
        assert result is not None
        assert "Lint Score: 7.5/10.0" in result
    
    def test_parse_lint_score_perfect_not_shown(
        self,
        mock_memory_client,
        mock_generation_engine
    ):
        """Test that perfect lint score (10.0) is not shown."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine
        )
        
        feedback_data = {
            "status": "issues_found",
            "issues": [
                {
                    "severity": "LOW",
                    "category": "CODE",
                    "message": "Minor style issue",
                    "blocks": False
                }
            ],
            "lint_score": 10.0
        }
        
        result = loop._parse_critic_feedback(feedback_data)
        
        assert result is not None
        assert "Lint Score" not in result  # Perfect score not shown
    
    def test_parse_issues_without_optional_fields(
        self,
        mock_memory_client,
        mock_generation_engine
    ):
        """Test parsing issues that don't have file/line/suggested_fix."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine
        )
        
        feedback_data = {
            "status": "issues_found",
            "issues": [
                {
                    "severity": "HIGH",
                    "category": "CODE",
                    "message": "Missing error handling"
                    # No file, line, or suggested_fix
                }
            ]
        }
        
        result = loop._parse_critic_feedback(feedback_data)
        
        assert result is not None
        assert "Missing error handling" in result
        # Should not crash on missing optional fields
    
    def test_parse_feedback_logging(
        self,
        mock_memory_client,
        mock_generation_engine,
        caplog
    ):
        """Test that feedback parsing is logged."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine
        )
        
        feedback_data = {
            "status": "issues_found",
            "issues": [
                {
                    "severity": "CRITICAL",
                    "category": "CODE",
                    "message": "Critical issue",
                    "blocks": True
                },
                {
                    "severity": "HIGH",
                    "category": "CODE",
                    "message": "High priority issue",
                    "blocks": True
                }
            ]
        }
        
        with caplog.at_level("DEBUG"):
            result = loop._parse_critic_feedback(feedback_data)
        
        assert "Parsing critic feedback" in caplog.text
        
        # Verify structured logging
        info_records = [r for r in caplog.records if "Critic feedback parsed" in r.message]
        assert len(info_records) > 0
        info_record = info_records[0]
        assert hasattr(info_record, 'critical_count')
        assert info_record.critical_count == 1
        assert hasattr(info_record, 'high_count')
        assert info_record.high_count == 1
    
    def test_parse_mixed_issues_and_errors(
        self,
        mock_memory_client,
        mock_generation_engine
    ):
        """Test parsing when both structured issues and legacy errors exist."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine
        )
        
        feedback_data = {
            "status": "failed",
            "issues": [
                {
                    "severity": "HIGH",
                    "category": "CODE",
                    "message": "Structured issue",
                    "blocks": True
                }
            ],
            "errors": ["Legacy error message"]
        }
        
        result = loop._parse_critic_feedback(feedback_data)
        
        assert result is not None
        # Should prioritize structured issues over legacy errors
        assert "Structured issue" in result
        # Legacy errors should not appear when structured issues exist
        assert "ERRORS:" not in result or "Legacy error message" not in result


class TestEscalateToUser:
    """Test _escalate_to_user method."""
    
    @pytest.mark.asyncio
    async def test_escalate_placeholder(
        self,
        mock_memory_client,
        mock_generation_engine,
        sample_task,
        sample_code
    ):
        """Test escalation placeholder."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine
        )
        
        revision_history = [
            RevisionEntry(
                revision_number=1,
                code={"auth.py": "pass"},
                feedback="Needs work",
                timestamp=datetime.now().timestamp(),
                approved=False
            )
        ]
        
        # Should not raise exception
        await loop._escalate_to_user(
            task=sample_task,
            final_code=sample_code,
            revision_history=revision_history,
            agent_id="engineer-1"
        )
    
    @pytest.mark.asyncio
    async def test_escalate_creates_task(
        self,
        mock_memory_client,
        mock_generation_engine,
        sample_task,
        sample_code
    ):
        """Test that escalation creates a task in Memory Server."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine
        )
        
        revision_history = [
            RevisionEntry(
                revision_number=1,
                code={"auth.py": "def login(): pass"},
                feedback="Missing error handling",
                timestamp=datetime.now().timestamp(),
                approved=False
            ),
            RevisionEntry(
                revision_number=2,
                code={"auth.py": "def login(): try: pass\nexcept: pass"},
                feedback="Still needs improvement",
                timestamp=datetime.now().timestamp(),
                approved=False
            )
        ]
        
        # Mock create_task to return a task ID
        mock_memory_client.create_task = AsyncMock(return_value="escalation-task-123")
        mock_memory_client.update_task = AsyncMock(return_value=True)
        
        await loop._escalate_to_user(
            task=sample_task,
            final_code=sample_code,
            revision_history=revision_history,
            agent_id="engineer-1"
        )
        
        # Verify create_task was called
        mock_memory_client.create_task.assert_called_once()
        call_args = mock_memory_client.create_task.call_args
        
        # Check task parameters
        assert call_args.kwargs["assignee"] == "user"
        assert call_args.kwargs["priority"] == "high"
        assert "ESCALATION" in call_args.kwargs["text"]
        assert sample_task.id in call_args.kwargs["text"]
        
        # Check metadata
        metadata = call_args.kwargs["metadata"]
        assert metadata["escalation_type"] == "max_iterations_exceeded"
        assert metadata["original_task_id"] == sample_task.id
        assert metadata["agent_id"] == "engineer-1"
        assert metadata["revision_count"] == 2
        assert metadata["requires_user_input"] is True
    
    @pytest.mark.asyncio
    async def test_escalate_updates_original_task(
        self,
        mock_memory_client,
        mock_generation_engine,
        sample_task,
        sample_code
    ):
        """Test that escalation updates the original task status."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine
        )
        
        revision_history = [
            RevisionEntry(
                revision_number=1,
                code={"auth.py": "pass"},
                feedback="Needs work",
                timestamp=datetime.now().timestamp(),
                approved=False
            )
        ]
        
        mock_memory_client.create_task = AsyncMock(return_value="escalation-task-456")
        mock_memory_client.update_task = AsyncMock(return_value=True)
        
        await loop._escalate_to_user(
            task=sample_task,
            final_code=sample_code,
            revision_history=revision_history,
            agent_id="engineer-1"
        )
        
        # Verify update_task was called
        mock_memory_client.update_task.assert_called_once()
        call_args = mock_memory_client.update_task.call_args
        
        # Check update parameters
        assert call_args.kwargs["task_id"] == sample_task.id
        assert call_args.kwargs["status"] == "needs_user_input"
        
        # Check metadata
        metadata = call_args.kwargs["metadata"]
        assert metadata["escalated"] is True
        assert metadata["escalation_task_id"] == "escalation-task-456"
        assert metadata["escalation_reason"] == "max_iterations_exceeded"
        assert metadata["revision_count"] == 1
    
    @pytest.mark.asyncio
    async def test_escalate_includes_revision_history(
        self,
        mock_memory_client,
        mock_generation_engine,
        sample_task,
        sample_code
    ):
        """Test that escalation includes complete revision history."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine
        )
        
        revision_history = [
            RevisionEntry(
                revision_number=1,
                code={"auth.py": "version 1"},
                feedback="Feedback 1",
                timestamp=datetime.now().timestamp(),
                approved=False
            ),
            RevisionEntry(
                revision_number=2,
                code={"auth.py": "version 2", "utils.py": "helpers"},
                feedback="Feedback 2",
                timestamp=datetime.now().timestamp(),
                approved=False
            ),
            RevisionEntry(
                revision_number=3,
                code={"auth.py": "version 3"},
                feedback="Feedback 3",
                timestamp=datetime.now().timestamp(),
                approved=False
            )
        ]
        
        mock_memory_client.create_task = AsyncMock(return_value="escalation-task-789")
        mock_memory_client.update_task = AsyncMock(return_value=True)
        
        await loop._escalate_to_user(
            task=sample_task,
            final_code=sample_code,
            revision_history=revision_history,
            agent_id="engineer-1"
        )
        
        # Get the metadata from create_task call
        call_args = mock_memory_client.create_task.call_args
        metadata = call_args.kwargs["metadata"]
        
        # Verify revision history is included
        assert "revision_history" in metadata
        assert len(metadata["revision_history"]) == 3
        
        # Check first revision
        rev1 = metadata["revision_history"][0]
        assert rev1["revision_number"] == 1
        assert rev1["approved"] is False
        assert rev1["feedback"] == "Feedback 1"
        assert "auth.py" in rev1["files"]
        
        # Check second revision
        rev2 = metadata["revision_history"][1]
        assert rev2["revision_number"] == 2
        assert len(rev2["files"]) == 2
        assert "auth.py" in rev2["files"]
        assert "utils.py" in rev2["files"]
    
    @pytest.mark.asyncio
    async def test_escalate_includes_final_code(
        self,
        mock_memory_client,
        mock_generation_engine,
        sample_task,
        sample_code
    ):
        """Test that escalation includes final code state."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine
        )
        
        revision_history = [
            RevisionEntry(
                revision_number=1,
                code={"auth.py": "pass"},
                feedback="Needs work",
                timestamp=datetime.now().timestamp(),
                approved=False
            )
        ]
        
        mock_memory_client.create_task = AsyncMock(return_value="escalation-task-999")
        mock_memory_client.update_task = AsyncMock(return_value=True)
        
        await loop._escalate_to_user(
            task=sample_task,
            final_code=sample_code,
            revision_history=revision_history,
            agent_id="engineer-1"
        )
        
        # Get the escalation text
        call_args = mock_memory_client.create_task.call_args
        escalation_text = call_args.kwargs["text"]
        
        # Verify final code is included
        assert "Final Code State:" in escalation_text
        for file_path in sample_code.files.keys():
            assert file_path in escalation_text
    
    @pytest.mark.asyncio
    async def test_escalate_handles_long_files(
        self,
        mock_memory_client,
        mock_generation_engine,
        sample_task
    ):
        """Test that escalation truncates very long files."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine
        )
        
        # Create code with a very long file
        long_content = "x" * 2000
        long_code = GenerationResult(
            task_id=sample_task.id,
            files={"long_file.py": long_content},
            explanation="Test",
            imports=[],
            revision_number=0,
            context_used=None
        )
        
        revision_history = [
            RevisionEntry(
                revision_number=1,
                code={"long_file.py": long_content},
                feedback="Too long",
                timestamp=datetime.now().timestamp(),
                approved=False
            )
        ]
        
        mock_memory_client.create_task = AsyncMock(return_value="escalation-task-long")
        mock_memory_client.update_task = AsyncMock(return_value=True)
        
        await loop._escalate_to_user(
            task=sample_task,
            final_code=long_code,
            revision_history=revision_history,
            agent_id="engineer-1"
        )
        
        # Get the escalation text
        call_args = mock_memory_client.create_task.call_args
        escalation_text = call_args.kwargs["text"]
        
        # Verify file was truncated
        assert "truncated" in escalation_text
        # Full content should not be in escalation text
        assert long_content not in escalation_text
    
    @pytest.mark.asyncio
    async def test_escalate_raises_on_failure(
        self,
        mock_memory_client,
        mock_generation_engine,
        sample_task,
        sample_code
    ):
        """Test that escalation raises exception if task creation fails."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine
        )
        
        revision_history = [
            RevisionEntry(
                revision_number=1,
                code={"auth.py": "pass"},
                feedback="Needs work",
                timestamp=datetime.now().timestamp(),
                approved=False
            )
        ]
        
        # Mock create_task to return None (failure)
        mock_memory_client.create_task = AsyncMock(return_value=None)
        
        # Should raise exception
        with pytest.raises(Exception, match="Failed to create escalation task"):
            await loop._escalate_to_user(
                task=sample_task,
                final_code=sample_code,
                revision_history=revision_history,
                agent_id="engineer-1"
            )
    
    @pytest.mark.asyncio
    async def test_escalate_logs_appropriately(
        self,
        mock_memory_client,
        mock_generation_engine,
        sample_task,
        sample_code,
        caplog
    ):
        """Test that escalation logs appropriate messages."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine
        )
        
        revision_history = [
            RevisionEntry(
                revision_number=1,
                code={"auth.py": "pass"},
                feedback="Needs work",
                timestamp=datetime.now().timestamp(),
                approved=False
            )
        ]
        
        mock_memory_client.create_task = AsyncMock(return_value="escalation-task-log")
        mock_memory_client.update_task = AsyncMock(return_value=True)
        
        # Capture all log levels
        with caplog.at_level("DEBUG"):
            await loop._escalate_to_user(
                task=sample_task,
                final_code=sample_code,
                revision_history=revision_history,
                agent_id="engineer-1"
            )
        
        # Check warning log
        warning_logs = [r.message for r in caplog.records if r.levelname == "WARNING"]
        assert any("Escalating to user" in msg for msg in warning_logs)
        
        # Check info logs
        info_logs = [r.message for r in caplog.records if r.levelname == "INFO"]
        assert any("Escalation task created successfully" in msg for msg in info_logs)


class TestFormatRevisionHistory:
    """Test _format_revision_history method."""
    
    def test_format_empty_history(
        self,
        mock_memory_client,
        mock_generation_engine
    ):
        """Test formatting empty revision history."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine
        )
        
        result = loop._format_revision_history([])
        assert result == "No revisions attempted."
    
    def test_format_single_revision(
        self,
        mock_memory_client,
        mock_generation_engine
    ):
        """Test formatting single revision."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine
        )
        
        revision_history = [
            RevisionEntry(
                revision_number=1,
                code={"auth.py": "def login(): pass"},
                feedback="Missing error handling",
                timestamp=datetime.now().timestamp(),
                approved=False
            )
        ]
        
        result = loop._format_revision_history(revision_history)
        
        assert "Revision 1" in result
        assert "NEEDS REVISION" in result
        assert "auth.py" in result
        assert "Missing error handling" in result
    
    def test_format_multiple_revisions(
        self,
        mock_memory_client,
        mock_generation_engine
    ):
        """Test formatting multiple revisions."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine
        )
        
        revision_history = [
            RevisionEntry(
                revision_number=1,
                code={"auth.py": "version 1"},
                feedback="Feedback 1",
                timestamp=datetime.now().timestamp(),
                approved=False
            ),
            RevisionEntry(
                revision_number=2,
                code={"auth.py": "version 2"},
                feedback="Feedback 2",
                timestamp=datetime.now().timestamp(),
                approved=False
            ),
            RevisionEntry(
                revision_number=3,
                code={"auth.py": "version 3"},
                feedback=None,
                timestamp=datetime.now().timestamp(),
                approved=True
            )
        ]
        
        result = loop._format_revision_history(revision_history)
        
        # Check all revisions are included
        assert "Revision 1" in result
        assert "Revision 2" in result
        assert "Revision 3" in result
        
        # Check status
        assert result.count("NEEDS REVISION") == 2
        assert "APPROVED" in result
        
        # Check feedback
        assert "Feedback 1" in result
        assert "Feedback 2" in result
    
    def test_format_truncates_long_feedback(
        self,
        mock_memory_client,
        mock_generation_engine
    ):
        """Test that long feedback is truncated."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine
        )
        
        # Create feedback with many lines
        long_feedback = "\n".join([f"Line {i}" for i in range(20)])
        
        revision_history = [
            RevisionEntry(
                revision_number=1,
                code={"auth.py": "pass"},
                feedback=long_feedback,
                timestamp=datetime.now().timestamp(),
                approved=False
            )
        ]
        
        result = loop._format_revision_history(revision_history)
        
        # Should truncate to 10 lines
        assert "Line 0" in result
        assert "Line 9" in result
        assert "more lines" in result
        # Lines beyond 10 should not be fully included
        assert "Line 19" not in result


class TestRecordRevision:
    """Test _record_revision method."""
    
    @pytest.mark.asyncio
    async def test_record_revision_placeholder(
        self,
        mock_memory_client,
        mock_generation_engine
    ):
        """Test revision recording placeholder."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine
        )
        
        revision = RevisionEntry(
            revision_number=1,
            code={"auth.py": "pass"},
            feedback="Needs work",
            timestamp=datetime.now().timestamp(),
            approved=False
        )
        
        # Should not raise exception
        await loop._record_revision(
            task_id="task-123",
            revision=revision
        )


class TestLogging:
    """Test logging behavior."""
    
    @pytest.mark.asyncio
    async def test_logs_refinement_start(
        self,
        mock_memory_client,
        mock_generation_engine,
        sample_task,
        sample_code,
        caplog
    ):
        """Test that refinement start is logged."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine
        )
        
        loop._execute_revision_cycle = AsyncMock(return_value={
            "code": sample_code,
            "approved": True,
            "feedback": None
        })
        
        with caplog.at_level("INFO"):
            await loop.refine_until_approved(
                task=sample_task,
                initial_code=sample_code,
                agent_id="engineer-1"
            )
        
        assert "Starting refinement loop" in caplog.text
        # Verify structured logging - check extra fields in log records
        start_records = [r for r in caplog.records if "Starting refinement loop" in r.message]
        assert len(start_records) > 0
        start_record = start_records[0]
        assert hasattr(start_record, 'task_id')
        assert start_record.task_id == "task-123"
    
    @pytest.mark.asyncio
    async def test_logs_approval(
        self,
        mock_memory_client,
        mock_generation_engine,
        sample_task,
        sample_code,
        caplog
    ):
        """Test that approval is logged."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine
        )
        
        loop._execute_revision_cycle = AsyncMock(return_value={
            "code": sample_code,
            "approved": True,
            "feedback": None
        })
        
        with caplog.at_level("INFO"):
            await loop.refine_until_approved(
                task=sample_task,
                initial_code=sample_code,
                agent_id="engineer-1"
            )
        
        assert "Code approved by Critic" in caplog.text
    
    @pytest.mark.asyncio
    async def test_logs_escalation(
        self,
        mock_memory_client,
        mock_generation_engine,
        sample_task,
        sample_code,
        caplog
    ):
        """Test that escalation is logged."""
        loop = RefinementLoop(
            memory_client=mock_memory_client,
            generation_engine=mock_generation_engine,
            max_iterations=1
        )
        
        loop._execute_revision_cycle = AsyncMock(return_value={
            "code": sample_code,
            "approved": False,
            "feedback": "Still needs work"
        })
        
        loop._escalate_to_user = AsyncMock()
        
        with caplog.at_level("WARNING"):
            await loop.refine_until_approved(
                task=sample_task,
                initial_code=sample_code,
                agent_id="engineer-1"
            )
        
        assert "Max iterations reached" in caplog.text
        assert "escalating to user" in caplog.text.lower()
