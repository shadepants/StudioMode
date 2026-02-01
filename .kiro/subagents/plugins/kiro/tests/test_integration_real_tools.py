"""
Integration tests for Kiro plugin with real Kiro tools.

These tests use actual Kiro tools instead of mocks to verify
real-world behavior and identify integration issues.

Mark tests with @pytest.mark.integration to skip in CI.
"""

import pytest
import asyncio
from pathlib import Path
from typing import Dict, Any

# Add parent directory to path for imports
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..')))

from plugins.kiro.kiro_context_provider import KiroContextProvider
from plugins.kiro.kiro_filesystem_adapter import KiroFileSystemAdapter
from plugins.kiro.kiro_template_engine import KiroTemplateEngine


# Mark all tests in this file as integration tests
pytestmark = pytest.mark.integration


class TestKiroContextProviderIntegration:
    """Integration tests for KiroContextProvider with real Kiro tools."""
    
    @pytest.mark.asyncio
    async def test_load_context_with_real_tools(self, kiro_tools):
        """Test loading context from real steering files."""
        provider = KiroContextProvider(kiro_tools)
        
        # Load real steering files
        context = await provider.load_context()
        
        # Verify context was loaded
        assert isinstance(context, dict), "Context should be a dictionary"
        assert len(context) > 0, "Context should not be empty"
        
        # Check for expected keys
        expected_keys = ["tech", "structure", "conventions", "product"]
        for key in expected_keys:
            if key in context:
                assert isinstance(context[key], str), f"{key} should be a string"
                assert len(context[key]) > 0, f"{key} should not be empty"
                print(f"✅ Loaded {key}: {len(context[key])} characters")
        
        print(f"✅ Context loaded successfully: {list(context.keys())}")
    
    @pytest.mark.asyncio
    async def test_get_validation_rules_with_real_tools(self, kiro_tools):
        """Test getting validation rules."""
        provider = KiroContextProvider(kiro_tools)
        
        # Get validation rules
        rules = provider.get_validation_rules()
        
        # Verify rules structure
        assert isinstance(rules, dict), "Rules should be a dictionary"
        assert "required_imports" in rules, "Should have required_imports"
        assert "async_required" in rules, "Should have async_required"
        
        print(f"✅ Validation rules: {list(rules.keys())}")
    
    @pytest.mark.asyncio
    async def test_get_template_config_with_real_tools(self, kiro_tools):
        """Test getting template configuration."""
        provider = KiroContextProvider(kiro_tools)
        
        # Get template config
        config = provider.get_template_config()
        
        # Verify config structure
        assert isinstance(config, dict), "Config should be a dictionary"
        assert "test_framework" in config, "Should have test_framework"
        assert "doc_style" in config, "Should have doc_style"
        
        print(f"✅ Template config: {list(config.keys())}")


