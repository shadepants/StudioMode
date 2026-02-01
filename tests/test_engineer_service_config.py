"""
Tests for Engineer Service Configuration and Feature Flags
==========================================================
Tests configuration validation, feature flag behavior, and graceful degradation.
"""

import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock, MagicMock
from .core.services.engineer_service import EngineerService
from .core.models.generation_context import GenerationContext, StyleGuide
from .core.models.generation_result import GenerationResult, RefinementResult


class TestConfigurationValidation:
    """Test configuration validation on service startup."""
    
    @patch('.core.config.settings.MAX_REVISION_ITERATIONS', 3)
    @patch('.core.config.settings.ENABLE_CONTEXT_GATHERING', True)
    @patch('.core.config.settings.ENABLE_REFINEMENT_LOOP', True)
    @patch('.core.config.settings.ENABLE_MULTI_FILE', False)
    def test_valid_configuration(self):
        """Test service starts with valid configuration."""
        # Should not raise any exceptions
        service = EngineerService()
        assert service.agent_id == "engineer-1"
    
    @patch('.core.config.settings.MAX_REVISION_ITERATIONS', 0)
    def test_invalid_max_revision_iterations(self):
        """Test service fails with invalid MAX_REVISION_ITERATIONS."""
        with pytest.raises(ValueError, match="MAX_REVISION_ITERATIONS must be >= 1"):
            EngineerService()
    
    @patch('.core.config.settings.ENABLE_CONTEXT_GATHERING', False)
    @patch('.core.config.settings.ENABLE_REFINEMENT_LOOP', False)
    @patch('.core.config.settings.MAX_REVISION_ITERATIONS', 3)
    def test_warning_both_features_disabled(self, caplog):
        """Test warning when both context gathering and refinement are disabled."""
        service = EngineerService()
        # Check that warning was logged
        assert any("basic generation mode" in record.message.lower() 
                  for record in caplog.records)
    
    @patch('.core.config.settings.ENABLE_MULTI_FILE', True)
    @patch('.core.config.settings.ENABLE_CONTEXT_GATHERING', False)
    @patch('.core.config.settings.MAX_REVISION_ITERATIONS', 3)
    def test_warning_multi_file_without_context(self, caplog):
        """Test warning when multi-file is enabled without context gathering."""
        service = EngineerService()
        # Check that warning was logged
        assert any("inconsistent results" in record.message.lower() 
                  for record in caplog.records)


