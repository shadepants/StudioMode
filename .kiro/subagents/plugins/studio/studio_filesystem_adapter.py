"""
Studio FileSystem Adapter Implementation.

This module implements the FileSystemAdapter interface for Studio Mode,
using standard Python asynchronous file operations (aiofiles).
"""

from typing import List, Optional
import asyncio
import os
from pathlib import Path
try:
    import aiofiles
except ImportError:
    # Fallback/mock for environments without aiofiles installed
    # In a real environment, this would be a hard dependency
    pass

from core.interfaces.filesystem_adapter import FileSystemAdapter

class StudioFileSystemAdapter(FileSystemAdapter):
    """
    Filesystem adapter for Studio Mode.
    
    Uses standard Python file operations via aiofiles and asyncio.subprocess.
    """
    
    async def write_file(self, path: str, content: str) -> None:
        """
        Write content to a file.
        
        Args:
            path: File path
            content: Content to write
        """
        # Ensure directory exists
        directory = os.path.dirname(path)
        if directory:
            os.makedirs(directory, exist_ok=True)
            
        try:
            async with aiofiles.open(path, 'w', encoding='utf-8') as f:
                await f.write(content)
        except NameError:
            # Fallback if aiofiles not installed (e.g. in test env without deps)
            with open(path, 'w', encoding='utf-8') as f:
                f.write(content)
    
    async def modify_file(self, path: str, old_content: str, new_content: str) -> None:
        """
        Modify file content.
        
        Args:
            path: File path
            old_content: Content to replace
            new_content: Replacement content
        """
        try:
            async with aiofiles.open(path, 'r', encoding='utf-8') as f:
                content = await f.read()
        except NameError:
            with open(path, 'r', encoding='utf-8') as f:
                content = f.read()
        
        updated = content.replace(old_content, new_content)
        
        try:
            async with aiofiles.open(path, 'w', encoding='utf-8') as f:
                await f.write(updated)
        except NameError:
            with open(path, 'w', encoding='utf-8') as f:
                f.write(updated)
    
    async def read_file(self, path: str) -> str:
        """
        Read file content.
        
        Args:
            path: File path
            
        Returns:
            File content
        """
        try:
            async with aiofiles.open(path, 'r', encoding='utf-8') as f:
                return await f.read()
        except NameError:
            with open(path, 'r', encoding='utf-8') as f:
                return f.read()
    
    async def execute_command(
        self,
        command: str,
        cwd: Optional[str] = ".",
        timeout: Optional[float] = 30.0
    ) -> str:
        """
        Execute shell command.
        
        Args:
            command: Command to execute
            cwd: Working directory
            timeout: Timeout in seconds
            
        Returns:
            Command stdout/stderr combined
        """
        proc = await asyncio.create_subprocess_shell(
            command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=cwd
        )
        
        try:
            stdout, stderr = await asyncio.wait_for(
                proc.communicate(),
                timeout=timeout
            )
            return stdout.decode() + stderr.decode()
        except asyncio.TimeoutError:
            proc.kill()
            raise TimeoutError(f"Command timed out: {command}")
    
    async def file_exists(self, path: str) -> bool:
        """Check if file exists."""
        return Path(path).exists()
    
    async def list_files(
        self,
        directory: str,
        pattern: str = "*",
        recursive: bool = False
    ) -> List[str]:
        """
        List files in directory.
        
        Args:
            directory: Directory path
            pattern: Glob pattern
            recursive: Whether to search recursively
            
        Returns:
            List of file paths
        """
        path = Path(directory)
        if not path.exists():
            return []
            
        if recursive:
            return [str(f) for f in path.rglob(pattern) if f.is_file()]
        return [str(f) for f in path.glob(pattern) if f.is_file()]
    
    async def create_directory(self, path: str, parents: bool = True) -> None:
        """Create directory."""
        Path(path).mkdir(parents=parents, exist_ok=True)