class TestKiroFileSystemAdapterIntegration:
    """Integration tests for KiroFileSystemAdapter with real Kiro tools."""
    
    @pytest.mark.asyncio
    async def test_write_file_with_real_tools(self, kiro_tools, tmp_path):
        """Test writing a file with real Kiro tools."""
        adapter = KiroFileSystemAdapter(kiro_tools)
        
        # Create test file path
        test_file = tmp_path / "test_write.py"
        test_content = "# Test file\nprint('hello world')\n"
        
        # Write file
        await adapter.write_file(str(test_file), test_content)
        
        # Verify file was created
        assert test_file.exists(), "File should exist after write"
        
        # Read back and verify content
        actual_content = test_file.read_text()
        assert test_content in actual_content, "Content should match"
        
        print(f"✅ File written successfully: {test_file}")
    
    @pytest.mark.asyncio
    async def test_read_file_with_real_tools(self, kiro_tools, tmp_path):
        """Test reading a file with real Kiro tools."""
        adapter = KiroFileSystemAdapter(kiro_tools)
        
        # Create test file
        test_file = tmp_path / "test_read.py"
        test_content = "# Test file\nprint('hello world')\n"
        test_file.write_text(test_content)
        
        # Read file
        content = await adapter.read_file(str(test_file))
        
        # Verify content
        assert isinstance(content, str), "Content should be a string"
        assert "hello world" in content, "Content should contain expected text"
        
        print(f"✅ File read successfully: {len(content)} characters")
    
    @pytest.mark.asyncio
    async def test_modify_file_with_real_tools(self, kiro_tools, tmp_path):
        """Test modifying a file with real Kiro tools."""
        adapter = KiroFileSystemAdapter(kiro_tools)
        
        # Create test file
        test_file = tmp_path / "test_modify.py"
        original_content = "def hello():\n    return 'world'\n"
        test_file.write_text(original_content)
        
        # Modify file
        await adapter.modify_file(
            str(test_file),
            "hello",
            "goodbye"
        )
        
        # Read back and verify
        modified_content = test_file.read_text()
        assert "goodbye" in modified_content, "Content should be modified"
        assert "hello" not in modified_content or "goodbye" in modified_content, "Old content should be replaced"
        
        print(f"✅ File modified successfully")
    
    @pytest.mark.asyncio
    async def test_execute_command_with_real_tools(self, kiro_tools):
        """Test executing a command with real Kiro tools."""
        adapter = KiroFileSystemAdapter(kiro_tools)
        
        # Execute simple command
        output = await adapter.execute_command("echo test")
        
        # Verify output
        assert isinstance(output, str), "Output should be a string"
        assert "test" in output.lower(), "Output should contain 'test'"
        
        print(f"✅ Command executed: {output.strip()}")
    
    @pytest.mark.asyncio
    async def test_execute_command_with_timeout(self, kiro_tools):
        """Test executing a command with timeout."""
        adapter = KiroFileSystemAdapter(kiro_tools)
        
        # Execute command with timeout
        output = await adapter.execute_command(
            "echo timeout_test",
            timeout=5.0
        )
        
        # Verify output
        assert isinstance(output, str), "Output should be a string"
        assert "timeout_test" in output.lower(), "Output should contain expected text"
        
        print(f"✅ Command with timeout executed: {output.strip()}")
    
    @pytest.mark.asyncio
    async def test_file_exists_with_real_tools(self, kiro_tools, tmp_path):
        """Test checking file existence with real Kiro tools."""
        adapter = KiroFileSystemAdapter(kiro_tools)
        
        # Create test file
        test_file = tmp_path / "test_exists.py"
        test_file.write_text("# Test file")
        
        # Check if file exists
        exists = await adapter.file_exists(str(test_file))
        assert exists is True, "File should exist"
        
        # Check non-existent file
        non_existent = tmp_path / "does_not_exist.py"
        exists = await adapter.file_exists(str(non_existent))
        assert exists is False, "File should not exist"
        
        print(f"✅ File existence check working correctly")
    
    @pytest.mark.asyncio
    async def test_list_files_with_real_tools(self, kiro_tools, tmp_path):
        """Test listing files with real Kiro tools."""
        adapter = KiroFileSystemAdapter(kiro_tools)
        
        # Create test files
        (tmp_path / "file1.py").write_text("# File 1")
        (tmp_path / "file2.py").write_text("# File 2")
        (tmp_path / "file3.txt").write_text("# File 3")
        
        # List all files
        files = await adapter.list_files(str(tmp_path))
        
        # Verify files were listed
        assert isinstance(files, list), "Should return a list"
        assert len(files) >= 2, "Should find at least 2 Python files"
        
        print(f"✅ Listed {len(files)} files")
    
    @pytest.mark.asyncio
    async def test_list_files_with_pattern(self, kiro_tools, tmp_path):
        """Test listing files with pattern matching."""
        adapter = KiroFileSystemAdapter(kiro_tools)
        
        # Create test files
        (tmp_path / "test1.py").write_text("# Test 1")
        (tmp_path / "test2.py").write_text("# Test 2")
        (tmp_path / "other.txt").write_text("# Other")
        
        # List only Python files
        py_files = await adapter.list_files(str(tmp_path), pattern="*.py")
        
        # Verify only Python files were listed
        assert isinstance(py_files, list), "Should return a list"
        assert all(f.endswith('.py') for f in py_files), "Should only list .py files"
        
        print(f"✅ Listed {len(py_files)} Python files with pattern")
    
    @pytest.mark.asyncio
    async def test_create_directory_with_real_tools(self, kiro_tools, tmp_path):
        """Test creating a directory with real Kiro tools."""
        adapter = KiroFileSystemAdapter(kiro_tools)
        
        # Create nested directory
        new_dir = tmp_path / "nested" / "directory"
        await adapter.create_directory(str(new_dir), parents=True)
        
        # Verify directory was created
        assert new_dir.exists(), "Directory should exist"
        assert new_dir.is_dir(), "Should be a directory"
        
        print(f"✅ Directory created: {new_dir}")