class TestFeatureFlagBehavior:
    """Test feature flag behavior during task processing."""
    
    @pytest.fixture
    def mock_task(self):
        """Create a mock task for testing."""
        return {
            'id': 'test-task-123',
            'text': 'Generate a hello world function',
            'type': 'implementation',
            'metadata': {}
        }
    
    @pytest.fixture
    def mock_context(self):
        """Create a mock context."""
        return GenerationContext(
            task={'id': 'test-task-123'},
            similar_patterns=[],
            related_files={},
            style_guide=StyleGuide(),
            dependencies=[],
            total_tokens=0
        )
    
    @pytest.fixture
    def mock_generation_result(self):
        """Create a mock generation result."""
        return GenerationResult(
            task_id='test-task-123',
            files={'test.py': 'def hello(): pass'},
            explanation='Generated hello function',
            imports=[],
            revision_number=0,
            context_used=None,
            success=True,
            error_message=None
        )
    
    @pytest.mark.asyncio
    @patch('.core.config.settings.ENABLE_CONTEXT_GATHERING', False)
    @patch('.core.config.settings.ENABLE_REFINEMENT_LOOP', True)
    @patch('.core.config.settings.ENABLE_MULTI_FILE', False)
    @patch('.core.config.settings.MAX_REVISION_ITERATIONS', 3)
    async def test_context_gathering_disabled(
        self, mock_task, mock_generation_result
    ):
        """Test that context gathering is skipped when disabled."""
        service = EngineerService()
        
        # Mock the components
        service.context_gatherer.gather_context = AsyncMock()
        service.generation_engine.generate_code = AsyncMock(
            return_value=mock_generation_result
        )
        service.refinement_loop.refine_until_approved = AsyncMock(
            return_value=RefinementResult(
                final_code=mock_generation_result,
                iterations=0,
                critic_approved=False,
                escalated=False,
                revision_history=[]
            )
        )
        service.client.write_file = AsyncMock(return_value=True)
        service.update_task = AsyncMock()
        
        await service.process_task(mock_task)
        
        # Context gatherer should NOT be called
        service.context_gatherer.gather_context.assert_not_called()
        
        # Generation engine should be called with empty context
        call_args = service.generation_engine.generate_code.call_args
        context = call_args[1]['context']
        assert len(context.similar_patterns) == 0
        assert len(context.related_files) == 0
    
    @pytest.mark.asyncio
    @patch('.core.config.settings.ENABLE_CONTEXT_GATHERING', True)
    @patch('.core.config.settings.ENABLE_REFINEMENT_LOOP', False)
    @patch('.core.config.settings.ENABLE_MULTI_FILE', False)
    @patch('.core.config.settings.MAX_REVISION_ITERATIONS', 3)
    async def test_refinement_loop_disabled(
        self, mock_task, mock_context, mock_generation_result
    ):
        """Test that refinement loop is skipped when disabled."""
        service = EngineerService()
        
        # Mock the components
        service.context_gatherer.gather_context = AsyncMock(
            return_value=mock_context
        )
        service.generation_engine.generate_code = AsyncMock(
            return_value=mock_generation_result
        )
        service.refinement_loop.refine_until_approved = AsyncMock()
        service.client.write_file = AsyncMock(return_value=True)
        service.update_task = AsyncMock()
        
        await service.process_task(mock_task)
        
        # Refinement loop should NOT be called
        service.refinement_loop.refine_until_approved.assert_not_called()
        
        # Task should be marked as "review" status
        call_args = service.update_task.call_args_list[-1]
        assert call_args[0][1] == "review"
    
    @pytest.mark.asyncio
    @patch('.core.config.settings.ENABLE_CONTEXT_GATHERING', True)
    @patch('.core.config.settings.ENABLE_REFINEMENT_LOOP', True)
    @patch('.core.config.settings.ENABLE_MULTI_FILE', False)
    @patch('.core.config.settings.MAX_REVISION_ITERATIONS', 3)
    async def test_multi_file_disabled(
        self, mock_task, mock_context
    ):
        """Test that only first file is written when multi-file is disabled."""
        service = EngineerService()
        
        # Create a multi-file generation result
        multi_file_result = GenerationResult(
            task_id='test-task-123',
            files={
                'file1.py': 'content1',
                'file2.py': 'content2',
                'file3.py': 'content3'
            },
            explanation='Generated multiple files',
            imports=[],
            revision_number=0,
            context_used=None,
            success=True,
            error_message=None
        )
        
        # Mock the components
        service.context_gatherer.gather_context = AsyncMock(
            return_value=mock_context
        )
        service.generation_engine.generate_code = AsyncMock(
            return_value=multi_file_result
        )
        service.refinement_loop.refine_until_approved = AsyncMock(
            return_value=RefinementResult(
                final_code=multi_file_result,
                iterations=0,
                critic_approved=False,
                escalated=False,
                revision_history=[]
            )
        )
        service.client.write_file = AsyncMock(return_value=True)
        service.update_task = AsyncMock()
        
        await service.process_task(mock_task)
        
        # Only one file should be written
        assert service.client.write_file.call_count == 1
        
        # Should be the first file
        call_args = service.client.write_file.call_args
        assert call_args[0][0] == 'file1.py'


class TestMetricsCollection:
    """Test metrics collection during task processing."""
    
    @pytest.fixture
    def mock_task(self):
        """Create a mock task for testing."""
        return {
            'id': 'test-task-123',
            'text': 'Generate a hello world function',
            'type': 'implementation',
            'metadata': {}
        }
    
    @pytest.mark.asyncio
    @patch('.core.config.settings.ENABLE_CONTEXT_GATHERING', True)
    @patch('.core.config.settings.ENABLE_REFINEMENT_LOOP', True)
    @patch('.core.config.settings.ENABLE_MULTI_FILE', False)
    @patch('.core.config.settings.MAX_REVISION_ITERATIONS', 3)
    async def test_metrics_recorded_on_success(self, mock_task):
        """Test that metrics are recorded on successful task completion."""
        service = EngineerService()
        
        # Mock successful execution
        mock_context = GenerationContext(
            task=mock_task,
            similar_patterns=[],
            related_files={},
            style_guide=StyleGuide(),
            dependencies=[],
            total_tokens=0
        )
        mock_gen_result = GenerationResult(
            task_id='test-task-123',
            files={'test.py': 'def hello(): pass'},
            explanation='Generated',
            imports=[],
            revision_number=0,
            context_used=None,
            success=True,
            error_message=None
        )
        mock_refinement_result = RefinementResult(
            final_code=mock_gen_result,
            iterations=2,
            critic_approved=True,
            escalated=False,
            revision_history=[]
        )
        
        service.context_gatherer.gather_context = AsyncMock(
            return_value=mock_context
        )
        service.generation_engine.generate_code = AsyncMock(
            return_value=mock_gen_result
        )
        service.refinement_loop.refine_until_approved = AsyncMock(
            return_value=mock_refinement_result
        )
        service.client.write_file = AsyncMock(return_value=True)
        service.update_task = AsyncMock()
        
        # Reset metrics before test
        service.metrics.reset()
        
        await service.process_task(mock_task)
        
        # Check metrics were recorded
        metrics = service.get_metrics()
        assert "context_gathering" in metrics
        assert "code_generation" in metrics
        assert "refinement" in metrics
        assert "refinement_iterations" in metrics
        assert "task_completion" in metrics
        
        # Check success counts
        assert metrics["context_gathering"]["success_count"] == 1
        assert metrics["code_generation"]["success_count"] == 1
        assert metrics["refinement"]["success_count"] == 1
        assert metrics["task_completion"]["success_count"] == 1
        
        # Check iteration count
        assert metrics["refinement_iterations"]["total_iterations"] == 2
    
    @pytest.mark.asyncio
    @patch('.core.config.settings.ENABLE_CONTEXT_GATHERING', True)
    @patch('.core.config.settings.ENABLE_REFINEMENT_LOOP', True)
    @patch('.core.config.settings.MAX_REVISION_ITERATIONS', 3)
    async def test_metrics_recorded_on_failure(self, mock_task):
        """Test that metrics are recorded on task failure."""
        service = EngineerService()
        
        # Mock failure during generation
        service.context_gatherer.gather_context = AsyncMock(
            side_effect=Exception("Context gathering failed")
        )
        service.update_task = AsyncMock()
        
        # Reset metrics before test
        service.metrics.reset()
        
        # Task should fail but not crash
        await service.process_task(mock_task)
        
        # Check failure metrics
        metrics = service.get_metrics()
        assert "context_gathering" in metrics
        assert metrics["context_gathering"]["failure_count"] >= 1
        assert metrics["task_completion"]["failure_count"] == 1


