"""
Unit Tests for GenerationEngine
================================
Tests for code generation functionality in Engineer Service Phase 3.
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

# Import using absolute imports from .core
from lib.generation_engine import GenerationEngine
from models.generation_result import GenerationResult
from models.generation_context import GenerationContext, StyleGuide, CodePattern


class TestGenerationEngineInitialization:
    """Test GenerationEngine class initialization."""
    
    def test_init_with_defaults(self):
        """Test initialization with default parameters."""
        engine = GenerationEngine()
        
        assert engine is not None
        assert engine.model == "gpt-4o-mini"  # Default from settings
        assert engine.timeout == 120  # Default from settings
    
    def test_init_with_custom_llm_client(self):
        """Test initialization with custom LLM client."""
        mock_client = Mock()
        engine = GenerationEngine(llm_client=mock_client)
        
        assert engine.llm_client is mock_client
    
    def test_init_with_custom_governor(self):
        """Test initialization with custom governor."""
        mock_governor = Mock()
        engine = GenerationEngine(governor=mock_governor)
        
        assert engine.governor is mock_governor
    
    def test_init_with_custom_model(self):
        """Test initialization with custom model."""
        custom_model = "gpt-4"
        engine = GenerationEngine(model=custom_model)
        
        assert engine.model == custom_model
    
    def test_init_with_custom_timeout(self):
        """Test initialization with custom timeout."""
        custom_timeout = 300
        engine = GenerationEngine(timeout=custom_timeout)
        
        assert engine.timeout == custom_timeout


class TestGenerationEngineGenerateCode:
    """Test GenerationEngine.generate_code() method."""
    
    @pytest.mark.asyncio
    async def test_generate_code_basic(self):
        """Test basic code generation with LLM."""
        # Mock LLM response
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = """```python
# File: test.py
def hello():
    return "Hello, World!"
```"""
        mock_response.usage = Mock()
        mock_response.usage.total_tokens = 100
        
        mock_client = AsyncMock()
        mock_client.acompletion = AsyncMock(return_value=mock_response)
        
        engine = GenerationEngine(llm_client=mock_client)
        
        task = {
            "id": "test-task-1",
            "text": "Create a simple function",
            "metadata": {}
        }
        
        context = GenerationContext(
            task_id="test-task-1",
            task_text="Create a simple function"
        )
        
        result = await engine.generate_code(task, context)
        
        assert isinstance(result, GenerationResult)
        assert result.task_id == "test-task-1"
        assert result.revision_number == 0
        assert result.success is True
        assert len(result.files) > 0
        # File path includes workspace directory prefix
        assert any("test.py" in path for path in result.files.keys())
        assert "hello" in list(result.files.values())[0]
    
    @pytest.mark.asyncio
    async def test_generate_code_with_revision(self):
        """Test code generation with revision number and feedback."""
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = """```python
# File: test.py
def improved_hello():
    # Why: Added parameter for customization
    return "Hello, World!"
```"""
        mock_response.usage = Mock()
        mock_response.usage.total_tokens = 120
        
        mock_client = AsyncMock()
        mock_client.acompletion = AsyncMock(return_value=mock_response)
        
        engine = GenerationEngine(llm_client=mock_client)
        
        task = {
            "id": "test-task-2",
            "text": "Create a function",
            "metadata": {}
        }
        
        context = GenerationContext(
            task_id="test-task-2",
            task_text="Create a function"
        )
        
        result = await engine.generate_code(
            task,
            context,
            revision_number=2,
            critic_feedback="Add error handling"
        )
        
        assert result.revision_number == 2
    
    @pytest.mark.asyncio
    async def test_generate_code_handles_errors(self):
        """Test that errors are handled gracefully."""
        mock_client = AsyncMock()
        engine = GenerationEngine(llm_client=mock_client)
        
        task = {
            "id": "test-task-3",
            "text": "Create a function",
            "metadata": {}
        }
        
        # Create context that will cause an error
        context = None  # Invalid context
        
        result = await engine.generate_code(task, context)
        
        # Should return error result instead of raising
        assert result.success == False
        assert result.error_message is not None


class TestGenerationEngineBuildPrompt:
    """Test GenerationEngine._build_prompt() method."""
    
    @pytest.mark.asyncio
    async def test_build_prompt_includes_system_prompt(self):
        """Test that prompt includes Engineer persona."""
        engine = GenerationEngine()
        
        context = GenerationContext(
            task_id="test",
            task_text="Create a function"
        )
        
        prompt = await engine._build_prompt("Create a function", context)
        
        assert "C.O.R.E. Engineer" in prompt
        assert "Refinist" in prompt
    
    @pytest.mark.asyncio
    async def test_build_prompt_includes_style_guide(self):
        """Test that prompt includes style guidelines."""
        engine = GenerationEngine()
        
        style_guide = StyleGuide(
            indentation_type="spaces",
            naming_convention="snake_case",
            docstring_style="google"
        )
        
        context = GenerationContext(
            task_id="test",
            task_text="Create a function",
            style_guide=style_guide
        )
        
        prompt = await engine._build_prompt("Create a function", context)
        
        assert "spaces" in prompt
        assert "snake_case" in prompt
        assert "google" in prompt
    
    @pytest.mark.asyncio
    async def test_build_prompt_includes_similar_patterns(self):
        """Test that prompt includes similar code patterns."""
        engine = GenerationEngine()
        
        patterns = [
            CodePattern(
                content="def example():\n    pass",
                file_path="example.py",
                similarity_score=0.9
            )
        ]
        
        context = GenerationContext(
            task_id="test",
            task_text="Create a function",
            similar_patterns=patterns
        )
        
        prompt = await engine._build_prompt("Create a function", context)
        
        assert "Similar Code Patterns" in prompt
        assert "example.py" in prompt
    
    @pytest.mark.asyncio
    async def test_build_prompt_includes_related_files(self):
        """Test that prompt includes related files."""
        engine = GenerationEngine()
        
        context = GenerationContext(
            task_id="test",
            task_text="Create a function",
            related_files={"utils.py": "def helper():\n    pass"}
        )
        
        prompt = await engine._build_prompt("Create a function", context)
        
        assert "Related Files" in prompt
        assert "utils.py" in prompt
    
    @pytest.mark.asyncio
    async def test_build_prompt_includes_revision_feedback(self):
        """Test that prompt includes critic feedback for revisions."""
        engine = GenerationEngine()
        
        context = GenerationContext(
            task_id="test",
            task_text="Create a function"
        )
        
        prompt = await engine._build_prompt(
            "Create a function",
            context,
            revision_number=1,
            critic_feedback="Add error handling"
        )
        
        assert "revision #1" in prompt
        assert "Add error handling" in prompt
    
    @pytest.mark.asyncio
    async def test_build_prompt_includes_output_format(self):
        """Test that prompt includes output format instructions."""
        engine = GenerationEngine()
        
        context = GenerationContext(
            task_id="test",
            task_text="Create a function"
        )
        
        prompt = await engine._build_prompt("Create a function", context)
        
        assert "Output Format" in prompt
        assert "File:" in prompt


class TestGenerationEngineParseGeneratedCode:
    """Test GenerationEngine._parse_generated_code() method."""
    
    @pytest.mark.asyncio
    async def test_parse_single_file(self):
        """Test parsing single file from LLM response."""
        engine = GenerationEngine()
        
        llm_response = """
