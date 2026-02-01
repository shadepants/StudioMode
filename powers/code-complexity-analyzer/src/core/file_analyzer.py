"""File analyzer for single file complexity analysis."""

from pathlib import Path
from typing import List, Optional
from ..models.complexity import FunctionComplexity
from ..analyzers.base import ComplexityAnalyzer
from ..analyzers.radon_analyzer import RadonAnalyzer
from ..analyzers.lizard_analyzer import LizardAnalyzer
from .language_detector import LanguageDetector
from .threshold_manager import ThresholdManager
from .cache import ResultCache


class FileAnalyzer:
    """Analyzes complexity of a single code file."""
    
    def __init__(
        self,
        threshold_manager: Optional[ThresholdManager] = None,
        use_cache: bool = True
    ):
        """Initialize the file analyzer with available analyzers.
        
        Args:
            threshold_manager: Optional ThresholdManager for checking violations.
                             If not provided, a default instance will be created.
            use_cache: Whether to use result caching (default: True)
        """
        self.language_detector = LanguageDetector()
        self.threshold_manager = threshold_manager or ThresholdManager()
        self.use_cache = use_cache
        self.cache = ResultCache() if use_cache else None
        self.analyzers = {
            'python': RadonAnalyzer(),
            'javascript': LizardAnalyzer(),
            'typescript': LizardAnalyzer(),
            'java': LizardAnalyzer(),
            'csharp': LizardAnalyzer(),
            'go': LizardAnalyzer(),
        }
    
    def analyze_file(
        self,
        file_path: str,
        language: Optional[str] = None,
        project: Optional[str] = None
    ) -> List[FunctionComplexity]:
        """
        Analyze a single file and return complexity metrics.
        
        Args:
            file_path: Path to the file to analyze
            language: Programming language (optional, auto-detected if omitted)
            project: Optional project name for project-specific thresholds
        
        Returns:
            List of FunctionComplexity objects for all functions in the file
        
        Raises:
            FileNotFoundError: If the file does not exist
            ValueError: If the language is not supported
        """
        # Check if file exists
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        if not path.is_file():
            raise ValueError(f"Path is not a file: {file_path}")
        
        # Check cache first
        if self.use_cache and self.cache:
            cached_result = self.cache.get(file_path)
            if cached_result is not None:
                return cached_result
        
        # Detect language if not provided
        if language is None:
            language = self.language_detector.detect(file_path)
        
        # Validate language is supported
        if not self.language_detector.is_supported(language):
            raise ValueError(
                f"Unsupported language: {language}. "
                f"Supported languages: {', '.join(self.language_detector.get_supported_languages())}"
            )
        
        # Get appropriate analyzer
        analyzer = self.analyzers.get(language)
        if analyzer is None:
            raise ValueError(
                f"No analyzer available for language: {language}"
            )
        
        # Analyze the file (analyzers don't take language parameter)
        try:
            results = analyzer.analyze_file(file_path)
            
            # Check thresholds for each function
            for function in results:
                self._check_thresholds(function, language, project)
            
            # Cache the results
            if self.use_cache and self.cache:
                self.cache.set(file_path, results)
            
            return results
        except Exception as e:
            # Re-raise with more context
            raise RuntimeError(
                f"Error analyzing file {file_path}: {str(e)}"
            ) from e
    
    def _check_thresholds(
        self,
        function: FunctionComplexity,
        language: str,
        project: Optional[str] = None
    ) -> None:
        """
        Check if a function exceeds complexity thresholds.
        
        Updates the function's exceeds_threshold and threshold_violations fields in-place.
        
        Args:
            function: FunctionComplexity object to check
            language: Programming language for language-specific thresholds
            project: Optional project name for project-specific thresholds
        
        Validates: Requirements 3.3 - Flag functions exceeding thresholds
        """
        violations = []
        
        # Check cyclomatic complexity threshold
        if self.threshold_manager.check_threshold(
            "cyclomatic",
            function.cyclomatic_complexity,
            language=language,
            project=project
        ):
            threshold = self.threshold_manager.get_threshold(
                "cyclomatic",
                language=language,
                project=project
            )
            violations.append(
                f"cyclomatic complexity {function.cyclomatic_complexity} exceeds threshold {threshold}"
            )
        
        # Check cognitive complexity threshold
        if self.threshold_manager.check_threshold(
            "cognitive",
            function.cognitive_complexity,
            language=language,
            project=project
        ):
            threshold = self.threshold_manager.get_threshold(
                "cognitive",
                language=language,
                project=project
            )
            violations.append(
                f"cognitive complexity {function.cognitive_complexity} exceeds threshold {threshold}"
            )
        
        # Update function fields
        function.exceeds_threshold = len(violations) > 0
        function.threshold_violations = violations
