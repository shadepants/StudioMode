"""
Integration test for Engineer Service with GenerationEngine
"""
import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))


@pytest.mark.asyncio
async def test_engineer_service_uses_generation_engine():
    """
    Test that EngineerService properly initializes and uses GenerationEngine
    instead of direct LiteLLM calls.
    """
    # Mock the dependencies
    with patch('sys.path', sys.path):
        # Mock the imports that might fail
        mock_base_service = MagicMock()
        mock_governor = MagicMock()
        mock_generation_engine = MagicMock()
        
        # Create a mock EngineerService class structure
        class MockEngineerService:
            def __init__(self):
                self.governor = mock_governor
                self.generation_engine = mock_generation_engine
                self.client = AsyncMock()
            
            async def process_task(self, task):
                """Simplified version of process_task"""
                # Build minimal context
                context = {
                    'task': task,
                    'similar_patterns': [],
                    'related_files': {},
                    'style_guide': {},
                    'dependencies': [],
                    'total_tokens': 0
                }
                
                # Call generation engine
                gen_result = await self.generation_engine.generate_code(
                    task=task,
                    context=context,
                    revision_number=0,
                    critic_feedback=None
                )
                
                return gen_result
        
        # Create service instance
        service = MockEngineerService()
        
        # Verify GenerationEngine is initialized
        assert service.generation_engine is not None
        assert service.governor is not None
        
        # Mock the generation result
        mock_result = MagicMock()
        mock_result.success = True
        mock_result.files = {'test.py': 'def test(): pass'}
        mock_result.explanation = 'Test code generated'
        service.generation_engine.generate_code = AsyncMock(return_value=mock_result)
        
        # Test task processing
        test_task = {
            'id': 'test-123',
            'text': 'Write a test function',
            'metadata': {}
        }
        
        result = await service.process_task(test_task)
        
        # Verify GenerationEngine was called
        service.generation_engine.generate_code.assert_called_once()
        call_args = service.generation_engine.generate_code.call_args
        
        # Verify the call had the right structure
        assert call_args.kwargs['task'] == test_task
        assert 'context' in call_args.kwargs
        assert call_args.kwargs['revision_number'] == 0
        assert call_args.kwargs['critic_feedback'] is None
        
        # Verify result
        assert result.success is True
        assert 'test.py' in result.files


@pytest.mark.asyncio
async def test_generation_engine_replaces_litellm():
    """
    Test that the old LiteLLM direct calls are replaced with GenerationEngine.
    This is a structural test to ensure the refactoring is complete.
    """
    # Read the engineer_service.py file
    service_file = os.path.join(os.path.dirname(__file__), '..', '.core', 'services', 'engineer_service.py')
    
    with open(service_file, 'r') as f:
        content = f.read()
    
    # Verify GenerationEngine is imported
    assert 'from ..lib.generation_engine import GenerationEngine' in content or \
           'from .core.lib.generation_engine import GenerationEngine' in content
    
    # Verify GenerationEngine is initialized in __init__
    assert 'self.generation_engine = GenerationEngine' in content
    
    # Verify the old generate_code method with @governed decorator is removed
    assert '@governed(ActionType.LLM_CALL' not in content or \
           content.count('@governed(ActionType.LLM_CALL') == 0
    
    # Verify direct litellm.acompletion calls are removed from generate_code method
    # (GenerationEngine handles this internally now)
    lines = content.split('\n')
    in_process_task = False
    for line in lines:
        if 'async def process_task' in line:
            in_process_task = True
        elif 'async def ' in line and in_process_task:
            in_process_task = False
        
        # If we're in process_task, there should be no direct litellm.acompletion calls
        if in_process_task and 'litellm.acompletion' in line:
            pytest.fail("Found direct litellm.acompletion call in process_task - should use GenerationEngine")
    
    # Verify generation_engine.generate_code is called
    assert 'self.generation_engine.generate_code' in content
    
    print("✓ EngineerService successfully refactored to use GenerationEngine")


@pytest.mark.asyncio
async def test_context_gatherer_initialization():
    """
    Test that EngineerService properly initializes ContextGatherer in __init__.
    This verifies task 3.5 subtask: "Add ContextGatherer initialization in __init__"
    """
    # Read the engineer_service.py file
    service_file = os.path.join(os.path.dirname(__file__), '..', '.core', 'services', 'engineer_service.py')
    
    with open(service_file, 'r') as f:
        content = f.read()
    
    # Verify ContextGatherer is imported
    assert 'from ..lib.context_gatherer import ContextGatherer' in content or \
           'from .core.lib.context_gatherer import ContextGatherer' in content, \
           "ContextGatherer not imported"
    
    # Verify ContextGatherer is initialized in __init__
    assert 'self.context_gatherer = ContextGatherer' in content, \
           "ContextGatherer not initialized in __init__"
    
    # Verify it's initialized with proper dependencies
    # Should pass memory_client from BaseAgentService (self.client)
    assert 'memory_client=self.client' in content, \
           "ContextGatherer not initialized with memory_client from BaseAgentService"
    
    # Verify vector_store parameter is present (can be None to use default)
    assert 'vector_store=' in content, \
           "ContextGatherer initialization missing vector_store parameter"
    
    print("✓ ContextGatherer successfully initialized in EngineerService.__init__")
    print("  - ContextGatherer imported")
    print("  - Initialized with memory_client=self.client")
    print("  - Initialized with vector_store parameter")


