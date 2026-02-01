"""
Tests for KiroFileSystemAdapter.

This module tests the Kiro filesystem adapter implementation to ensure it
correctly uses Kiro tools for file operations.
"""

import pytest
from plugins.kiro.kiro_filesystem_adapter import KiroFileSystemAdapter


class TestKiroFileSystemAdapter:
    """Test suite for KiroFileSystemAdapter."""
    
    @pytest.mark.asyncio
    async def test_write_file(self, mock_kiro_tools):
        """Test writing a file using fsWrite."""
        adapter = KiroFileSystemAdapter(mock_kiro_tools)
        
        await adapter.write_file("test.py", "print('hello')")
        
        # Verify fsWrite was called with correct arguments
        mock_kiro_tools.fsWrite.assert_called_once_with(
            path="test.py",
            text="print('hello')"
        )
    
    @pytest.mark.asyncio
    async def test_modify_file(self, mock_kiro_tools):
        """Test modifying a file using strReplace."""
        adapter = KiroFileSystemAdapter(mock_kiro_tools)
        
        await adapter.modify_file(
            "test.py",
            old_content="def old():",
            new_content="def new():"
        )
        
        # Verify strReplace was called with correct arguments
        mock_kiro_tools.strReplace.assert_called_once_with(
            path="test.py",
            oldStr="def old():",
            newStr="def new():"
        )
    
    @pytest.mark.asyncio
    async def test_read_file(self, mock_kiro_tools):
        """Test reading a file using readFile."""
        mock_kiro_tools.readFile.return_value = "file content"
        
        adapter = KiroFileSystemAdapter(mock_kiro_tools)
        content = await adapter.read_file("test.py")
        
        # Verify readFile was called
        mock_kiro_tools.readFile.assert_called_once()
        assert content == "file content"
    
    @pytest.mark.asyncio
    async def test_execute_command(self, mock_kiro_tools):
        """Test executing a command using executePwsh."""
        mock_kiro_tools.executePwsh.return_value = "command output"
        
        adapter = KiroFileSystemAdapter(mock_kiro_tools)
        output = await adapter.execute_command(
            "pytest tests/",
            cwd=".",
            timeout=60.0
        )
        
        # Verify executePwsh was called with correct arguments
        mock_kiro_tools.executePwsh.assert_called_once_with(
            command="pytest tests/",
            cwd=".",
            timeout=60000  # Converted to milliseconds
        )
        assert output == "command output"
    
    @pytest.mark.asyncio
    async def test_execute_command_no_timeout(self, mock_kiro_tools):
        """Test executing a command without timeout."""
        adapter = KiroFileSystemAdapter(mock_kiro_tools)
        
        await adapter.execute_command("echo hello")
        
        # Verify timeout is None when not provided
        call_args = mock_kiro_tools.executePwsh.call_args
        assert call_args.kwargs.get('timeout') is None
    
    @pytest.mark.asyncio
    async def test_file_exists_true(self, mock_kiro_tools):
        """Test file_exists when file exists."""
        mock_kiro_tools.readFile.return_value = "content"
        
        adapter = KiroFileSystemAdapter(mock_kiro_tools)
        exists = await adapter.file_exists("test.py")
        
        assert exists is True
        mock_kiro_tools.readFile.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_file_exists_false(self, mock_kiro_tools):
        """Test file_exists when file doesn't exist."""
        mock_kiro_tools.readFile.side_effect = FileNotFoundError("File not found")
        
        adapter = KiroFileSystemAdapter(mock_kiro_tools)
        exists = await adapter.file_exists("nonexistent.py")
        
        assert exists is False
    
    @pytest.mark.asyncio
    async def test_list_files(self, mock_kiro_tools):
        """Test listing files in a directory."""
        mock_kiro_tools.listDirectory.return_value = """Directory: test/
- test/file1.py
- test/file2.py
d test/subdir/
- test/file3.txt
"""
        
        adapter = KiroFileSystemAdapter(mock_kiro_tools)
        files = await adapter.list_files("test/")
        
        # Verify files were parsed correctly (directories excluded)
        assert "test/file1.py" in files
        assert "test/file2.py" in files
        assert "test/file3.txt" in files
        assert len(files) == 3
    
    @pytest.mark.asyncio
    async def test_list_files_with_pattern(self, mock_kiro_tools):
        """Test listing files with glob pattern."""
        mock_kiro_tools.listDirectory.return_value = """Directory: test/
- test/file1.py
- test/file2.py
- test/file3.txt
"""
        
        adapter = KiroFileSystemAdapter(mock_kiro_tools)
        files = await adapter.list_files("test/", pattern="*.py")
        
        # Verify only .py files are returned
        assert "test/file1.py" in files
        assert "test/file2.py" in files
        assert "test/file3.txt" not in files
        assert len(files) == 2
    
    @pytest.mark.asyncio
    async def test_list_files_recursive(self, mock_kiro_tools):
        """Test listing files recursively."""
        adapter = KiroFileSystemAdapter(mock_kiro_tools)
        
        await adapter.list_files("test/", recursive=True)
        
        # Verify listDirectory was called with depth=None for recursive
        call_args = mock_kiro_tools.listDirectory.call_args
        assert call_args.kwargs.get('depth') is None
    
    @pytest.mark.asyncio
    async def test_create_directory(self, mock_kiro_tools):
        """Test creating a directory."""
        adapter = KiroFileSystemAdapter(mock_kiro_tools)
        
        await adapter.create_directory("test/newdir")
        
        # Verify fsWrite was called to create .gitkeep file
        mock_kiro_tools.fsWrite.assert_called_once_with(
            path="test/newdir/.gitkeep",
            text=""
        )
    
    @pytest.mark.asyncio
    async def test_filesystem_adapter_interface_compliance(self, mock_kiro_tools):
        """Test that KiroFileSystemAdapter implements FileSystemAdapter interface correctly."""
        adapter = KiroFileSystemAdapter(mock_kiro_tools)
        
        # Test that all required methods exist and are callable
        assert hasattr(adapter, 'write_file')
        assert hasattr(adapter, 'modify_file')
        assert hasattr(adapter, 'read_file')
        assert hasattr(adapter, 'execute_command')
        assert hasattr(adapter, 'file_exists')
        assert hasattr(adapter, 'list_files')
        assert hasattr(adapter, 'create_directory')
        
        # Test that methods are async
        import inspect
        assert inspect.iscoroutinefunction(adapter.write_file)
        assert inspect.iscoroutinefunction(adapter.modify_file)
        assert inspect.iscoroutinefunction(adapter.read_file)
        assert inspect.iscoroutinefunction(adapter.execute_command)
        assert inspect.iscoroutinefunction(adapter.file_exists)
        assert inspect.iscoroutinefunction(adapter.list_files)
        assert inspect.iscoroutinefunction(adapter.create_directory)
