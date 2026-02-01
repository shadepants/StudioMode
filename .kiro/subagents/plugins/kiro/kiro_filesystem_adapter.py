"""
Kiro FileSystem Adapter Implementation.

This module implements the FileSystemAdapter interface for Kiro IDE,
using Kiro tools (fsWrite, strReplace, executePwsh, etc.) for file operations.
"""

from typing import List, Optional
import re
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from core.interfaces.filesystem_adapter import FileSystemAdapter


class KiroFileSystemAdapter(FileSystemAdapter):
    """
    Abstracts file system operations using Kiro tools.
    
    This implementation uses Kiro's tool system to perform file operations:
    - fsWrite: Create/overwrite files
    - strReplace: Modify existing files
    - readFile: Read file content
    - executePwsh: Run shell commands
    - listDirectory: List files in directories
    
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
        ```
    """
    
    def __init__(self, kiro_tools):
        """
        Initialize the Kiro filesystem adapter.
        
        Args:
            kiro_tools: Kiro tools object with file operation methods
        """
        self.tools = kiro_tools
    
    async def write_file(self, path: str, content: str) -> None:
        """
        Write content to a new file using Kiro's fsWrite tool.
        
        This method creates a new file with the specified content. If the file
        already exists, it will be overwritten.
        
        Args:
            path: File path (relative or absolute)
            content: File content to write
        
        Raises:
            PermissionError: If no write permission
            IOError: If write operation fails
        """
        await self.tools.fsWrite(path=path, text=content)
    
    async def modify_file(
        self,
        path: str,
        old_content: str,
        new_content: str
    ) -> None:
        """
        Modify existing file by replacing content using Kiro's strReplace tool.
        
        This method finds and replaces specific content in an existing file.
        The old_content must match exactly, including whitespace.
        
        Args:
            path: File path
            old_content: Content to replace (must match exactly)
            new_content: Replacement content
        
        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If old_content not found in file
            IOError: If read/write operation fails
        """
        await self.tools.strReplace(
            path=path,
            oldStr=old_content,
            newStr=new_content
        )
    
    async def read_file(self, path: str) -> str:
        """
        Read file content using Kiro's readFile tool.
        
        This method reads and returns the entire content of a file as a string.
        
        Args:
            path: File path
        
        Returns:
            File content as string
        
        Raises:
            FileNotFoundError: If file doesn't exist
            PermissionError: If no read permission
            IOError: If read operation fails
        """
        return await self.tools.readFile(
            path=path,
            explanation=f"Reading {path}"
        )
    
    async def execute_command(
        self,
        command: str,
        cwd: Optional[str] = None,
        timeout: Optional[float] = None
    ) -> str:
        """
        Execute shell command using Kiro's executePwsh tool.
        
        This method executes a PowerShell command and returns its stdout output.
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
        """
        # Convert timeout to milliseconds for Kiro
        timeout_ms = int(timeout * 1000) if timeout else None
        
        return await self.tools.executePwsh(
            command=command,
            cwd=cwd,
            timeout=timeout_ms
        )
    
    async def file_exists(self, path: str) -> bool:
        """
        Check if file exists by attempting to read it.
        
        This method tries to read the file. If successful, the file exists.
        If FileNotFoundError is raised, the file doesn't exist.
        
        Args:
            path: File or directory path
        
        Returns:
            True if file/directory exists, False otherwise
        """
        try:
            await self.tools.readFile(
                path=path,
                explanation="Checking file existence"
            )
            return True
        except FileNotFoundError:
            return False
        except Exception:
            # Other errors (permission, etc.) mean file exists but can't be read
            return True
    
    async def list_files(
        self,
        directory: str,
        pattern: str = "*",
        recursive: bool = False
    ) -> List[str]:
        """
        List files in directory matching pattern using Kiro's listDirectory tool.
        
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
        """
        # Use listDirectory with appropriate depth
        depth = None if recursive else 1
        
        result = await self.tools.listDirectory(
            path=directory,
            depth=depth,
            explanation=f"Listing files in {directory}"
        )
        
        # Parse the result and filter by pattern
        files = self._parse_directory_listing(result)
        
        # Filter by pattern if not "*"
        if pattern != "*":
            files = self._filter_by_pattern(files, pattern)
        
        return files
    
    async def create_directory(self, path: str, parents: bool = True) -> None:
        """
        Create directory by writing a placeholder file.
        
        Kiro's fsWrite automatically creates parent directories, so we can
        create a directory by writing a .gitkeep file inside it.
        
        Args:
            path: Directory path
            parents: Whether to create parent directories (default: True)
        
        Raises:
            PermissionError: If no write permission
            IOError: If creation fails
        """
        # Create a placeholder file to ensure directory exists
        placeholder = f"{path}/.gitkeep"
        await self.tools.fsWrite(path=placeholder, text="")
    
    def _parse_directory_listing(self, listing: str) -> List[str]:
        """
        Parse the output from listDirectory tool.
        
        The listDirectory tool returns a formatted string with file information.
        This method extracts just the file paths.
        
        Args:
            listing: Output from listDirectory tool
        
        Returns:
            List of file paths
        """
        files = []
        
        # Split by lines and extract file paths
        for line in listing.split('\n'):
            line = line.strip()
            if not line or line.startswith('Directory:'):
                continue
            
            # Extract file path (format: "- path/to/file.py" or "d path/to/dir/")
            if line.startswith('- ') or line.startswith('d '):
                path = line[2:].strip()
                # Skip directories (ending with /)
                if not path.endswith('/'):
                    files.append(path)
        
        return files
    
    def _filter_by_pattern(self, files: List[str], pattern: str) -> List[str]:
        """
        Filter files by glob pattern.
        
        This method converts a glob pattern to a regex and filters the file list.
        
        Args:
            files: List of file paths
            pattern: Glob pattern (e.g., "*.py", "test_*.py")
        
        Returns:
            Filtered list of file paths
        """
        # Convert glob pattern to regex
        regex_pattern = pattern.replace('.', r'\.')
        regex_pattern = regex_pattern.replace('*', '.*')
        regex_pattern = regex_pattern.replace('?', '.')
        regex_pattern = f'^{regex_pattern}$'
        
        regex = re.compile(regex_pattern)
        
        # Filter files
        filtered = []
        for file_path in files:
            # Get just the filename for matching
            filename = Path(file_path).name
            if regex.match(filename):
                filtered.append(file_path)
        
        return filtered
