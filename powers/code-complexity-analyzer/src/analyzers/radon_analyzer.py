"""Radon-based complexity analyzer for Python.

Validates: Requirements 1.1, 1.2, 1.4, 7.1 - Python complexity analysis
"""

from typing import List
import os

try:
    from radon.complexity import cc_visit
    from radon.visitors import ComplexityVisitor
except ImportError:
    raise ImportError(
        "radon library is required for Python analysis. "
        "Install it with: pip install radon"
    )

from src.models.complexity import FunctionComplexity
from src.analyzers.base import ComplexityAnalyzer


class RadonAnalyzer(ComplexityAnalyzer):
    """Complexity analyzer for Python using the Radon library.
    
    Radon provides:
    - Cyclomatic complexity (McCabe complexity)
    - Cognitive complexity estimation
    - Function-level metrics
    """
    
    def __init__(self):
        """Initialize the Radon analyzer."""
        self._supported_languages = ["python"]
    
    def supports_language(self, language: str) -> bool:
        """Check if this analyzer supports the given language.
        
        Args:
            language: Language identifier
            
        Returns:
            True if language is "python", False otherwise
        """
        return language.lower() in self._supported_languages
    
    def get_supported_languages(self) -> List[str]:
        """Return list of supported languages.
        
        Returns:
            List containing "python"
        """
        return self._supported_languages.copy()
    
    def analyze_file(self, file_path: str) -> List[FunctionComplexity]:
        """Analyze a Python file and return complexity metrics.
        
        Args:
            file_path: Path to the Python file
            
        Returns:
            List of FunctionComplexity objects for all functions/methods
            
        Raises:
            FileNotFoundError: If file does not exist
            SyntaxError: If file contains syntax errors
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
        
        return self.analyze_content(content, file_path, "python")
    
    def analyze_content(self, content: str, file_path: str, language: str) -> List[FunctionComplexity]:
        """Analyze Python code content directly.
        
        Args:
            content: Python source code
            file_path: File path (for error reporting)
            language: Language identifier (must be "python")
            
        Returns:
            List of FunctionComplexity objects
            
        Raises:
            SyntaxError: If code contains syntax errors
            ValueError: If language is not Python
        """
        if not self.supports_language(language):
            raise ValueError(f"RadonAnalyzer does not support language: {language}")
        
        # Handle empty files
        if not content or not content.strip():
            return []
        
        try:
            # Use Radon to analyze complexity
            complexity_results = cc_visit(content)
        except SyntaxError as e:
            # Provide descriptive error for syntax errors
            raise SyntaxError(
                f"Syntax error in {file_path} at line {e.lineno}: {e.msg}"
            ) from e
        except Exception as e:
            # Handle other parsing errors
            raise ValueError(
                f"Could not analyze {file_path}: {str(e)}"
            ) from e
        
        # Convert Radon results to our data model
        functions = []
        for result in complexity_results:
            # Calculate cognitive complexity (approximation based on cyclomatic)
            # Radon doesn't provide cognitive complexity directly, so we estimate it
            cognitive_complexity = self._estimate_cognitive_complexity(result)
            
            function_complexity = FunctionComplexity(
                name=result.name,
                line_number=result.lineno,
                cyclomatic_complexity=result.complexity,
                cognitive_complexity=cognitive_complexity,
                parameters_count=len(result.classname.split('.')) if (hasattr(result, 'classname') and result.classname) else 0,
                lines_of_code=result.endline - result.lineno + 1,
                nesting_depth=self._calculate_nesting_depth(result),
                file_path=file_path,
                language="python",
            )
            functions.append(function_complexity)
        
        return functions
    
    def _estimate_cognitive_complexity(self, radon_result) -> int:
        """Estimate cognitive complexity from Radon's cyclomatic complexity.
        
        Cognitive complexity is typically higher than cyclomatic complexity
        because it accounts for nesting and other factors that make code
        harder to understand.
        
        This is a rough approximation:
        - Base cognitive = cyclomatic complexity
        - Add penalty for nesting (if detectable)
        - Add penalty for complex boolean expressions
        
        Args:
            radon_result: Radon complexity result object
            
        Returns:
            Estimated cognitive complexity score
        """
        # Start with cyclomatic complexity as base
        cognitive = radon_result.complexity
        
        # Add penalty for class methods (nesting)
        if hasattr(radon_result, 'classname') and radon_result.classname:
            cognitive += 1
        
        # Cognitive complexity is typically 1.2-1.5x cyclomatic for complex code
        # Use a conservative multiplier
        cognitive = int(cognitive * 1.3)
        
        return cognitive
    
    def _calculate_nesting_depth(self, radon_result) -> int:
        """Calculate nesting depth from Radon result.
        
        Args:
            radon_result: Radon complexity result object
            
        Returns:
            Estimated nesting depth
        """
        # Radon doesn't directly provide nesting depth
        # We can estimate it from the complexity and function type
        
        # Class methods have at least depth 1
        if hasattr(radon_result, 'classname') and radon_result.classname:
            base_depth = 1
        else:
            base_depth = 0
        
        # Higher complexity often correlates with deeper nesting
        # This is a rough heuristic
        if radon_result.complexity > 10:
            return base_depth + 3
        elif radon_result.complexity > 5:
            return base_depth + 2
        elif radon_result.complexity > 2:
            return base_depth + 1
        else:
            return base_depth
