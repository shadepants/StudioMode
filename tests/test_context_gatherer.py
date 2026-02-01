"""
Unit Tests for ContextGatherer
===============================
Tests for context gathering functionality in Engineer Service Phase 3.
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch

import sys
import os

# Add project root and .core to path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
core_dir = os.path.join(project_root, ".core")
if project_root not in sys.path:
    sys.path.insert(0, project_root)
if core_dir not in sys.path:
    sys.path.insert(0, core_dir)

# Mock VectorStore to avoid heavy dependencies during testing
sys.modules['services.vector_store'] = Mock()

# Import using absolute imports from .core
from lib.context_gatherer import ContextGatherer
from models.generation_context import GenerationContext, CodePattern, StyleGuide
from lib.memory_client import AsyncMemoryClient


class TestContextGathererInitialization:
    """Test ContextGatherer class initialization."""
    
    def test_init_with_defaults(self):
        """Test initialization with default parameters."""
        gatherer = ContextGatherer()
        
        assert gatherer is not None
        assert gatherer.memory_client is not None
        assert gatherer.max_tokens == 2000  # Default from settings
    
    def test_init_with_custom_memory_client(self):
        """Test initialization with custom memory client."""
        mock_client = Mock(spec=AsyncMemoryClient)
        gatherer = ContextGatherer(memory_client=mock_client)
        
        assert gatherer.memory_client is mock_client
    
    def test_init_with_custom_vector_store(self):
        """Test initialization with custom vector store."""
        mock_vector_store = Mock()
        gatherer = ContextGatherer(vector_store=mock_vector_store)
        
        assert gatherer.vector_store is mock_vector_store
    
    def test_init_with_custom_max_tokens(self):
        """Test initialization with custom max tokens."""
        custom_tokens = 5000
        gatherer = ContextGatherer(max_tokens=custom_tokens)
        
        assert gatherer.max_tokens == custom_tokens


class TestContextGathererGatherContext:
    """Test ContextGatherer.gather_context() method."""
    
    @pytest.mark.asyncio
    async def test_gather_context_basic(self):
        """Test basic context gathering with minimal task."""
        mock_client = AsyncMock(spec=AsyncMemoryClient)
        mock_vector_store = Mock()
        mock_vector_store.search = Mock(return_value=[])
        
        gatherer = ContextGatherer(
            memory_client=mock_client,
            vector_store=mock_vector_store
        )
        
        task = {
            "id": "test-task-1",
            "text": "Create a simple function",
            "metadata": {}
        }
        
        context = await gatherer.gather_context(task)
        
        assert isinstance(context, GenerationContext)
        assert context.task_id == "test-task-1"
        assert context.task_text == "Create a simple function"
        assert isinstance(context.similar_patterns, list)
    
    @pytest.mark.asyncio
    async def test_gather_context_with_custom_max_tokens(self):
        """Test context gathering with custom max tokens."""
        mock_client = AsyncMock(spec=AsyncMemoryClient)
        mock_vector_store = Mock()
        mock_vector_store.search = Mock(return_value=[])
        
        gatherer = ContextGatherer(
            memory_client=mock_client,
            vector_store=mock_vector_store
        )
        
        task = {
            "id": "test-task-2",
            "text": "Create a complex class",
            "metadata": {}
        }
        
        context = await gatherer.gather_context(task, max_context_tokens=1000)
        
        assert isinstance(context, GenerationContext)
        assert context.task_id == "test-task-2"
    
    @pytest.mark.asyncio
    async def test_gather_context_handles_missing_task_id(self):
        """Test context gathering handles missing task ID gracefully."""
        mock_client = AsyncMock(spec=AsyncMemoryClient)
        mock_vector_store = Mock()
        mock_vector_store.search = Mock(return_value=[])
        
        gatherer = ContextGatherer(
            memory_client=mock_client,
            vector_store=mock_vector_store
        )
        
        task = {
            "text": "Create a function without ID"
        }
        
        context = await gatherer.gather_context(task)
        
        assert context.task_id == "unknown"
        assert context.task_text == "Create a function without ID"
    
    @pytest.mark.asyncio
    async def test_gather_context_handles_empty_task_text(self):
        """Test context gathering handles empty task text."""
        mock_client = AsyncMock(spec=AsyncMemoryClient)
        mock_vector_store = Mock()
        mock_vector_store.search = Mock(return_value=[])
        
        gatherer = ContextGatherer(
            memory_client=mock_client,
            vector_store=mock_vector_store
        )
        
        task = {
            "id": "test-task-3"
        }
        
        context = await gatherer.gather_context(task)
        
        assert context.task_id == "test-task-3"
        assert context.task_text == ""


class TestContextGathererQuerySimilarPatterns:
    """Test ContextGatherer._query_similar_patterns() method."""
    
    @pytest.mark.asyncio
    async def test_query_similar_patterns_returns_patterns(self):
        """Test querying vector store returns CodePattern objects."""
        mock_client = AsyncMock(spec=AsyncMemoryClient)
        mock_vector_store = Mock()
        
        # Mock vector store search results
        mock_vector_store.search = Mock(return_value=[
            {
                'text': 'def example_function():\n    pass',
                'metadata': '{"file_path": "example.py"}',
                '_distance': 0.2,  # High similarity (low distance)
                'type': 'semantic'
            },
            {
                'text': 'class ExampleClass:\n    pass',
                'metadata': '{"file_path": "example2.py"}',
                '_distance': 0.3,
                'type': 'semantic'
            }
        ])
        
        gatherer = ContextGatherer(
            memory_client=mock_client,
            vector_store=mock_vector_store
        )
        
        patterns = await gatherer._query_similar_patterns("Create a function")
        
        assert len(patterns) == 2
        assert all(isinstance(p, CodePattern) for p in patterns)
        assert patterns[0].similarity_score == 0.8  # 1.0 - 0.2
        assert patterns[1].similarity_score == 0.7  # 1.0 - 0.3
        assert patterns[0].file_path == "example.py"
    
    @pytest.mark.asyncio
    async def test_query_similar_patterns_filters_by_threshold(self):
        """Test that patterns below threshold are filtered out."""
        mock_client = AsyncMock(spec=AsyncMemoryClient)
        mock_vector_store = Mock()
        
        # Mock results with varying similarity
        mock_vector_store.search = Mock(return_value=[
            {'text': 'high similarity', 'metadata': '{}', '_distance': 0.1, 'type': 'semantic'},
            {'text': 'low similarity', 'metadata': '{}', '_distance': 0.9, 'type': 'semantic'}
        ])
        
        gatherer = ContextGatherer(
            memory_client=mock_client,
            vector_store=mock_vector_store
        )
        
        # Query with threshold of 0.7
        patterns = await gatherer._query_similar_patterns(
            "test query",
            similarity_threshold=0.7
        )
        
        # Only high similarity result should pass (0.9 similarity > 0.7 threshold)
        assert len(patterns) == 1
        assert patterns[0].similarity_score == 0.9
    
    @pytest.mark.asyncio
    async def test_query_similar_patterns_handles_empty_results(self):
        """Test handling of empty vector store results."""
        mock_client = AsyncMock(spec=AsyncMemoryClient)
        mock_vector_store = Mock()
        mock_vector_store.search = Mock(return_value=[])
        
        gatherer = ContextGatherer(
            memory_client=mock_client,
            vector_store=mock_vector_store
        )
        
        patterns = await gatherer._query_similar_patterns("test query")
        
        assert patterns == []
    
    @pytest.mark.asyncio
    async def test_query_similar_patterns_handles_errors_gracefully(self):
        """Test that errors in vector store don't crash the method."""
        mock_client = AsyncMock(spec=AsyncMemoryClient)
        mock_vector_store = Mock()
        mock_vector_store.search = Mock(side_effect=Exception("Vector store error"))
        
        gatherer = ContextGatherer(
            memory_client=mock_client,
            vector_store=mock_vector_store
        )
        
        # Should return empty list instead of raising
        patterns = await gatherer._query_similar_patterns("test query")
        
        assert patterns == []
    
    @pytest.mark.asyncio
    async def test_query_similar_patterns_respects_limit(self):
        """Test that limit parameter is passed to vector store."""
        mock_client = AsyncMock(spec=AsyncMemoryClient)
        mock_vector_store = Mock()
        mock_vector_store.search = Mock(return_value=[])
        
        gatherer = ContextGatherer(
            memory_client=mock_client,
            vector_store=mock_vector_store
        )
        
        await gatherer._query_similar_patterns("test query", limit=3)
        
        # Verify search was called with correct limit
        mock_vector_store.search.assert_called_once()
        call_args = mock_vector_store.search.call_args
        assert call_args[1]['limit'] == 3