```python
# File: test.py
def hello():
    print("Hello, world!")
```
"""
        
        files = await engine._parse_generated_code(llm_response)
        
        assert len(files) == 1
        assert "test.py" in str(list(files.keys())[0])
        assert "def hello()" in list(files.values())[0]
    
    @pytest.mark.asyncio
    async def test_parse_multiple_files(self):
        """Test parsing multiple files from LLM response."""
        engine = GenerationEngine()
        
        llm_response = """
```python
# File: file1.py
def func1():
    pass
```

```python
# File: file2.py
def func2():
    pass
```
"""
        
        files = await engine._parse_generated_code(llm_response)
        
        assert len(files) == 2
    
    @pytest.mark.asyncio
    async def test_parse_respects_max_files(self):
        """Test that parsing respects max files limit."""
        engine = GenerationEngine()
        
        llm_response = """
```python
# File: file1.py
pass
```

```python
# File: file2.py
pass
```

```python
# File: file3.py
pass
```
"""
        
        files = await engine._parse_generated_code(llm_response, max_files=2)
        
        assert len(files) <= 2
    
    @pytest.mark.asyncio
    async def test_parse_validates_workspace_boundaries(self):
        """Test that parsing validates file paths."""
        engine = GenerationEngine()
        
        llm_response = """
