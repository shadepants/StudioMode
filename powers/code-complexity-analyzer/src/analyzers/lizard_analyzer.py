"""Lizard-based complexity analyzer for multiple languages.

Validates: Requirements 7.2-7.6 - Multi-language support
"""

from typing import List
import os

try:
    import lizard
except ImportError:
    raise ImportError(
        "lizard library is required for multi-language analysis. "
        "Install it with: pip install lizard"
    )

from src.models.complexity import FunctionComplexity
from src.analyzers.base import ComplexityAnalyzer


class LizardAnalyzer(ComplexityAnalyzer):
    """Complexity analyzer for multiple languages using Lizard.
    
    Lizard supports:
    - JavaScript, TypeScript
    - Java
    - C#
    - Go
    - And many more languages
    
    Provides:
    - Cyclomatic complexity (McCabe complexity)
    - Lines of code
    - Parameter count
    - Token count
    """
    
    def __init__(self):
        """Initialize the Lizard analyzer."""
        # Languages supported by this analyzer
        # Note: Lizard supports more, but we focus on the requirements
        self._supported_languages = [
            "javascript",
            "typescript",
            "java",
            "csharp",
            "go",
        ]
        
        # Map our language names to Lizard's language names
        self._language_map = {
            "javascript": "javascript",
            "typescript": "javascript",  # Lizard treats TypeScript as JavaScript
            "java": "java",
            "csharp": "csharp",
            "go": "go",
        }
    
    def supports_language(self, language: str) -> bool:
        """Check if this analyzer supports the given language.
        
        Args:
            language: Language identifier
            
        Returns:
            True if language is supported, False otherwise
        """
        return language.lower() in self._supported_languages
    
    def get_supported_languages(self) -> List[str]:
        """Return list of supported languages.
        
        Returns:
            List of language identifiers
        """
        return self._supported_languages.copy()
    
    def analyze_file(self, file_path: str) -> List[FunctionComplexity]:
        """Analyze a file and return complexity metrics.
        
        Args:
            file_path: Path to the file
            
        Returns:
            List of FunctionComplexity objects for all functions/methods
            
        Raises:
            FileNotFoundError: If file does not exist
            ValueError: If file cannot be analyzed
        """
        # Check if file exists
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
        
        # Read file content
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
        except Exception as e:
            raise ValueError(f"Could not read file {file_path}: {e}")
        
        # Detect language from file extension
        from src.core.language_detector import LanguageDetector
        try:
            language = LanguageDetector.detect_from_extension(file_path)
            if not language or not self.supports_language(language):
                raise ValueError(f"Unsupported language for file: {file_path}")
        except Exception as e:
            raise ValueError(f"Could not detect language for {file_path}: {e}")
        
        return self.analyze_content(content, file_path, language)
    
    def analyze_content(self, content: str, file_path: str, language: str) -> List[FunctionComplexity]:
        """Analyze code content directly.
        
        Args:
            content: Source code content
            file_path: File path (for error reporting)
            language: Language identifier
            
        Returns:
            List of FunctionComplexity objects
            
        Raises:
            ValueError: If language is not supported or analysis fails
        """
        if not self.supports_language(language):
            raise ValueError(f"LizardAnalyzer does not support language: {language}")
        
        # Handle empty files
        if not content or not content.strip():
            return []
        
        try:
            # Analyze with Lizard
            # Lizard can analyze code directly from string
            analysis = lizard.analyze_file.analyze_source_code(file_path, content)
        except Exception as e:
            # Lizard may raise various exceptions for syntax errors
            raise ValueError(
                f"Could not analyze {file_path}: {str(e)}"
            ) from e
        
        # Convert Lizard results to our data model
        functions = []
        for func in analysis.function_list:
            # Estimate cognitive complexity from cyclomatic complexity
            cognitive_complexity = self._estimate_cognitive_complexity(func)
            
            # Calculate nesting depth estimate
            nesting_depth = self._estimate_nesting_depth(func)
            
            function_complexity = FunctionComplexity(
                name=func.name,
                line_number=func.start_line,
                cyclomatic_complexity=func.cyclomatic_complexity,
                cognitive_complexity=cognitive_complexity,
                parameters_count=func.parameter_count,
                lines_of_code=func.nloc,  # Number of lines of code
                nesting_depth=nesting_depth,
                file_path=file_path,
                language=language,
            )
            functions.append(function_complexity)
        
        return functions
    
    def _estimate_cognitive_complexity(self, lizard_func) -> int:
        """Estimate cognitive complexity from Lizard metrics.
        
        Cognitive complexity accounts for:
        - Cyclomatic complexity (base)
        - Nesting depth (increases cognitive load)
        - Token count (longer functions are harder to understand)
        
        Args:
            lizard_func: Lizard function analysis result
            
        Returns:
            Estimated cognitive complexity score
        """
        # Start with cyclomatic complexity
        cognitive = lizard_func.cyclomatic_complexity
        
        # Add penalty for long functions (more tokens = harder to understand)
        if lizard_func.token_count > 200:
            cognitive += 3
        elif lizard_func.token_count > 100:
            cognitive += 2
        elif lizard_func.token_count > 50:
            cognitive += 1
        
        # Add penalty for many parameters (increases cognitive load)
        if lizard_func.parameter_count > 5:
            cognitive += 2
        elif lizard_func.parameter_count > 3:
            cognitive += 1
        
        # Cognitive complexity is typically higher than cyclomatic
        # Apply a multiplier for complex functions
        if cognitive > 10:
            cognitive = int(cognitive * 1.4)
        elif cognitive > 5:
            cognitive = int(cognitive * 1.3)
        else:
            cognitive = int(cognitive * 1.2)
        
        return cognitive
    
    def _estimate_nesting_depth(self, lizard_func) -> int:
        """Estimate nesting depth from Lizard metrics.
        
        Args:
            lizard_func: Lizard function analysis result
            
        Returns:
            Estimated nesting depth
        """
        # Lizard doesn't directly provide nesting depth
        # We estimate it from cyclomatic complexity and function length
        
        complexity = lizard_func.cyclomatic_complexity
        nloc = lizard_func.nloc
        
        # Higher complexity with fewer lines suggests deeper nesting
        if complexity > 15:
            return 4
        elif complexity > 10:
            return 3
        elif complexity > 5:
            return 2
        elif complexity > 2:
            return 1
        else:
            return 0