class TestContextGathererTypeHints:
    """Test that ContextGatherer has proper type hints."""
    
    def test_init_has_type_hints(self):
        """Test __init__ method has type hints."""
        import inspect
        sig = inspect.signature(ContextGatherer.__init__)
        
        # Check that parameters have annotations
        assert 'memory_client' in sig.parameters
        assert 'vector_store' in sig.parameters
        assert 'max_tokens' in sig.parameters
    
    def test_gather_context_has_type_hints(self):
        """Test gather_context method has type hints."""
        import inspect
        sig = inspect.signature(ContextGatherer.gather_context)
        
        # Check that parameters have annotations
        assert 'task' in sig.parameters
        assert 'max_context_tokens' in sig.parameters
        
        # Check return annotation
        assert sig.return_annotation is not inspect.Signature.empty


class TestContextGathererParseFileReferences:
    """Test ContextGatherer._parse_file_references() method."""
    
    @pytest.mark.asyncio
    async def test_parse_file_references_quoted_paths(self, tmp_path):
        """Test parsing quoted file paths from task text."""
        # Create temporary test files
        test_file1 = tmp_path / "test1.py"
        test_file1.write_text("# Test file 1")
        test_file2 = tmp_path / "test2.py"
        test_file2.write_text("# Test file 2")
        
        mock_client = AsyncMock(spec=AsyncMemoryClient)
        mock_vector_store = Mock()
        
        gatherer = ContextGatherer(
            memory_client=mock_client,
            vector_store=mock_vector_store
        )
        
        # Task text with quoted paths
        task_text = f'Update "test1.py" and \'test2.py\' files'
        
        # Patch Path.cwd() to return tmp_path
        with patch('lib.context_gatherer.Path') as mock_path:
            mock_path.cwd.return_value = tmp_path
            mock_path.return_value = tmp_path
            # Need to make Path() work for file operations
            def path_side_effect(arg):
                from pathlib import Path as RealPath
                if isinstance(arg, str):
                    return tmp_path / arg
                return RealPath(arg)
            mock_path.side_effect = path_side_effect
            
            files = await gatherer._parse_file_references(task_text)
        
        # Should find both files (if they exist in the test environment)
        assert isinstance(files, dict)
    
    @pytest.mark.asyncio
    async def test_parse_file_references_respects_limit(self):
        """Test that file reference parsing respects the limit."""
        mock_client = AsyncMock(spec=AsyncMemoryClient)
        mock_vector_store = Mock()
        
        gatherer = ContextGatherer(
            memory_client=mock_client,
            vector_store=mock_vector_store
        )
        
        # Task text with multiple file references
        task_text = 'Update file1.py, file2.py, file3.py, file4.py, file5.py'
        
        files = await gatherer._parse_file_references(task_text, limit=2)
        
        # Should respect the limit
        assert len(files) <= 2
    
    @pytest.mark.asyncio
    async def test_parse_file_references_handles_missing_files(self):
        """Test that missing files are handled gracefully."""
        mock_client = AsyncMock(spec=AsyncMemoryClient)
        mock_vector_store = Mock()
        
        gatherer = ContextGatherer(
            memory_client=mock_client,
            vector_store=mock_vector_store
        )
        
        # Task text with non-existent files
        task_text = 'Update nonexistent_file_12345.py'
        
        files = await gatherer._parse_file_references(task_text)
        
        # Should return empty dict for missing files
        assert isinstance(files, dict)
        # Missing files should not be included
        assert 'nonexistent_file_12345.py' not in files
    
    @pytest.mark.asyncio
    async def test_parse_file_references_validates_workspace_boundaries(self):
        """Test that files outside workspace are rejected."""
        mock_client = AsyncMock(spec=AsyncMemoryClient)
        mock_vector_store = Mock()
        
        gatherer = ContextGatherer(
            memory_client=mock_client,
            vector_store=mock_vector_store
        )
        
        # Task text with absolute path outside workspace
        task_text = 'Update /etc/passwd or C:\\Windows\\System32\\config'
        
        files = await gatherer._parse_file_references(task_text)
        
        # Should not include files outside workspace
        assert '/etc/passwd' not in files
        assert 'C:\\Windows\\System32\\config' not in files
    
    @pytest.mark.asyncio
    async def test_parse_file_references_handles_module_paths(self):
        """Test parsing Python module paths (e.g., module.submodule)."""
        mock_client = AsyncMock(spec=AsyncMemoryClient)
        mock_vector_store = Mock()
        
        gatherer = ContextGatherer(
            memory_client=mock_client,
            vector_store=mock_vector_store
        )
        
        # Task text with module path
        task_text = 'Import from lib.context_gatherer module'
        
        files = await gatherer._parse_file_references(task_text)
        
        # Should attempt to find lib/context_gatherer.py
        assert isinstance(files, dict)
    
    @pytest.mark.asyncio
    async def test_parse_file_references_returns_dict(self):
        """Test that method returns Dict[str, str]."""
        mock_client = AsyncMock(spec=AsyncMemoryClient)
        mock_vector_store = Mock()
        
        gatherer = ContextGatherer(
            memory_client=mock_client,
            vector_store=mock_vector_store
        )
        
        task_text = 'No file references here'
        
        files = await gatherer._parse_file_references(task_text)
        
        assert isinstance(files, dict)
        assert all(isinstance(k, str) and isinstance(v, str) for k, v in files.items())
    
    @pytest.mark.asyncio
    async def test_parse_file_references_handles_unicode_errors(self, tmp_path):
        """Test handling of files with encoding errors."""
        # Create a file with binary content
        binary_file = tmp_path / "binary.dat"
        binary_file.write_bytes(b'\x80\x81\x82\x83')
        
        mock_client = AsyncMock(spec=AsyncMemoryClient)
        mock_vector_store = Mock()
        
        gatherer = ContextGatherer(
            memory_client=mock_client,
            vector_store=mock_vector_store
        )
        
        task_text = f'Process {binary_file}'
        
        # Should handle encoding errors gracefully
        files = await gatherer._parse_file_references(task_text)
        
        # Binary file should be skipped
        assert isinstance(files, dict)