```python
# File: /etc/passwd
malicious code
```
"""
        
        files = await engine._parse_generated_code(llm_response)
        
        # Should not include files outside workspace
        assert len(files) == 0


class TestGenerationEngineDetectDependencies:
    """Test GenerationEngine._detect_dependencies() method."""
    
    @pytest.mark.asyncio
    async def test_detect_import_statements(self):
        """Test detection of import statements."""
        engine = GenerationEngine()
        
        code = """
import os
import sys
from pathlib import Path
"""
        
        imports = await engine._detect_dependencies(code)
        
        assert len(imports) > 0
        assert any("import os" in imp for imp in imports)
    
    @pytest.mark.asyncio
    async def test_detect_no_imports(self):
        """Test handling of code with no imports."""
        engine = GenerationEngine()
        
        code = """
def hello():
    print("Hello")
"""
        
        imports = await engine._detect_dependencies(code)
        
        assert len(imports) == 0


class TestGenerationEngineTypeHints:
    """Test that GenerationEngine has proper type hints."""
    
    def test_init_has_type_hints(self):
        """Test __init__ method has type hints."""
        import inspect
        sig = inspect.signature(GenerationEngine.__init__)
        
        assert 'llm_client' in sig.parameters
        assert 'governor' in sig.parameters
        assert 'model' in sig.parameters
        assert 'timeout' in sig.parameters
    
    def test_generate_code_has_type_hints(self):
        """Test generate_code method has type hints."""
        import inspect
        sig = inspect.signature(GenerationEngine.generate_code)
        
        assert 'task' in sig.parameters
        assert 'context' in sig.parameters
        assert sig.return_annotation is not inspect.Signature.empty


class TestGenerationEngineDocstrings:
    """Test that GenerationEngine has proper docstrings."""
    
    def test_class_has_docstring(self):
        """Test class has docstring."""
        assert GenerationEngine.__doc__ is not None
        assert len(GenerationEngine.__doc__.strip()) > 0
    
    def test_init_has_docstring(self):
        """Test __init__ has docstring."""
        assert GenerationEngine.__init__.__doc__ is not None
        assert "Args:" in GenerationEngine.__init__.__doc__
    
    def test_generate_code_has_docstring(self):
        """Test generate_code has docstring."""
        assert GenerationEngine.generate_code.__doc__ is not None
        assert "Args:" in GenerationEngine.generate_code.__doc__
        assert "Returns:" in GenerationEngine.generate_code.__doc__


class TestGenerationEngineValidateWhyComments:
    """Test GenerationEngine._validate_why_comments() method (Task 2.4)."""
    
    @pytest.mark.asyncio
    async def test_validate_sufficient_comments(self):
        """Test code with sufficient why-comments passes validation."""
        engine = GenerationEngine()
        
        code = """
def process_data(data):
    # Why: We need to validate input before processing to prevent errors
    if not data:
        return None
    
    # Why: Sorting improves lookup performance for large datasets
    sorted_data = sorted(data)
    
    # Why: Using list comprehension is more efficient than loops
    result = [item * 2 for item in sorted_data]
    
    return result
"""
        
        is_valid, density = await engine._validate_why_comments(code)
        
        assert is_valid is True
        assert density >= 0.05  # At least 5% comment density
    
    @pytest.mark.asyncio
    async def test_validate_insufficient_comments(self):
        """Test code with insufficient comments fails validation."""
        engine = GenerationEngine()
        
        code = """
def process_data(data):
    if not data:
        return None
    sorted_data = sorted(data)
    result = [item * 2 for item in sorted_data]
    return result
