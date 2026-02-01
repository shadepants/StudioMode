"""Refactoring suggestion engine for complex code.

This module provides the RefactoringEngine class that analyzes FunctionComplexity
objects and generates actionable RefactoringSuggestion objects for functions that
exceed complexity thresholds.

Validates: Requirements 4.1-4.5 - Refactoring suggestions
"""

from typing import List, Optional, Tuple
from ..models.complexity import FunctionComplexity, RefactoringSuggestion
from .threshold_manager import ThresholdManager


class RefactoringEngine:
    """Generates refactoring suggestions for complex code.
    
    The engine analyzes FunctionComplexity objects and identifies specific
    complexity issues such as:
    - High cyclomatic complexity (too many branches)
    - High cognitive complexity (difficult to understand)
    - Deep nesting (nested conditionals/loops)
    - Too many parameters
    - Long functions
    
    For each issue, it provides actionable recommendations prioritized by
    their potential impact on code quality.
    
    Validates: Requirements 4.1-4.5
    """
    
    # Thresholds for additional complexity issues
    DEEP_NESTING_THRESHOLD = 3
    TOO_MANY_PARAMETERS_THRESHOLD = 5
    LONG_FUNCTION_THRESHOLD = 50
    
    def __init__(self, threshold_manager: Optional[ThresholdManager] = None) -> None:
        """Initialize the refactoring engine.
        
        Args:
            threshold_manager: Optional ThresholdManager for checking thresholds.
                             If not provided, a default instance is created.
        """
        self.threshold_manager = threshold_manager or ThresholdManager()
    
    def suggest_refactoring(
        self,
        function: FunctionComplexity,
        language: Optional[str] = None,
    ) -> Optional[RefactoringSuggestion]:
        """Generate refactoring suggestions for a function.
        
        Args:
            function: The FunctionComplexity object to analyze
            language: Optional language override (uses function.language if not provided)
        
        Returns:
            RefactoringSuggestion if the function exceeds thresholds, None otherwise
        
        Validates: Requirements 4.1, 4.5
        """
        lang = language or function.language
        
        # Check if function exceeds any thresholds
        cyclomatic_exceeds = self.threshold_manager.check_threshold(
            "cyclomatic",
            function.cyclomatic_complexity,
            language=lang,
        )
        cognitive_exceeds = self.threshold_manager.check_threshold(
            "cognitive",
            function.cognitive_complexity,
            language=lang,
        )
        
        # Requirement 4.5: No suggestions for functions below thresholds
        if not cyclomatic_exceeds and not cognitive_exceeds:
            return None
        
        # Identify complexity issues
        issues = self._identify_complexity_issues(function)
        
        # Generate suggestions for each issue
        suggestions = self._generate_suggestions(function, issues)
        
        # Prioritize suggestions by impact
        priority = self._calculate_priority(function, issues)
        
        # Estimate impact
        estimated_impact = self._estimate_impact(function, issues)
        
        # Generate code examples if applicable
        code_examples = self._generate_code_examples(function, issues)
        
        return RefactoringSuggestion(
            function_name=function.name,
            file_path=function.file_path,
            complexity_issues=issues,
            suggestions=suggestions,
            priority=priority,
            estimated_impact=estimated_impact,
            code_examples=code_examples,
        )
    
    def suggest_refactoring_batch(
        self,
        functions: List[FunctionComplexity],
        language: Optional[str] = None,
    ) -> List[RefactoringSuggestion]:
        """Generate refactoring suggestions for multiple functions.
        
        Args:
            functions: List of FunctionComplexity objects to analyze
            language: Optional language override
        
        Returns:
            List of RefactoringSuggestion objects (only for functions exceeding thresholds)
        
        Validates: Requirements 4.1, 4.5
        """
        suggestions = []
        for function in functions:
            suggestion = self.suggest_refactoring(function, language=language)
            if suggestion:
                suggestions.append(suggestion)
        return suggestions
    
    def _identify_complexity_issues(self, function: FunctionComplexity) -> List[str]:
        """Identify specific complexity issues in a function.
        
        Args:
            function: The FunctionComplexity object to analyze
        
        Returns:
            List of issue identifiers (e.g., "high_cyclomatic", "deep_nesting")
        
        Validates: Requirements 4.2
        """
        issues = []
        
        # Check cyclomatic complexity
        cyclomatic_threshold = self.threshold_manager.get_threshold(
            "cyclomatic",
            language=function.language,
        )
        if function.cyclomatic_complexity > cyclomatic_threshold:
            issues.append("high_cyclomatic_complexity")
        
        # Check cognitive complexity
        cognitive_threshold = self.threshold_manager.get_threshold(
            "cognitive",
            language=function.language,
        )
        if function.cognitive_complexity > cognitive_threshold:
            issues.append("high_cognitive_complexity")
        
        # Check nesting depth
        if function.nesting_depth > self.DEEP_NESTING_THRESHOLD:
            issues.append("deep_nesting")
        
        # Check parameter count
        if function.parameters_count > self.TOO_MANY_PARAMETERS_THRESHOLD:
            issues.append("too_many_parameters")
        
        # Check function length
        if function.lines_of_code > self.LONG_FUNCTION_THRESHOLD:
            issues.append("long_function")
        
        return issues
    
    def _generate_suggestions(
        self,
        function: FunctionComplexity,
        issues: List[str],
    ) -> List[str]:
        """Generate actionable recommendations for identified issues.
        
        Args:
            function: The FunctionComplexity object
            issues: List of identified complexity issues
        
        Returns:
            List of actionable recommendation strings
        
        Validates: Requirements 4.3
        """
        suggestions = []
        
        if "high_cyclomatic_complexity" in issues:
            suggestions.extend([
                "Reduce branching logic by extracting conditional blocks into separate methods",
                "Consider using polymorphism or strategy pattern instead of multiple if/else branches",
                "Simplify complex boolean conditions using early returns or guard clauses",
            ])
        
        if "high_cognitive_complexity" in issues:
            suggestions.extend([
                "Break down complex logic into smaller, well-named helper methods",
                "Use early returns to reduce nesting and improve readability",
                "Extract nested loops or conditionals into separate functions with descriptive names",
            ])
        
        if "deep_nesting" in issues:
            suggestions.extend([
                "Use guard clauses to handle edge cases early and reduce nesting",
                "Extract nested logic into separate methods with clear names",
                "Consider flattening nested conditionals using boolean operators",
            ])
        
        if "too_many_parameters" in issues:
            suggestions.extend([
                "Group related parameters into a parameter object or data class",
                "Consider using a builder pattern for complex object construction",
                "Evaluate if some parameters can be instance variables or configuration",
            ])
        
        if "long_function" in issues:
            suggestions.extend([
                "Apply the Single Responsibility Principle: split function into focused sub-functions",
                "Extract logical sections into well-named helper methods",
                "Consider if this function is doing too much and should be split into multiple functions",
            ])
        
        return suggestions
    
    def _calculate_priority(
        self,
        function: FunctionComplexity,
        issues: List[str],
    ) -> str:
        """Calculate priority based on severity of complexity issues.
        
        Priority levels:
        - high: Multiple severe issues or extremely high complexity
        - medium: Single severe issue or moderate complexity
        - low: Minor issues or slightly above threshold
        
        Args:
            function: The FunctionComplexity object
            issues: List of identified complexity issues
        
        Returns:
            Priority string: "high", "medium", or "low"
        
        Validates: Requirements 4.4
        """
        # Calculate severity score
        severity_score = 0
        
        # High cyclomatic complexity is severe
        cyclomatic_threshold = self.threshold_manager.get_threshold(
            "cyclomatic",
            language=function.language,
        )
        if function.cyclomatic_complexity > cyclomatic_threshold * 2:
            severity_score += 3
        elif function.cyclomatic_complexity > cyclomatic_threshold:
            severity_score += 1
        
        # High cognitive complexity is severe
        cognitive_threshold = self.threshold_manager.get_threshold(
            "cognitive",
            language=function.language,
        )
        if function.cognitive_complexity > cognitive_threshold * 2:
            severity_score += 3
        elif function.cognitive_complexity > cognitive_threshold:
            severity_score += 1
        
        # Deep nesting is moderately severe
        if "deep_nesting" in issues:
            severity_score += 2
        
        # Too many parameters is moderately severe
        if "too_many_parameters" in issues:
            severity_score += 2
        
        # Long function is less severe
        if "long_function" in issues:
            severity_score += 1
        
        # Determine priority based on severity score
        if severity_score >= 5:
            return "high"
        elif severity_score >= 2:
            return "medium"
        else:
            return "low"
    
    def _estimate_impact(
        self,
        function: FunctionComplexity,
        issues: List[str],
    ) -> str:
        """Estimate the impact of refactoring on complexity reduction.
        
        Args:
            function: The FunctionComplexity object
            issues: List of identified complexity issues
        
        Returns:
            Impact description string
        
        Validates: Requirements 4.3
        """
        # Calculate potential complexity reduction
        cyclomatic_threshold = self.threshold_manager.get_threshold(
            "cyclomatic",
            language=function.language,
        )
        cognitive_threshold = self.threshold_manager.get_threshold(
            "cognitive",
            language=function.language,
        )
        
        cyclomatic_excess = max(0, function.cyclomatic_complexity - cyclomatic_threshold)
        cognitive_excess = max(0, function.cognitive_complexity - cognitive_threshold)
        
        # Estimate reduction percentage
        if cyclomatic_excess > cyclomatic_threshold or cognitive_excess > cognitive_threshold:
            reduction = "50-70%"
            impact = "High"
        elif cyclomatic_excess > cyclomatic_threshold * 0.5 or cognitive_excess > cognitive_threshold * 0.5:
            reduction = "30-50%"
            impact = "Medium"
        else:
            reduction = "10-30%"
            impact = "Low"
        
        return f"{impact} impact: Expected complexity reduction of {reduction} with suggested refactorings"
    
    def _generate_code_examples(
        self,
        function: FunctionComplexity,
        issues: List[str],
    ) -> Optional[str]:
        """Generate code examples for refactoring patterns.
        
        Args:
            function: The FunctionComplexity object
            issues: List of identified complexity issues
        
        Returns:
            Code example string or None if no specific examples apply
        
        Validates: Requirements 4.3
        """
        # For now, return None - code examples could be added in future iterations
        # This would require analyzing the actual source code, not just metrics
        return None