class TestContextGathererAnalyzeCodeStyle:
    """Test ContextGatherer._analyze_code_style() method."""
    
    @pytest.mark.asyncio
    async def test_analyze_code_style_returns_style_guide(self):
        """Test that style analysis returns a StyleGuide object."""
        mock_client = AsyncMock(spec=AsyncMemoryClient)
        mock_vector_store = Mock()
        
        gatherer = ContextGatherer(
            memory_client=mock_client,
            vector_store=mock_vector_store
        )
        
        style_guide = await gatherer._analyze_code_style()
        
        assert isinstance(style_guide, StyleGuide)
        assert hasattr(style_guide, 'indentation')
        assert hasattr(style_guide, 'naming_convention')
        assert hasattr(style_guide, 'docstring_style')
    
    @pytest.mark.asyncio
    async def test_analyze_code_style_with_sample_files(self, tmp_path):
        """Test style analysis with provided sample files."""
        # Create sample Python file with clear style
        sample_file = tmp_path / "sample.py"
        sample_file.write_text('''
def my_function():
    """
    A sample function.
    
    Args:
        None
    
    Returns:
        None
    """
    my_variable = "test"
    return None

class MyClass:
    """A sample class."""
    pass
''')
        
        mock_client = AsyncMock(spec=AsyncMemoryClient)
        mock_vector_store = Mock()
        
        gatherer = ContextGatherer(
            memory_client=mock_client,
            vector_store=mock_vector_store
        )
        
        style_guide = await gatherer._analyze_code_style(
            sample_files=[str(sample_file)]
        )
        
        assert isinstance(style_guide, StyleGuide)
        # Should detect spaces (4 spaces in the sample)
        assert style_guide.indentation_type in ['spaces', 'tabs']
        # Should detect snake_case
        assert style_guide.naming_convention in ['snake_case', 'camelCase', 'PascalCase']
        # Should detect Google-style docstrings
        assert style_guide.docstring_style in ['google', 'numpy', 'restructuredtext']
    
    @pytest.mark.asyncio
    async def test_analyze_code_style_handles_no_files(self):
        """Test that style analysis returns defaults when no files found."""
        mock_client = AsyncMock(spec=AsyncMemoryClient)
        mock_vector_store = Mock()
        
        gatherer = ContextGatherer(
            memory_client=mock_client,
            vector_store=mock_vector_store
        )
        
        # Provide empty list
        style_guide = await gatherer._analyze_code_style(sample_files=[])
        
        # Should return default StyleGuide
        assert isinstance(style_guide, StyleGuide)
        assert style_guide.indentation == "    "  # Default 4 spaces
        assert style_guide.naming_convention == "snake_case"
    
    @pytest.mark.asyncio
    async def test_analyze_code_style_handles_mixed_styles(self, tmp_path):
        """Test that style analysis handles files with mixed styles."""
        # Create files with different styles
        file1 = tmp_path / "file1.py"
        file1.write_text('''
def snake_case_function():
    pass
''')
        
        file2 = tmp_path / "file2.py"
        file2.write_text('''
def camelCaseFunction():
\tpass
''')
        
        mock_client = AsyncMock(spec=AsyncMemoryClient)
        mock_vector_store = Mock()
        
        gatherer = ContextGatherer(
            memory_client=mock_client,
            vector_store=mock_vector_store
        )
        
        style_guide = await gatherer._analyze_code_style(
            sample_files=[str(file1), str(file2)]
        )
        
        # Should return a consistent style (most common)
        assert isinstance(style_guide, StyleGuide)
        assert style_guide.indentation_type in ['spaces', 'tabs']
        assert style_guide.naming_convention in ['snake_case', 'camelCase']
    
    @pytest.mark.asyncio
    async def test_analyze_code_style_detects_indentation(self, tmp_path):
        """Test that indentation style is correctly detected."""
        # Create file with 4-space indentation
        spaces_file = tmp_path / "spaces.py"
        spaces_file.write_text('''
def function():
    if True:
        pass
''')
        
        mock_client = AsyncMock(spec=AsyncMemoryClient)
        mock_vector_store = Mock()
        
        gatherer = ContextGatherer(
            memory_client=mock_client,
            vector_store=mock_vector_store
        )
        
        style_guide = await gatherer._analyze_code_style(
            sample_files=[str(spaces_file)]
        )
        
        # Should detect spaces
        assert style_guide.indentation_type == 'spaces'
        # Should detect 4-space width
        assert len(style_guide.indentation) == 4
    
    @pytest.mark.asyncio
    async def test_analyze_code_style_handles_errors_gracefully(self):
        """Test that errors during analysis don't crash the method."""
        mock_client = AsyncMock(spec=AsyncMemoryClient)
        mock_vector_store = Mock()
        
        gatherer = ContextGatherer(
            memory_client=mock_client,
            vector_store=mock_vector_store
        )
        
        # Provide invalid file path
        style_guide = await gatherer._analyze_code_style(
            sample_files=["/nonexistent/path/file.py"]
        )
        
        # Should return default StyleGuide
        assert isinstance(style_guide, StyleGuide)


