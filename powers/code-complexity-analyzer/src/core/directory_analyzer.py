"""Directory analyzer for analyzing multiple files."""

from pathlib import Path
from typing import List, Optional, Set
from dataclasses import dataclass, field
from datetime import datetime
from concurrent.futures import ProcessPoolExecutor, as_completed
import fnmatch
import multiprocessing

from ..models.complexity import FunctionComplexity, ComplexityResults
from .file_analyzer import FileAnalyzer
from .language_detector import LanguageDetector
from .threshold_manager import ThresholdManager


@dataclass
class DirectoryAnalysisOptions:
    """Options for directory analysis."""
    recursive: bool = True
    exclude_patterns: List[str] = field(default_factory=list)
    language_filter: Optional[str] = None
    project: Optional[str] = None  # For project-specific thresholds


class DirectoryAnalyzer:
    """Analyzes complexity across multiple files in a directory."""
    
    def __init__(
        self,
        threshold_manager: Optional[ThresholdManager] = None,
        parallel: bool = True,
        max_workers: Optional[int] = None
    ):
        """Initialize the directory analyzer.
        
        Args:
            threshold_manager: Optional ThresholdManager for checking violations.
                             If not provided, a default instance will be created.
            parallel: Whether to use parallel processing (default: True)
            max_workers: Maximum number of worker processes (default: CPU count)
        """
        self.threshold_manager = threshold_manager or ThresholdManager()
        self.file_analyzer = FileAnalyzer(threshold_manager=self.threshold_manager)
        self.language_detector = LanguageDetector()
        self.parallel = parallel
        self.max_workers = max_workers or multiprocessing.cpu_count()
    
    def analyze_directory(
        self,
        directory_path: str,
        options: Optional[DirectoryAnalysisOptions] = None
    ) -> ComplexityResults:
        """
        Analyze all supported files in a directory.
        
        Args:
            directory_path: Path to the directory to analyze
            options: Analysis options (recursive, exclude patterns, etc.)
        
        Returns:
            ComplexityResults with aggregated metrics
        
        Raises:
            FileNotFoundError: If the directory does not exist
            ValueError: If the path is not a directory
        """
        if options is None:
            options = DirectoryAnalysisOptions()
        
        # Validate directory
        path = Path(directory_path)
        if not path.exists():
            raise FileNotFoundError(f"Directory not found: {directory_path}")
        
        if not path.is_dir():
            raise ValueError(f"Path is not a directory: {directory_path}")
        
        # Find all files to analyze
        files_to_analyze = self._find_files(path, options)
        
        # Analyze files (parallel or sequential)
        if self.parallel and len(files_to_analyze) > 1:
            all_functions, files_analyzed, languages_detected = self._analyze_parallel(
                files_to_analyze,
                options
            )
        else:
            all_functions, files_analyzed, languages_detected = self._analyze_sequential(
                files_to_analyze,
                options
            )
        
        # Aggregate results
        return self._aggregate_results(
            all_functions,
            files_analyzed,
            languages_detected,
            directory_path
        )
    
    def _analyze_sequential(
        self,
        files: List[Path],
        options: DirectoryAnalysisOptions
    ) -> tuple[List[FunctionComplexity], int, Set[str]]:
        """
        Analyze files sequentially.
        
        Args:
            files: List of file paths to analyze
            options: Analysis options
        
        Returns:
            Tuple of (functions, files_analyzed, languages_detected)
        """
        all_functions: List[FunctionComplexity] = []
        files_analyzed = 0
        languages_detected: Set[str] = set()
        
        for file_path in files:
            try:
                # Detect language
                language = self.language_detector.detect(str(file_path))
                
                # Skip if language filter is set and doesn't match
                if options.language_filter and language != options.language_filter:
                    continue
                
                # Skip if language not supported
                if language is None or not self.language_detector.is_supported(language):
                    continue
                
                # Analyze the file
                functions = self.file_analyzer.analyze_file(
                    str(file_path),
                    language,
                    project=options.project
                )
                all_functions.extend(functions)
                files_analyzed += 1
                languages_detected.add(language)
                
            except Exception as e:
                # Log error but continue with other files
                print(f"Warning: Error analyzing {file_path}: {e}")
                continue
        
        return all_functions, files_analyzed, languages_detected
    
    def _analyze_parallel(
        self,
        files: List[Path],
        options: DirectoryAnalysisOptions
    ) -> tuple[List[FunctionComplexity], int, Set[str]]:
        """
        Analyze files in parallel using process pool.
        
        Args:
            files: List of file paths to analyze
            options: Analysis options
        
        Returns:
            Tuple of (functions, files_analyzed, languages_detected)
        """
        all_functions: List[FunctionComplexity] = []
        files_analyzed = 0
        languages_detected: Set[str] = set()
        
        # Create tasks for parallel execution
        with ProcessPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit all file analysis tasks
            future_to_file = {
                executor.submit(
                    _analyze_file_worker,
                    str(file_path),
                    options.language_filter,
                    options.project
                ): file_path
                for file_path in files
            }
            
            # Collect results as they complete
            for future in as_completed(future_to_file):
                file_path = future_to_file[future]
                try:
                    result = future.result()
                    if result:
                        functions, language = result
                        all_functions.extend(functions)
                        files_analyzed += 1
                        languages_detected.add(language)
                except Exception as e:
                    print(f"Warning: Error analyzing {file_path}: {e}")
                    continue
        
        return all_functions, files_analyzed, languages_detected
    
    def _find_files(
        self,
        directory: Path,
        options: DirectoryAnalysisOptions
    ) -> List[Path]:
        """
        Find all files to analyze based on options.
        
        Args:
            directory: Directory to search
            options: Analysis options
        
        Returns:
            List of file paths to analyze
        """
        files: List[Path] = []
        
        if options.recursive:
            # Recursive search
            for file_path in directory.rglob('*'):
                if file_path.is_file() and not self._is_excluded(file_path, options.exclude_patterns):
                    files.append(file_path)
        else:
            # Non-recursive search (immediate directory only)
            for file_path in directory.iterdir():
                if file_path.is_file() and not self._is_excluded(file_path, options.exclude_patterns):
                    files.append(file_path)
        
        return files
    
    def _is_excluded(self, file_path: Path, exclude_patterns: List[str]) -> bool:
        """
        Check if a file matches any exclude pattern.
        
        Args:
            file_path: File path to check
            exclude_patterns: List of glob patterns to exclude
        
        Returns:
            True if the file should be excluded
        """
        file_str = str(file_path)
        
        for pattern in exclude_patterns:
            if fnmatch.fnmatch(file_str, pattern):
                return True
            # Also check just the filename
            if fnmatch.fnmatch(file_path.name, pattern):
                return True
        
        return False
    
    def _aggregate_results(
        self,
        functions: List[FunctionComplexity],
        files_analyzed: int,
        languages_detected: Set[str],
        directory_path: str
    ) -> ComplexityResults:
        """
        Aggregate complexity metrics from multiple files.
        
        Args:
            functions: List of all analyzed functions
            files_analyzed: Number of files analyzed
            languages_detected: Set of detected languages
            directory_path: Path to the analyzed directory
        
        Returns:
            ComplexityResults with aggregated metrics
        """
        if not functions:
            # No functions found
            return ComplexityResults(
                analysis_id=f"dir_{datetime.now().timestamp()}",
                timestamp=datetime.now(),
                files_analyzed=files_analyzed,
                functions_analyzed=0,
                average_cyclomatic=0.0,
                average_cognitive=0.0,
                max_cyclomatic=0,
                max_cognitive=0,
                functions=[],
                violations=[],
                summary_statistics={
                    'directory': directory_path,
                    'languages': list(languages_detected),
                    'total_lines': 0,
                    'total_parameters': 0,
                }
            )
        
        # Calculate aggregated metrics
        total_cyclomatic = sum(f.cyclomatic_complexity for f in functions)
        total_cognitive = sum(f.cognitive_complexity for f in functions)
        total_lines = sum(f.lines_of_code for f in functions)
        total_parameters = sum(f.parameters_count for f in functions)
        
        avg_cyclomatic = total_cyclomatic / len(functions)
        avg_cognitive = total_cognitive / len(functions)
        
        max_cyclomatic = max(f.cyclomatic_complexity for f in functions)
        max_cognitive = max(f.cognitive_complexity for f in functions)
        
        # Find violations (functions exceeding thresholds)
        violations = [f for f in functions if f.exceeds_threshold]
        
        return ComplexityResults(
            analysis_id=f"dir_{datetime.now().timestamp()}",
            timestamp=datetime.now(),
            files_analyzed=files_analyzed,
            functions_analyzed=len(functions),
            average_cyclomatic=avg_cyclomatic,
            average_cognitive=avg_cognitive,
            max_cyclomatic=max_cyclomatic,
            max_cognitive=max_cognitive,
            functions=functions,
            violations=violations,
            summary_statistics={
                'directory': directory_path,
                'languages': sorted(list(languages_detected)),
                'total_lines': total_lines,
                'total_parameters': total_parameters,
                'avg_lines_per_function': total_lines / len(functions),
                'avg_parameters_per_function': total_parameters / len(functions),
            }
        )



def _analyze_file_worker(
    file_path: str,
    language_filter: Optional[str],
    project: Optional[str]
) -> Optional[tuple[List[FunctionComplexity], str]]:
    """
    Worker function for parallel file analysis.
    
    This function is called in a separate process for parallel execution.
    
    Args:
        file_path: Path to file to analyze
        language_filter: Optional language filter
        project: Optional project name
    
    Returns:
        Tuple of (functions, language) or None if file should be skipped
    """
    try:
        # Create fresh instances for this worker process
        language_detector = LanguageDetector()
        threshold_manager = ThresholdManager()
        file_analyzer = FileAnalyzer(threshold_manager=threshold_manager, use_cache=False)
        
        # Detect language
        language = language_detector.detect(file_path)
        
        # Skip if language filter is set and doesn't match
        if language_filter and language != language_filter:
            return None
        
        # Skip if language not supported
        if language is None or not language_detector.is_supported(language):
            return None
        
        # Analyze the file
        functions = file_analyzer.analyze_file(file_path, language, project=project)
        
        return functions, language
    
    except Exception:
        # Return None on error - will be handled by caller
        return None