"""
        
        is_valid, density = await engine._validate_why_comments(code)
        
        assert is_valid is False
        assert density < 0.05
    
    @pytest.mark.asyncio
    async def test_validate_no_comments(self):
        """Test code with no comments fails validation."""
        engine = GenerationEngine()
        
        code = """
def hello():
    return "Hello, World!"
"""
        
        is_valid, density = await engine._validate_why_comments(code)
        
        assert is_valid is False
        assert density == 0.0
    
    @pytest.mark.asyncio
    async def test_validate_ignores_docstrings(self):
        """Test that docstrings are not counted as why-comments."""
        engine = GenerationEngine()
        
        code = '''
def process_data(data):
    """
    Process the input data.
    
    Args:
        data: Input data to process
    
    Returns:
        Processed data
    """
    if not data:
        return None
    return sorted(data)
'''
        
        is_valid, density = await engine._validate_why_comments(code)
        
        # Docstring should not count as why-comment
        assert is_valid is False
    
    @pytest.mark.asyncio
    async def test_validate_recognizes_why_indicators(self):
        """Test that comments with 'why' indicators are recognized."""
        engine = GenerationEngine()
        
        code = """
def process():
    # Why: This is important
    x = 1
    # Because we need this
    y = 2
    # Reason: Performance optimization
    z = 3
    # Note: Critical for correctness
    return x + y + z
"""
        
        is_valid, density = await engine._validate_why_comments(code)
        
        assert is_valid is True
        assert density > 0.05
    
    @pytest.mark.asyncio
    async def test_validate_comment_density_calculation(self):
        """Test accurate comment density calculation."""
        engine = GenerationEngine()
        
        # 2 comment lines, 4 code lines = 0.5 density
        code = """
# Why: First reason
x = 1
# Why: Second reason
y = 2
z = 3
return x + y + z
"""
        
        is_valid, density = await engine._validate_why_comments(code)
        
        # Should have high density (2 comments / 4 code lines = 0.5)
        assert density >= 0.4
        assert is_valid is True
    
    @pytest.mark.asyncio
    async def test_validate_empty_code(self):
        """Test handling of empty code."""
        engine = GenerationEngine()
        
        code = ""
        
        is_valid, density = await engine._validate_why_comments(code)
        
        assert density == 0.0
        assert is_valid is False


class TestGenerationEngineAddMissingImports:
    """Test GenerationEngine._add_missing_imports() method (Task 2.5)."""
    
    @pytest.mark.asyncio
    async def test_add_missing_stdlib_imports(self):
        """Test adding missing stdlib imports."""
        engine = GenerationEngine()
        
        code = """
def process_file(path):
    if os.path.exists(path):
        return Path(path).read_text()
    return None
"""
        
        detected_imports = []
        updated_code = await engine._add_missing_imports(code, detected_imports)
        
        # Should add os and Path imports
        assert "import os" in updated_code
        assert "from pathlib import Path" in updated_code
    
    @pytest.mark.asyncio
    async def test_add_missing_typing_imports(self):
        """Test adding missing typing imports."""
        engine = GenerationEngine()
        
        code = """
def process_data(items: List[str]) -> Optional[Dict[str, Any]]:
    if not items:
        return None
    return {"items": items}
"""
        
        detected_imports = []
        updated_code = await engine._add_missing_imports(code, detected_imports)
        
        # Should add typing imports
        assert "from typing import" in updated_code
        assert "List" in updated_code or "Optional" in updated_code
    
    @pytest.mark.asyncio
    async def test_add_missing_third_party_imports(self):
        """Test adding missing third-party imports."""
        engine = GenerationEngine()
        
        code = """
async def fetch_data(url):
    async with httpx.AsyncClient() as client:
        response = await client.get(url)
        return response.json()
"""
        
        detected_imports = []
        updated_code = await engine._add_missing_imports(code, detected_imports)
        
        # Should add httpx import
        assert "import httpx" in updated_code
    
    @pytest.mark.asyncio
    async def test_organize_imports_pep8(self):
        """Test that imports are organized per PEP 8."""
        engine = GenerationEngine()
        
        code = """