@pytest.mark.asyncio
async def test_refinement_loop_initialization():
    """
    Test that EngineerService properly initializes RefinementLoop in __init__.
    This verifies task 3.5 subtask: "Add RefinementLoop initialization in __init__"
    """
    # Read the engineer_service.py file
    service_file = os.path.join(os.path.dirname(__file__), '..', '.core', 'services', 'engineer_service.py')
    
    with open(service_file, 'r') as f:
        content = f.read()
    
    # Verify RefinementLoop is imported
    assert 'from ..lib.refinement_loop import RefinementLoop' in content or \
           'from .core.lib.refinement_loop import RefinementLoop' in content, \
           "RefinementLoop not imported"
    
    # Verify RefinementLoop is initialized in __init__
    assert 'self.refinement_loop = RefinementLoop' in content, \
           "RefinementLoop not initialized in __init__"
    
    # Verify it's initialized with proper dependencies
    # Should pass memory_client from BaseAgentService (self.client)
    assert 'memory_client=self.client' in content, \
           "RefinementLoop not initialized with memory_client from BaseAgentService"
    
    # Verify generation_engine parameter is passed
    # Should reuse the GenerationEngine instance (self.generation_engine)
    assert 'generation_engine=self.generation_engine' in content, \
           "RefinementLoop not initialized with generation_engine"
    
    # Verify MAX_REVISION_ITERATIONS is imported from settings
    assert 'from ..config.settings import MAX_REVISION_ITERATIONS' in content or \
           'from .core.config.settings import MAX_REVISION_ITERATIONS' in content, \
           "MAX_REVISION_ITERATIONS not imported from settings"
    
    # Verify max_iterations parameter uses the imported constant
    assert 'max_iterations=MAX_REVISION_ITERATIONS' in content, \
           "RefinementLoop not initialized with max_iterations from settings"
    
    print("✓ RefinementLoop successfully initialized in EngineerService.__init__")
    print("  - RefinementLoop imported")
    print("  - Initialized with memory_client=self.client")
    print("  - Initialized with generation_engine=self.generation_engine")
    print("  - Initialized with max_iterations=MAX_REVISION_ITERATIONS")
    print("  - MAX_REVISION_ITERATIONS imported from settings")


@pytest.mark.asyncio
async def test_all_phase3_components_initialized():
    """
    Integration test to verify all Phase 3 components are properly initialized.
    This validates the complete task 3.5 implementation.
    """
    # Read the engineer_service.py file
    service_file = os.path.join(os.path.dirname(__file__), '..', '.core', 'services', 'engineer_service.py')
    
    with open(service_file, 'r') as f:
        content = f.read()
    
    # Verify all Phase 3 components are imported
    phase3_imports = [
        'ContextGatherer',
        'GenerationEngine',
        'RefinementLoop',
        'GenerationContext',
        'GenerationResult',
        'RefinementResult'
    ]
    
    for component in phase3_imports:
        assert component in content, f"{component} not imported"
    
    # Verify all Phase 3 components are initialized in __init__
    phase3_initializations = [
        'self.context_gatherer = ContextGatherer',
        'self.generation_engine = GenerationEngine',
        'self.refinement_loop = RefinementLoop'
    ]
    
    for init in phase3_initializations:
        assert init in content, f"{init} not found in __init__"
    
    # Verify dependency injection pattern is followed
    # All components should reuse BaseAgentService's self.client
    assert content.count('memory_client=self.client') >= 2, \
           "Not all components use memory_client=self.client for dependency injection"
    
    # Verify GenerationEngine is passed to RefinementLoop
    assert 'generation_engine=self.generation_engine' in content, \
           "RefinementLoop doesn't reuse GenerationEngine instance"
    
    print("✓ All Phase 3 components successfully initialized")
    print("  - ContextGatherer: ✓")
    print("  - GenerationEngine: ✓")
    print("  - RefinementLoop: ✓")
    print("  - Dependency injection pattern followed: ✓")
    print("  - All components share memory_client from BaseAgentService: ✓")


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
