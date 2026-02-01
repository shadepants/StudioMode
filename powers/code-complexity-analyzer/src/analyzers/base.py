"""Abstract base class for complexity analyzers.

Validates: Requirements 1.1, 1.2 - Complexity calculation
"""

from abc import ABC, abstractmethod
from typing import List

from src.models.complexity import FunctionComplexity


class ComplexityAnalyzer(ABC):
    """Abstract base class for language-specific complexity analyzers.
    
    Each analyzer implementation is responsible for:
    - Parsing code in a specific language
    - Calculating cyclomatic complexity
    - Calculating cognitive complexity
    - Extracting function metadata
    """
    
    @abstractmethod
    def analyze_file(self, file_path: str) -> List[FunctionComplexity]:
        """Analyze a single file and return complexity metrics for all functions.
        
        Args:
            file_path: Path to the file to analyze
            
        Returns:
            List of FunctionComplexity objects, one per function/method
            
        Raises:
            FileNotFoundError: If file does not exist
            SyntaxError: If file contains syntax errors
            ValueError: If file cannot be analyzed
        """
        pass
    
    @abstractmethod
    def supports_language(self, language: str) -> bool:
        """Check if this analyzer supports the given language.
        
        Args:
            language: Language identifier (e.g., "python", "javascript")
            
        Returns:
            True if this analyzer can handle the language, False otherwise
        """
        pass
    
    @abstractmethod
    def get_supported_languages(self) -> List[str]:
        """Return list of languages supported by this analyzer.
        
        Returns:
            List of language identifiers
        """
        pass
    
    def analyze_content(self, content: str, file_path: str, language: str) -> List[FunctionComplexity]:
        """Analyze code content directly (without reading from file).
        
        This is an optional method that analyzers can override for better
        performance or testing. Default implementation writes to temp file.
        
        Args:
            content: Source code content
            file_path: Virtual file path (for error reporting)
            language: Language identifier
            
        Returns:
            List of FunctionComplexity objects
        """
        # Default implementation: subclasses should override for better performance
        import tempfile
        import os
        
        # Determine appropriate file extension
        extension_map = {
            "python": ".py",
            "javascript": ".js",
            "typescript": ".ts",
            "java": ".java",
            "csharp": ".cs",
            "go": ".go",
        }
        extension = extension_map.get(language, ".txt")
        
        # Write to temporary file
        with tempfile.NamedTemporaryFile(mode='w', suffix=extension, delete=False) as f:
            f.write(content)
            temp_path = f.name
        
        try:
            # Analyze the temporary file
            results = self.analyze_file(temp_path)
            
            # Update file paths to use the virtual path
            for result in results:
                result.file_path = file_path
            
            return results
        finally:
            # Clean up temporary file
            try:
                os.unlink(temp_path)
            except:
                pass