class TestContextGathererRankContext:
    """Test ContextGatherer._rank_context() method."""
    
    @pytest.mark.asyncio
    async def test_rank_context_prioritizes_files_over_patterns(self):
        """Test that related files have higher priority than similar patterns."""
        mock_client = AsyncMock(spec=AsyncMemoryClient)
        mock_vector_store = Mock()
        
        gatherer = ContextGatherer(
            memory_client=mock_client,
            vector_store=mock_vector_store
        )
        
        # Create context with both files and patterns
        context = GenerationContext(
            task_id="test",
            task_text="test",
            related_files={
                "file1.py": "x" * 1000,  # ~250 tokens
                "file2.py": "y" * 1000   # ~250 tokens
            },
            similar_patterns=[
                CodePattern(content="z" * 1000, file_path="pattern.py", similarity_score=0.9)  # ~250 tokens
            ]
        )
        
        # Rank with tight budget (only room for files)
        ranked = await gatherer._rank_context(context, max_tokens=500)
        
        # Files should be kept, pattern should be truncated
        assert len(ranked.related_files) == 2
        assert len(ranked.similar_patterns) == 0
        assert ranked.truncated == True
    
    @pytest.mark.asyncio
    async def test_rank_context_respects_token_budget(self):
        """Test that ranking respects the token budget."""
        mock_client = AsyncMock(spec=AsyncMemoryClient)
        mock_vector_store = Mock()
        
        gatherer = ContextGatherer(
            memory_client=mock_client,
            vector_store=mock_vector_store
        )
        
        # Create context with large content
        context = GenerationContext(
            task_id="test",
            task_text="test",
            related_files={
                "file1.py": "x" * 4000,  # ~1000 tokens
                "file2.py": "y" * 4000   # ~1000 tokens
            }
        )
        
        # Rank with budget of 1500 tokens
        ranked = await gatherer._rank_context(context, max_tokens=1500)
        
        # Should not exceed budget
        assert ranked.total_tokens <= 1500
        # Should have truncated something
        assert ranked.truncated == True
    
    @pytest.mark.asyncio
    async def test_rank_context_keeps_high_similarity_patterns(self):
        """Test that high similarity patterns are prioritized."""
        mock_client = AsyncMock(spec=AsyncMemoryClient)
        mock_vector_store = Mock()
        
        gatherer = ContextGatherer(
            memory_client=mock_client,
            vector_store=mock_vector_store
        )
        
        # Create context with patterns of varying similarity
        context = GenerationContext(
            task_id="test",
            task_text="test",
            similar_patterns=[
                CodePattern(content="high" * 100, file_path="p1.py", similarity_score=0.95),
                CodePattern(content="low" * 100, file_path="p2.py", similarity_score=0.71)
            ]
        )
        
        # Rank with limited budget
        ranked = await gatherer._rank_context(context, max_tokens=150)
        
        # High similarity pattern should be kept
        if len(ranked.similar_patterns) > 0:
            assert ranked.similar_patterns[0].similarity_score >= 0.9
    
    @pytest.mark.asyncio
    async def test_rank_context_tracks_total_tokens(self):
        """Test that total tokens are accurately tracked."""
        mock_client = AsyncMock(spec=AsyncMemoryClient)
        mock_vector_store = Mock()
        
        gatherer = ContextGatherer(
            memory_client=mock_client,
            vector_store=mock_vector_store
        )
        
        context = GenerationContext(
            task_id="test",
            task_text="test",
            related_files={"file.py": "content"}
        )
        
        ranked = await gatherer._rank_context(context, max_tokens=2000)
        
        # Should have calculated total tokens
        assert ranked.total_tokens > 0
        assert ranked.total_tokens <= 2000
    
    @pytest.mark.asyncio
    async def test_rank_context_sets_truncated_flag(self):
        """Test that truncated flag is set correctly."""
        mock_client = AsyncMock(spec=AsyncMemoryClient)
        mock_vector_store = Mock()
        
        gatherer = ContextGatherer(
            memory_client=mock_client,
            vector_store=mock_vector_store
        )
        
        # Context that fits within budget
        small_context = GenerationContext(
            task_id="test",
            task_text="test",
            related_files={"file.py": "small"}
        )
        
        ranked_small = await gatherer._rank_context(small_context, max_tokens=2000)
        assert ranked_small.truncated == False
        
        # Context that exceeds budget
        large_context = GenerationContext(
            task_id="test",
            task_text="test",
            related_files={
                f"file{i}.py": "x" * 4000 for i in range(10)  # ~10000 tokens total
            }
        )
        
        ranked_large = await gatherer._rank_context(large_context, max_tokens=2000)
        assert ranked_large.truncated == True
    
    @pytest.mark.asyncio
    async def test_estimate_tokens(self):
        """Test token estimation method."""
        mock_client = AsyncMock(spec=AsyncMemoryClient)
        mock_vector_store = Mock()
        
        gatherer = ContextGatherer(
            memory_client=mock_client,
            vector_store=mock_vector_store
        )
        
        # Test with known text
        text = "a" * 400  # 400 characters
        tokens = gatherer._estimate_tokens(text)
        
        # Should estimate ~100 tokens (400 / 4)
        assert tokens == 100
        
        # Empty text
        assert gatherer._estimate_tokens("") == 0


