"""
FileSystemAdapter Interface - Abstracts file system operations.

This interface abstracts all file system operations so the core engine can work
with different file operation backends:
- Kiro: Uses Kiro tools (fsWrite, strReplace, executePwsh)
- Studio: Uses standard Python (pathlib, subprocess)
- Custom: Any other file operation mechanism

Version: 1.0
"""

from abc import ABC, abstractmethod
from typing import List, Optional


class FileSystemAdapter(ABC):
    """
    Abstracts file system operations.
    
    This interface defines how subagents interact with the file system. Different
    implementations can use different backends (Kiro tools, standard Python I/O,
    virtual file systems, etc.).
    
    All methods are async to support non-blocking I/O operations.
    
    Example Usage:
        ```python
        adapter = KiroFileSystemAdapter(kiro_tools)
        
        # Write a new file
        await adapter.write_file("new_service.py", code_content)
        
        # Modify existing file
        await adapter.modify_file(
            "existing.py",
            old_content="def old():",
            new_content="def new():"
        )
        
        # Execute tests
        result = await adapter.execute_command("pytest tests/", cwd=".")
        ```
    """
    
    @abstractmethod
    async def write_file(self, path: str, content: str) -> None:
        """
        Write content to a new file.
        
        This method creates a new file with the specified content. If the file
        already exists, the behavior depends on the implementation (some may
        overwrite, others may raise an error).
        
        Args:
            path: File path (relative or absolute)
            content: File content to write
        
        Raises:
            FileExistsError: If file already exists (implementation-dependent)
            PermissionError: If no write permission
            IOError: If write operation fails
        
        Example:
            ```python
            code = '''
            async def hello():
                return "world"
            '''
            await adapter.write_file("hello.py", code)
            ```
        """
        pass
    
    @abstractmethod
    async def modify_file(
        self,
        path: str,
        old_content: str,
        new_content: str
    ) -> None:
        """
        Modify existing file by replacing content.
        
        This method finds and replaces specific content in an existing file.
        It's useful for making targeted changes without rewriting the entire file.
        
        Args:
            path: File path
            old_content: Content to replace (must match exactly)
            new_content: Replacement content
        
        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If old_content not found in file
            IOError: If read/write operation fails
        
        Example:
            ```python
            await adapter.modify_file(
                "service.py",
                old_content="def process():\\n    pass",
                new_content="async def process():\\n    await do_work()"
            )
            ```
        
        Note:
            The old_content must match exactly, including whitespace.
            For more flexible modifications, read the file, modify it,
            and write it back.
        """
        pass
    
    @abstractmethod
    async def read_file(self, path: str) -> str:
        """
        Read file content.
        
        This method reads and returns the entire content of a file as a string.
        
        Args:
            path: File path
        
        Returns:
            File content as string
        
        Raises:
            FileNotFoundError: If file doesn't exist
            PermissionError: If no read permission
            IOError: If read operation fails
            UnicodeDecodeError: If file is not valid text
        
        Example:
            ```python
            content = await adapter.read_file("config.py")
            if "DEBUG = True" in content:
                print("Debug mode enabled")
            ```
        """
        pass
    
    @abstractmethod
    async def execute_command(
        self,
        command: str,
        cwd: Optional[str] = None,
        timeout: Optional[float] = None
    ) -> str:
        """
        Execute shell command.
        
        This method executes a shell command and returns its stdout output.
        It's used for running tests, linters, formatters, and other CLI tools.
        
        Args:
            command: Command to execute (string, will be parsed by shell)
            cwd: Working directory (optional, defaults to current directory)
            timeout: Command timeout in seconds (optional, None = no timeout)
        
        Returns:
            Command stdout as string
        
        Raises:
            RuntimeError: If command fails (non-zero exit code)
            TimeoutError: If command exceeds timeout
            PermissionError: If no execute permission
        
        Example:
            ```python
            # Run tests
            output = await adapter.execute_command(
                "pytest tests/ -v",
                cwd=".",
                timeout=60.0
            )
            
            # Run linter
            output = await adapter.execute_command("pylint mymodule.py")
            ```
        
        Note:
            The command is executed in a shell, so shell features like pipes,
            redirects, and environment variables are available. Be careful with
            user-provided input to avoid command injection.
        """
        pass
    
    @abstractmethod
    async def file_exists(self, path: str) -> bool:
        """
        Check if file exists.
        
        This method checks whether a file or directory exists at the given path.
        
        Args:
            path: File or directory path
        
        Returns:
            True if file/directory exists, False otherwise
        
        Example:
            ```python
            if await adapter.file_exists("config.py"):
                config = await adapter.read_file("config.py")
            else:
                config = DEFAULT_CONFIG
            ```
        """
        pass
    
    @abstractmethod
    async def list_files(
        self,
        directory: str,
        pattern: str = "*",
        recursive: bool = False
    ) -> List[str]:
        """
        List files in directory matching pattern.
        
        This method lists all files in a directory that match a glob pattern.
        Optionally searches recursively through subdirectories.
        
        Args:
            directory: Directory path
            pattern: Glob pattern (default: "*" matches all files)
            recursive: Whether to search subdirectories (default: False)
        
        Returns:
            List of file paths (relative to directory)
        
        Raises:
            FileNotFoundError: If directory doesn't exist
            PermissionError: If no read permission
        
        Example:
            ```python
            # List all Python files
            py_files = await adapter.list_files("src/", "*.py")
            
            # List all test files recursively
            test_files = await adapter.list_files(
                "tests/",
                "test_*.py",
                recursive=True
            )
            ```
        """
        pass
    
    @abstractmethod
    async def create_directory(self, path: str, parents: bool = True) -> None:
        """
        Create directory.
        
        This method creates a directory at the specified path. Optionally creates
        parent directories if they don't exist.
        
        Args:
            path: Directory path
            parents: Whether to create parent directories (default: True)
        
        Raises:
            FileExistsError: If directory already exists
            PermissionError: If no write permission
            IOError: If creation fails
        
        Example:
            ```python
            # Create nested directories
            await adapter.create_directory("src/utils/helpers", parents=True)
            ```
        """
        pass