class TestGracefulDegradation:
    """Test graceful degradation when features fail."""
    
    @pytest.fixture
    def mock_task(self):
        """Create a mock task for testing."""
        return {
            'id': 'test-task-123',
            'text': 'Generate a hello world function',
            'type': 'implementation',
            'metadata': {}
        }
    
    @pytest.mark.asyncio
    @patch('.core.config.settings.ENABLE_CONTEXT_GATHERING', True)
    @patch('.core.config.settings.ENABLE_REFINEMENT_LOOP', True)
    @patch('.core.config.settings.MAX_REVISION_ITERATIONS', 3)
    async def test_fallback_to_empty_context_on_failure(self, mock_task):
        """Test fallback to empty context when context gathering fails."""
        service = EngineerService()
        
        # Mock context gathering failure
        service.context_gatherer.gather_context = AsyncMock(
            side_effect=Exception("Vector store unavailable")
        )
        
        mock_gen_result = GenerationResult(
            task_id='test-task-123',
            files={'test.py': 'def hello(): pass'},
            explanation='Generated',
            imports=[],
            revision_number=0,
            context_used=None,
            success=True,
            error_message=None
        )
        
        service.generation_engine.generate_code = AsyncMock(
            return_value=mock_gen_result
        )
        service.refinement_loop.refine_until_approved = AsyncMock(
            return_value=RefinementResult(
                final_code=mock_gen_result,
                iterations=0,
                critic_approved=False,
                escalated=False,
                revision_history=[]
            )
        )
        service.client.write_file = AsyncMock(return_value=True)
        service.update_task = AsyncMock()
        
        # Should not raise exception
        await service.process_task(mock_task)
        
        # Generation should still be called with empty context
        service.generation_engine.generate_code.assert_called_once()
        call_args = service.generation_engine.generate_code.call_args
        context = call_args[1]['context']
        assert len(context.similar_patterns) == 0
    
    @pytest.mark.asyncio
    @patch('.core.config.settings.ENABLE_CONTEXT_GATHERING', True)
    @patch('.core.config.settings.ENABLE_REFINEMENT_LOOP', True)
    @patch('.core.config.settings.MAX_REVISION_ITERATIONS', 3)
    async def test_fallback_to_initial_code_on_refinement_failure(self, mock_task):
        """Test fallback to initial code when refinement fails."""
        service = EngineerService()
        
        mock_context = GenerationContext(
            task=mock_task,
            similar_patterns=[],
            related_files={},
            style_guide=StyleGuide(),
            dependencies=[],
            total_tokens=0
        )
        mock_gen_result = GenerationResult(
            task_id='test-task-123',
            files={'test.py': 'def hello(): pass'},
            explanation='Generated',
            imports=[],
            revision_number=0,
            context_used=None,
            success=True,
            error_message=None
        )
        
        service.context_gatherer.gather_context = AsyncMock(
            return_value=mock_context
        )
        service.generation_engine.generate_code = AsyncMock(
            return_value=mock_gen_result
        )
        # Mock refinement failure
        service.refinement_loop.refine_until_approved = AsyncMock(
            side_effect=Exception("Critic service unavailable")
        )
        service.client.write_file = AsyncMock(return_value=True)
        service.update_task = AsyncMock()
        
        # Should not raise exception
        await service.process_task(mock_task)
        
        # File should still be written with initial code
        service.client.write_file.assert_called_once()
        call_args = service.client.write_file.call_args
        assert call_args[0][1] == 'def hello(): pass'
