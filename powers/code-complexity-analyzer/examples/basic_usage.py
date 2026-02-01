"""
Basic usage examples for Code Complexity Analyzer.

This file demonstrates common usage patterns for the complexity analyzer.
"""

from pathlib import Path
from complexity_analyzer.src.core.file_analyzer import FileAnalyzer
from complexity_analyzer.src.core.directory_analyzer import DirectoryAnalyzer
from complexity_analyzer.src.core.threshold_manager import ThresholdManager
from complexity_analyzer.src.core.report_generator import ReportGenerator
from complexity_analyzer.src.core.refactoring_engine import RefactoringEngine
from complexity_analyzer.src.trends.trend_storage import TrendStorage
from complexity_analyzer.src.trends.trend_analyzer import TrendAnalyzer
from complexity_analyzer.src.config.config_manager import ConfigManager


def example_1_analyze_single_file():
    """Example 1: Analyze a single file."""
    print("=" * 60)
    print("Example 1: Analyze a single file")
    print("=" * 60)
    
    # Create analyzer
    analyzer = FileAnalyzer()
    
    # Analyze a file
    file_path = "example_code.py"
    results = analyzer.analyze_file(file_path)
    
    # Print results
    print(f"\nAnalyzed: {file_path}")
    print(f"Functions found: {len(results)}")
    
    for func in results:
        print(f"\n  Function: {func.name}")
        print(f"    Line: {func.line_number}")
        print(f"    Cyclomatic complexity: {func.cyclomatic_complexity}")
        print(f"    Cognitive complexity: {func.cognitive_complexity}")
        if func.exceeds_threshold:
            print(f"    ⚠️  Violations: {', '.join(func.threshold_violations)}")


def example_2_analyze_directory():
    """Example 2: Analyze an entire directory."""
    print("\n" + "=" * 60)
    print("Example 2: Analyze an entire directory")
    print("=" * 60)
    
    # Create analyzer
    analyzer = DirectoryAnalyzer()
    
    # Analyze directory
    results = analyzer.analyze_directory(
        "src/",
        recursive=True,
        exclude_patterns=["**/test_*.py", "**/__pycache__/**"]
    )
    
    # Print summary
    print(f"\nDirectory: src/")
    print(f"Files analyzed: {results.files_analyzed}")
    print(f"Functions analyzed: {results.functions_analyzed}")
    print(f"Average cyclomatic complexity: {results.average_cyclomatic:.2f}")
    print(f"Average cognitive complexity: {results.average_cognitive:.2f}")
    print(f"Max cyclomatic complexity: {results.max_cyclomatic}")
    print(f"Max cognitive complexity: {results.max_cognitive}")
    print(f"Violations: {len(results.violations)}")
    
    if results.violations:
        print("\nTop 5 most complex functions:")
        sorted_violations = sorted(
            results.violations,
            key=lambda f: f.cyclomatic_complexity,
            reverse=True
        )[:5]
        
        for func in sorted_violations:
            print(f"  {func.file_path}:{func.line_number} - {func.name}")
            print(f"    Cyclomatic: {func.cyclomatic_complexity}, Cognitive: {func.cognitive_complexity}")


def example_3_custom_thresholds():
    """Example 3: Use custom thresholds."""
    print("\n" + "=" * 60)
    print("Example 3: Use custom thresholds")
    print("=" * 60)
    
    # Create threshold manager with custom values
    threshold_manager = ThresholdManager()
    threshold_manager.set_threshold("cyclomatic", 8)
    threshold_manager.set_threshold("cognitive", 12)
    
    # Create analyzer with custom thresholds
    analyzer = FileAnalyzer(threshold_manager=threshold_manager)
    
    # Analyze file
    results = analyzer.analyze_file("example_code.py")
    
    print(f"\nUsing custom thresholds:")
    print(f"  Cyclomatic: {threshold_manager.get_threshold('cyclomatic')}")
    print(f"  Cognitive: {threshold_manager.get_threshold('cognitive')}")
    print(f"\nViolations found: {sum(1 for f in results if f.exceeds_threshold)}")