def process():
    data = json.loads(sys.argv[1])
    async with httpx.AsyncClient() as client:
        response = await client.post(url, json=data)
    return response
"""
        
        detected_imports = []
        updated_code = await engine._add_missing_imports(code, detected_imports)
        
        # Find import section
        lines = updated_code.split('\n')
        import_lines = [line for line in lines if 'import' in line and line.strip()]
        
        # Should have stdlib imports before third-party
        stdlib_indices = [i for i, line in enumerate(import_lines) if 'json' in line or 'sys' in line]
        third_party_indices = [i for i, line in enumerate(import_lines) if 'httpx' in line]
        
        if stdlib_indices and third_party_indices:
            assert max(stdlib_indices) < min(third_party_indices)
    
    @pytest.mark.asyncio
    async def test_no_duplicate_imports(self):
        """Test that duplicate imports are not added."""
        engine = GenerationEngine()
        
        code = """
import os

def process():
    return os.getcwd()
"""
        
        detected_imports = ["import os"]
        updated_code = await engine._add_missing_imports(code, detected_imports)
        
        # Should not add duplicate os import
        import_count = updated_code.count("import os")
        assert import_count == 1
    
    @pytest.mark.asyncio
    async def test_handle_syntax_errors(self):
        """Test handling of code with syntax errors."""
        engine = GenerationEngine()
        
        code = """
def broken(
    # Missing closing parenthesis
    return None
"""
        
        detected_imports = []
        updated_code = await engine._add_missing_imports(code, detected_imports)
        
        # Should return original code unchanged
        assert updated_code == code
    
    @pytest.mark.asyncio
    async def test_insert_after_module_docstring(self):
        """Test that imports are inserted after module docstring."""
        engine = GenerationEngine()
        
        code = '''"""
This is a module docstring.
"""

def process():
    return Path.cwd()
'''
        
        detected_imports = []
        updated_code = await engine._add_missing_imports(code, detected_imports)
        
        # Imports should come after docstring
        lines = updated_code.split('\n')
        docstring_end = None
        import_start = None
        
        for i, line in enumerate(lines):
            if '"""' in line and docstring_end is None:
                if lines[0].strip().startswith('"""'):
                    # Find closing docstring
                    for j in range(i + 1, len(lines)):
                        if '"""' in lines[j]:
                            docstring_end = j
                            break
            if 'import' in line and import_start is None:
                import_start = i
                break
        
        if docstring_end is not None and import_start is not None:
            assert import_start > docstring_end
    
    @pytest.mark.asyncio
    async def test_insert_at_top_when_no_docstring(self):
        """Test that imports are inserted at top when no docstring."""
        engine = GenerationEngine()
        
        code = """
def process():
    return os.getcwd()
"""
        
        detected_imports = []
        updated_code = await engine._add_missing_imports(code, detected_imports)
        
        # Imports should be at the very top
        lines = updated_code.split('\n')
        first_import = None
        
        for i, line in enumerate(lines):
            if 'import' in line:
                first_import = i
                break
        
        # Should be in first few lines (allowing for blank lines)
        assert first_import is not None
        assert first_import < 5
    
    @pytest.mark.asyncio
    async def test_no_imports_needed(self):
        """Test code that doesn't need any imports."""
        engine = GenerationEngine()
        
        code = """
def add(a, b):
    return a + b
"""
        
        detected_imports = []
        updated_code = await engine._add_missing_imports(code, detected_imports)
        
        # Should return original code unchanged
        assert updated_code == code
    
    @pytest.mark.asyncio
    async def test_handle_mock_imports(self):
        """Test adding unittest.mock imports."""
        engine = GenerationEngine()
        
        code = """
def test_something():
    mock_obj = Mock()
    async_mock = AsyncMock()
    with patch('module.function'):
        pass
"""
        
        detected_imports = []
        updated_code = await engine._add_missing_imports(code, detected_imports)
        
        # Should add mock imports
        assert "from unittest.mock import" in updated_code
        assert "Mock" in updated_code or "AsyncMock" in updated_code or "patch" in updated_code


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