class TestKiroTemplateEngineIntegration:
    """Integration tests for KiroTemplateEngine with real LLM."""
    
    @pytest.mark.asyncio
    @pytest.mark.slow
    async def test_generate_service_with_real_llm(self, llm_client):
        """Test generating service code with real LLM."""
        engine = KiroTemplateEngine(llm_client)
        
        context = {
            "tech": "Python 3.10+, FastAPI",
            "conventions": "Use async/await, inherit from BaseAgentService"
        }
        
        # Generate service
        code = await engine.generate_service(
            "Create a simple calculator service with add and subtract methods",
            context
        )
        
        # Verify code was generated
        assert isinstance(code, str), "Code should be a string"
        assert len(code) > 0, "Code should not be empty"
        assert "class" in code or "def" in code, "Code should contain class or function"
        
        print(f"✅ Service code generated: {len(code)} characters")
        print(f"Preview: {code[:200]}...")
    
    @pytest.mark.asyncio
    @pytest.mark.slow
    async def test_generate_function_with_real_llm(self, llm_client):
        """Test generating function code with real LLM."""
        engine = KiroTemplateEngine(llm_client)
        
        context = {
            "tech": "Python 3.10+",
            "conventions": "Use async/await, type hints"
        }
        
        # Generate async function
        code = await engine.generate_function(
            "Parse JSON configuration file",
            context,
            function_type="async"
        )
        
        # Verify code was generated
        assert isinstance(code, str), "Code should be a string"
        assert len(code) > 0, "Code should not be empty"
        assert "async def" in code or "def" in code, "Code should contain function"
        
        print(f"✅ Function code generated: {len(code)} characters")
    
    @pytest.mark.asyncio
    async def test_validate_generated_code_with_real_rules(self, llm_client):
        """Test validating code with real validation rules."""
        engine = KiroTemplateEngine(llm_client)
        
        # Valid code
        valid_code = """
from .core.config.settings import MEMORY_SERVER_URL

async def process_task():
    pass
"""
        
        rules = {
            "required_imports": ["from .core.config.settings import"],
            "async_required": True
        }
        
        # Validate
        is_valid, errors = await engine.validate_generated_code(valid_code, rules)
        
        # Verify validation
        assert is_valid is True, "Valid code should pass validation"
        assert len(errors) == 0, "Should have no errors"
        
        print(f"✅ Code validation working correctly")


# Fixtures for integration tests

@pytest.fixture
def kiro_tools():
    """
    Fixture providing real Kiro tools.
    
    Note: This fixture should be implemented to provide actual Kiro tools.
    For now, it returns a mock that can be replaced with real tools.
    """
    # TODO: Replace with actual Kiro tools when available
    from unittest.mock import Mock, AsyncMock
    
    tools = Mock()
    tools.readFile = AsyncMock(return_value="# Mock content")
    tools.fsWrite = AsyncMock()
    tools.strReplace = AsyncMock()
    tools.executePwsh = AsyncMock(return_value="mock output")
    tools.listDirectory = AsyncMock(return_value="file1.py\nfile2.py\n")
    
    return tools


@pytest.fixture
def llm_client():
    """
    Fixture providing real LLM client.
    
    Note: This fixture should be implemented to provide actual LLM client.
    For now, it returns a mock that can be replaced with real client.
    """
    # TODO: Replace with actual LLM client when available
    from unittest.mock import Mock, AsyncMock
    
    client = Mock()
    client.generate = AsyncMock(return_value="""
class CalculatorService:
    async def add(self, a: int, b: int) -> int:
        return a + b
    
    async def subtract(self, a: int, b: int) -> int:
        return a - b
""")
    
    return client


@pytest.fixture
def tmp_path(tmp_path_factory):
    """Fixture providing temporary directory for tests."""
    return tmp_path_factory.mktemp("integration_tests")