def example_4_generate_report():
    """Example 4: Generate HTML report."""
    print("\n" + "=" * 60)
    print("Example 4: Generate HTML report")
    print("=" * 60)
    
    # Analyze directory
    analyzer = DirectoryAnalyzer()
    results = analyzer.analyze_directory("src/", recursive=True)
    
    # Generate refactoring suggestions
    refactoring_engine = RefactoringEngine()
    suggestions = []
    for func in results.violations:
        suggestion = refactoring_engine.generate_suggestions(func)
        if suggestion:
            suggestions.append(suggestion.to_dict())
    
    # Generate HTML report
    report_generator = ReportGenerator()
    html_report = report_generator.generate_html(results, suggestions)
    
    # Save to file
    output_file = "complexity_report.html"
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(html_report)
    
    print(f"\nHTML report generated: {output_file}")
    print(f"Open in browser to view detailed analysis")


def example_5_track_trends():
    """Example 5: Track complexity trends over time."""
    print("\n" + "=" * 60)
    print("Example 5: Track complexity trends")
    print("=" * 60)
    
    # Create trend storage and analyzer
    storage = TrendStorage()
    trend_analyzer = TrendAnalyzer(storage)
    
    # Analyze file and store results
    file_analyzer = FileAnalyzer()
    file_path = "example_code.py"
    results = file_analyzer.analyze_file(file_path)
    
    # Store in trend database
    storage.store_analysis(file_path, results)
    
    # Analyze trends for the file
    trend = trend_analyzer.analyze_trend(file_path, days=30)
    
    print(f"\nTrend analysis for: {file_path}")
    print(f"Time period: {trend.time_period_days} days")
    print(f"Data points: {len(trend.data_points)}")
    print(f"Trend direction: {trend.trend_direction}")
    print(f"Change rate: {trend.change_rate:.2%} per day")
    print(f"Current complexity: {trend.current_complexity}")
    print(f"Historical average: {trend.historical_average:.2f}")


def example_6_use_configuration():
    """Example 6: Load configuration from file."""
    print("\n" + "=" * 60)
    print("Example 6: Use configuration file")
    print("=" * 60)
    
    # Load configuration
    config = ConfigManager()
    
    if config.has_errors():
        print("Configuration errors:")
        for error in config.get_errors():
            print(f"  - {error}")
    else:
        print("Configuration loaded successfully")
    
    # Get configuration values
    print(f"\nThresholds:")
    print(f"  Cyclomatic: {config.get_threshold('cyclomatic')}")
    print(f"  Cognitive: {config.get_threshold('cognitive')}")
    
    print(f"\nExclude patterns:")
    for pattern in config.get_exclude_patterns():
        print(f"  - {pattern}")
    
    print(f"\nCI/CD mode: {'enabled' if config.is_ci_mode_enabled() else 'disabled'}")
    print(f"Parallel processing: {'enabled' if config.is_parallel_processing_enabled() else 'disabled'}")
    print(f"Caching: {'enabled' if config.is_caching_enabled() else 'disabled'}")


def example_7_refactoring_suggestions():
    """Example 7: Get refactoring suggestions."""
    print("\n" + "=" * 60)
    print("Example 7: Get refactoring suggestions")
    print("=" * 60)
    
    # Analyze file
    analyzer = FileAnalyzer()
    results = analyzer.analyze_file("example_code.py")
    
    # Get refactoring suggestions for complex functions
    refactoring_engine = RefactoringEngine()
    
    for func in results:
        if func.exceeds_threshold:
            suggestion = refactoring_engine.generate_suggestions(func)
            if suggestion:
                print(f"\nFunction: {func.name}")
                print(f"  Priority: {suggestion.priority}")
                print(f"  Issues:")
                for issue in suggestion.complexity_issues:
                    print(f"    - {issue}")
                print(f"  Suggestions:")
                for sug in suggestion.suggestions:
                    print(f"    - {sug}")


def main():
    """Run all examples."""
    print("\n" + "=" * 60)
    print("Code Complexity Analyzer - Usage Examples")
    print("=" * 60)
    
    try:
        example_1_analyze_single_file()
        example_2_analyze_directory()
        example_3_custom_thresholds()
        example_4_generate_report()
        example_5_track_trends()
        example_6_use_configuration()
        example_7_refactoring_suggestions()
        
        print("\n" + "=" * 60)
        print("All examples completed successfully!")
        print("=" * 60)
    
    except Exception as e:
        print(f"\nError running examples: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
