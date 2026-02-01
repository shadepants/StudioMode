"""
CI/CD integration for complexity analysis.

This module provides CI/CD-specific functionality including exit codes,
baseline comparison, and CI-friendly output formatting.
"""

import json
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional
from dataclasses import dataclass

from ..models.complexity import ComplexityResults, FunctionComplexity


@dataclass
class BaselineComparison:
    """Comparison between current and baseline complexity."""
    file_path: str
    function_name: str
    baseline_complexity: int
    current_complexity: int
    change: int
    change_percentage: float
    exceeds_tolerance: bool
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'file_path': self.file_path,
            'function_name': self.function_name,
            'baseline_complexity': self.baseline_complexity,
            'current_complexity': self.current_complexity,
            'change': self.change,
            'change_percentage': self.change_percentage,
            'exceeds_tolerance': self.exceeds_tolerance
        }


class CICDRunner:
    """
    CI/CD integration runner for complexity analysis.
    
    Provides exit code logic, baseline comparison, and CI-friendly output.
    """
    
    EXIT_SUCCESS = 0
    EXIT_VIOLATIONS = 1
    EXIT_BASELINE_EXCEEDED = 2
    EXIT_ERROR = 3
    
    def __init__(self, baseline_file: Optional[str] = None, tolerance: float = 0.1):
        """
        Initialize CI/CD runner.
        
        Args:
            baseline_file: Optional path to baseline complexity file
            tolerance: Tolerance for baseline comparison (e.g., 0.1 for 10%)
        """
        self.baseline_file = baseline_file
        self.tolerance = tolerance
        self.baseline_data: Optional[Dict[str, Any]] = None
        
        if baseline_file:
            self._load_baseline()
    
    def _load_baseline(self):
        """Load baseline complexity data from file."""
        if not self.baseline_file:
            return
        
        baseline_path = Path(self.baseline_file)
        if not baseline_path.exists():
            print(f"Warning: Baseline file not found: {self.baseline_file}", file=sys.stderr)
            return
        
        try:
            with open(baseline_path, 'r', encoding='utf-8') as f:
                self.baseline_data = json.load(f)
        except Exception as e:
            print(f"Error loading baseline file: {e}", file=sys.stderr)
    
    def check_violations(self, results: ComplexityResults) -> bool:
        """
        Check if there are any threshold violations.
        
        Args:
            results: Complexity analysis results
        
        Returns:
            True if violations exist, False otherwise
        """
        return len(results.violations) > 0
    
    def compare_with_baseline(
        self,
        results: ComplexityResults,
        metric: str = "cyclomatic"
    ) -> List[BaselineComparison]:
        """
        Compare current results with baseline.
        
        Args:
            results: Current complexity analysis results
            metric: Metric to compare ("cyclomatic" or "cognitive")
        
        Returns:
            List of baseline comparisons
        """
        if not self.baseline_data:
            return []
        
        comparisons = []
        
        # Build lookup for current results
        current_lookup = {
            (func.file_path, func.name): func
            for func in results.functions
        }
        
        # Compare with baseline
        baseline_functions = self.baseline_data.get('functions', [])
        
        for baseline_func in baseline_functions:
            file_path = baseline_func.get('file_path')
            func_name = baseline_func.get('name')
            baseline_complexity = baseline_func.get(f'{metric}_complexity', 0)
            
            key = (file_path, func_name)
            if key in current_lookup:
                current_func = current_lookup[key]
                current_complexity = getattr(current_func, f'{metric}_complexity')
                
                change = current_complexity - baseline_complexity
                
                # Calculate percentage change
                if baseline_complexity > 0:
                    change_percentage = (change / baseline_complexity) * 100
                else:
                    change_percentage = 100.0 if change > 0 else 0.0
                
                # Check if exceeds tolerance
                exceeds_tolerance = change_percentage > (self.tolerance * 100)
                
                comparisons.append(BaselineComparison(
                    file_path=file_path,
                    function_name=func_name,
                    baseline_complexity=baseline_complexity,
                    current_complexity=current_complexity,
                    change=change,
                    change_percentage=change_percentage,
                    exceeds_tolerance=exceeds_tolerance
                ))
        
        return comparisons
    
    def has_baseline_violations(self, comparisons: List[BaselineComparison]) -> bool:
        """
        Check if any comparisons exceed baseline tolerance.
        
        Args:
            comparisons: List of baseline comparisons
        
        Returns:
            True if any exceed tolerance
        """
        return any(comp.exceeds_tolerance for comp in comparisons)
    
    def format_ci_output(
        self,
        results: ComplexityResults,
        comparisons: Optional[List[BaselineComparison]] = None
    ) -> str:
        """
        Format results for CI/CD output.
        
        Args:
            results: Complexity analysis results
            comparisons: Optional baseline comparisons
        
        Returns:
            Formatted output string
        """
        lines = []
        
        # Header
        lines.append("=" * 80)
        lines.append("CODE COMPLEXITY ANALYSIS REPORT")
        lines.append("=" * 80)
        lines.append("")
        
        # Summary
        lines.append("SUMMARY:")
        lines.append(f"  Files analyzed: {results.files_analyzed}")
        lines.append(f"  Functions analyzed: {results.functions_analyzed}")
        lines.append(f"  Average cyclomatic complexity: {results.average_cyclomatic:.2f}")
        lines.append(f"  Average cognitive complexity: {results.average_cognitive:.2f}")
        lines.append(f"  Max cyclomatic complexity: {results.max_cyclomatic}")
        lines.append(f"  Max cognitive complexity: {results.max_cognitive}")
        lines.append("")
        
        # Violations
        if results.violations:
            lines.append(f"THRESHOLD VIOLATIONS: {len(results.violations)}")
            lines.append("-" * 80)
            for violation in results.violations:
                lines.append(f"  {violation.file_path}:{violation.line_number}")
                lines.append(f"    Function: {violation.name}")
                lines.append(f"    Cyclomatic: {violation.cyclomatic_complexity}")
                lines.append(f"    Cognitive: {violation.cognitive_complexity}")
                lines.append(f"    Violations: {', '.join(violation.threshold_violations)}")
                lines.append("")
        else:
            lines.append("THRESHOLD VIOLATIONS: None")
            lines.append("")
        
        # Baseline comparison
        if comparisons:
            violations = [c for c in comparisons if c.exceeds_tolerance]
            if violations:
                lines.append(f"BASELINE VIOLATIONS: {len(violations)}")
                lines.append("-" * 80)
                for comp in violations:
                    lines.append(f"  {comp.file_path}")
                    lines.append(f"    Function: {comp.function_name}")
                    lines.append(f"    Baseline: {comp.baseline_complexity}")
                    lines.append(f"    Current: {comp.current_complexity}")
                    lines.append(f"    Change: {comp.change:+d} ({comp.change_percentage:+.1f}%)")
                    lines.append("")
            else:
                lines.append("BASELINE VIOLATIONS: None")
                lines.append("")
        
        lines.append("=" * 80)
        
        return "\n".join(lines)
    
    def run(
        self,
        results: ComplexityResults,
        metric: str = "cyclomatic",
        verbose: bool = True
    ) -> int:
        """
        Run CI/CD checks and return appropriate exit code.
        
        Args:
            results: Complexity analysis results
            metric: Metric to use for baseline comparison
            verbose: Whether to print output
        
        Returns:
            Exit code (0 = success, 1 = violations, 2 = baseline exceeded, 3 = error)
        """
        # Check for threshold violations
        has_violations = self.check_violations(results)
        
        # Compare with baseline if available
        comparisons = []
        has_baseline_violations = False
        
        if self.baseline_data:
            comparisons = self.compare_with_baseline(results, metric)
            has_baseline_violations = self.has_baseline_violations(comparisons)
        
        # Format and print output
        if verbose:
            output = self.format_ci_output(results, comparisons if comparisons else None)
            print(output)
        
        # Determine exit code
        if has_violations:
            if verbose:
                print("\n❌ FAILED: Complexity threshold violations detected", file=sys.stderr)
            return self.EXIT_VIOLATIONS
        
        if has_baseline_violations:
            if verbose:
                print("\n❌ FAILED: Complexity increased beyond baseline tolerance", file=sys.stderr)
            return self.EXIT_BASELINE_EXCEEDED
        
        if verbose:
            print("\n✅ PASSED: All complexity checks passed")
        
        return self.EXIT_SUCCESS
    
    def save_baseline(self, results: ComplexityResults, output_file: Optional[str] = None):
        """
        Save current results as baseline.
        
        Args:
            results: Complexity analysis results
            output_file: Optional output file path (defaults to baseline_file)
        """
        output_path = output_file or self.baseline_file or '.complexity_baseline.json'
        
        baseline_data = {
            'timestamp': results.timestamp.isoformat(),
            'files_analyzed': results.files_analyzed,
            'functions_analyzed': results.functions_analyzed,
            'functions': [
                {
                    'file_path': func.file_path,
                    'name': func.name,
                    'line_number': func.line_number,
                    'cyclomatic_complexity': func.cyclomatic_complexity,
                    'cognitive_complexity': func.cognitive_complexity
                }
                for func in results.functions
            ]
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(baseline_data, f, indent=2)
        
        print(f"Baseline saved to: {output_path}")