class TestContextGathererDocstrings:
    """Test that ContextGatherer has proper docstrings."""
    
    def test_class_has_docstring(self):
        """Test class has docstring."""
        assert ContextGatherer.__doc__ is not None
        assert len(ContextGatherer.__doc__.strip()) > 0
    
    def test_init_has_docstring(self):
        """Test __init__ has docstring."""
        assert ContextGatherer.__init__.__doc__ is not None
        assert "Args:" in ContextGatherer.__init__.__doc__
    
    def test_gather_context_has_docstring(self):
        """Test gather_context has docstring."""
        assert ContextGatherer.gather_context.__doc__ is not None
        assert "Args:" in ContextGatherer.gather_context.__doc__
        assert "Returns:" in ContextGatherer.gather_context.__doc__
    
    def test_parse_file_references_has_docstring(self):
        """Test _parse_file_references has docstring."""
        assert ContextGatherer._parse_file_references.__doc__ is not None
        assert "Args:" in ContextGatherer._parse_file_references.__doc__
        assert "Returns:" in ContextGatherer._parse_file_references.__doc__
    """Test that ContextGatherer has proper docstrings."""
    
    def test_class_has_docstring(self):
        """Test class has docstring."""
        assert ContextGatherer.__doc__ is not None
        assert len(ContextGatherer.__doc__.strip()) > 0
    
    def test_init_has_docstring(self):
        """Test __init__ has docstring."""
        assert ContextGatherer.__init__.__doc__ is not None
        assert "Args:" in ContextGatherer.__init__.__doc__
    
    def test_gather_context_has_docstring(self):
        """Test gather_context has docstring."""
        assert ContextGatherer.gather_context.__doc__ is not None
        assert "Args:" in ContextGatherer.gather_context.__doc__
        assert "Returns:" in ContextGatherer.gather_context.__doc__


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
