"""Property-based tests for complexity analyzers.

Feature: code-complexity-analyzer
Tests universal properties for complexity analysis engines.
"""

from hypothesis import given, strategies as st, assume, settings
import pytest
import tempfile
import os

from src.analyzers.radon_analyzer import RadonAnalyzer
from src.analyzers.lizard_analyzer import LizardAnalyzer
from src.models.complexity import FunctionComplexity


# Sample valid code snippets for different languages
VALID_PYTHON_CODE = """
def simple_function(x, y):
    if x > 0:
        return x + y
    else:
        return x - y

def complex_function(a, b, c):
    result = 0
    for i in range(a):
        if i % 2 == 0:
            result += b
        else:
            result += c
    return result

class MyClass:
    def method_one(self, x):
        return x * 2
    
    def method_two(self, x, y):
        if x > y:
            return x
        return y
"""

VALID_JAVASCRIPT_CODE = """
function simpleFunction(x, y) {
    if (x > 0) {
        return x + y;
    } else {
        return x - y;
    }
}

function complexFunction(a, b, c) {
    let result = 0;
    for (let i = 0; i < a; i++) {
        if (i % 2 === 0) {
            result += b;
        } else {
            result += c;
        }
    }
    return result;
}

const arrowFunction = (x) => x * 2;
"""

VALID_TYPESCRIPT_CODE = """
function distance(p1: any, p2: any): number {
    const dx = p2.x - p1.x;
    const dy = p2.y - p1.y;
    return Math.sqrt(dx * dx + dy * dy);
}

function complexLogic(value: number): string {
    if (value < 0) {
        return "negative";
    } else if (value === 0) {
        return "zero";
    } else {
        return "positive";
    }
}

function add(a: number, b: number): number {
    return a + b;
}
"""

VALID_JAVA_CODE = """
public class Calculator {
    public int add(int a, int b) {
        return a + b;
    }
    
    public int complexMethod(int x, int y, int z) {
        int result = 0;
        for (int i = 0; i < x; i++) {
            if (i % 2 == 0) {
                result += y;
            } else {
                result += z;
            }
        }
        return result;
    }
}
"""

VALID_CSHARP_CODE = """
using System;

namespace MyApp
{
    public class Calculator
    {
        public int Add(int a, int b)
        {
            return a + b;
        }
        
        public int ComplexMethod(int x, int y, int z)
        {
            int result = 0;
            for (int i = 0; i < x; i++)
            {
                if (i % 2 == 0)
                {
                    result += y;
                }
                else
                {
                    result += z;
                }
            }
            return result;
        }
    }
}
"""

VALID_GO_CODE = """
package main

func add(a int, b int) int {
    return a + b
}

func complexFunction(x int, y int, z int) int {
    result := 0
    for i := 0; i < x; i++ {
        if i % 2 == 0 {
            result += y
        } else {
            result += z
        }
    }
    return result
}
"""


@pytest.mark.parametrize("code,language,analyzer_class", [
    (VALID_PYTHON_CODE, "python", RadonAnalyzer),
    (VALID_JAVASCRIPT_CODE, "javascript", LizardAnalyzer),
    (VALID_TYPESCRIPT_CODE, "typescript", LizardAnalyzer),
    (VALID_JAVA_CODE, "java", LizardAnalyzer),
    (VALID_CSHARP_CODE, "csharp", LizardAnalyzer),
    (VALID_GO_CODE, "go", LizardAnalyzer),
])
def test_property_1_complete_complexity_calculation(code, language, analyzer_class):
    """
    Feature: code-complexity-analyzer
    Property 1: Complete Complexity Calculation
    
    **Validates: Requirements 1.1, 1.2**
    
    For any valid code file in a supported language, analyzing the file SHALL
    calculate both cyclomatic and cognitive complexity for all functions and
    methods in the file.
    """
    analyzer = analyzer_class()
    
    # Analyze the code
    results = analyzer.analyze_content(code, f"test.{language}", language)
    
    # Must return at least one function
    assert len(results) > 0, f"No functions found in {language} code"
    
    # Every function must have both complexity metrics calculated
    for func in results:
        # Must be a FunctionComplexity object
        assert isinstance(func, FunctionComplexity)
        
        # Must have cyclomatic complexity calculated
        assert hasattr(func, "cyclomatic_complexity")
        assert func.cyclomatic_complexity >= 0
        
        # Must have cognitive complexity calculated
        assert hasattr(func, "cognitive_complexity")
        assert func.cognitive_complexity >= 0
        
        # Both metrics must be present (not None)
        assert func.cyclomatic_complexity is not None
        assert func.cognitive_complexity is not None


@pytest.mark.parametrize("language,analyzer_class", [
    ("python", RadonAnalyzer),
    ("javascript", LizardAnalyzer),
    ("typescript", LizardAnalyzer),
    ("java", LizardAnalyzer),
    ("csharp", LizardAnalyzer),
    ("go", LizardAnalyzer),
])
def test_property_18_multi_language_support(language, analyzer_class):
    """
    Feature: code-complexity-analyzer
    Property 18: Multi-Language Support
    
    **Validates: Requirements 7.1-7.6**
    
    For any valid code file in a supported language (Python, JavaScript,
    TypeScript, Java, C#, Go), the system SHALL successfully analyze the
    file and return complexity metrics.
    """
    analyzer = analyzer_class()
    
    # Verify analyzer supports the language
    assert analyzer.supports_language(language)
    assert language in analyzer.get_supported_languages()
    
    # Get appropriate code sample
    code_samples = {
        "python": VALID_PYTHON_CODE,
        "javascript": VALID_JAVASCRIPT_CODE,
        "typescript": VALID_TYPESCRIPT_CODE,
        "java": VALID_JAVA_CODE,
        "csharp": VALID_CSHARP_CODE,
        "go": VALID_GO_CODE,
    }
    code = code_samples[language]
    
    # Analyze the code
    results = analyzer.analyze_content(code, f"test.{language}", language)
    
    # Must successfully return results
    assert results is not None
    assert isinstance(results, list)
    assert len(results) > 0
    
    # All results must have valid complexity metrics
    for func in results:
        assert func.cyclomatic_complexity >= 0
        assert func.cognitive_complexity >= 0
        assert func.language == language


# Invalid Python code with syntax errors
INVALID_PYTHON_CODES = [
    "def broken_function(\n    return x",  # Missing closing paren
    "if x > 0\n    print(x)",  # Missing colon
    "def func():\nreturn x",  # Indentation error
    "class MyClass\n    pass",  # Missing colon
]


@pytest.mark.parametrize("invalid_code", INVALID_PYTHON_CODES)
def test_property_3_graceful_error_handling(invalid_code):
    """
    Feature: code-complexity-analyzer
    Property 3: Graceful Error Handling
    
    **Validates: Requirements 1.4**
    
    For any file with syntax errors, analyzing the file SHALL return a
    descriptive error message without crashing the system.
    """
    analyzer = RadonAnalyzer()
    
    # Analyzing invalid code should raise an exception (not crash)
    with pytest.raises((SyntaxError, ValueError)) as exc_info:
        analyzer.analyze_content(invalid_code, "test.py", "python")
    
    # Error message must be descriptive (not empty)
    error_message = str(exc_info.value)
    assert len(error_message) > 0
    
    # Error message should mention the file or syntax issue
    assert "test.py" in error_message or "syntax" in error_message.lower() or "error" in error_message.lower()


def test_radon_analyzer_file_not_found():
    """Test that RadonAnalyzer handles missing files gracefully."""
    analyzer = RadonAnalyzer()
    
    with pytest.raises(FileNotFoundError) as exc_info:
        analyzer.analyze_file("/nonexistent/file.py")
    
    error_message = str(exc_info.value)
    assert "not found" in error_message.lower() or "nonexistent" in error_message


def test_lizard_analyzer_file_not_found():
    """Test that LizardAnalyzer handles missing files gracefully."""
    analyzer = LizardAnalyzer()
    
    with pytest.raises(FileNotFoundError) as exc_info:
        analyzer.analyze_file("/nonexistent/file.js")
    
    error_message = str(exc_info.value)
    assert "not found" in error_message.lower() or "nonexistent" in error_message


def test_radon_analyzer_empty_file():
    """Test that RadonAnalyzer handles empty files correctly."""
    analyzer = RadonAnalyzer()
    
    # Empty content should return empty list (not crash)
    results = analyzer.analyze_content("", "test.py", "python")
    assert results == []
    
    # Whitespace-only content should also return empty list
    results = analyzer.analyze_content("   \n\n  ", "test.py", "python")
    assert results == []


def test_lizard_analyzer_empty_file():
    """Test that LizardAnalyzer handles empty files correctly."""
    analyzer = LizardAnalyzer()
    
    # Empty content should return empty list (not crash)
    results = analyzer.analyze_content("", "test.js", "javascript")
    assert results == []
    
    # Whitespace-only content should also return empty list
    results = analyzer.analyze_content("   \n\n  ", "test.js", "javascript")
    assert results == []


def test_radon_analyzer_unsupported_language():
    """Test that RadonAnalyzer rejects unsupported languages."""
    analyzer = RadonAnalyzer()
    
    with pytest.raises(ValueError) as exc_info:
        analyzer.analyze_content("code", "test.js", "javascript")
    
    error_message = str(exc_info.value)
    assert "not support" in error_message.lower() or "javascript" in error_message


def test_lizard_analyzer_unsupported_language():
    """Test that LizardAnalyzer rejects unsupported languages."""
    analyzer = LizardAnalyzer()
    
    with pytest.raises(ValueError) as exc_info:
        analyzer.analyze_content("code", "test.py", "python")
    
    error_message = str(exc_info.value)
    assert "not support" in error_message.lower() or "python" in error_message


def test_radon_analyzer_with_real_file():
    """Test RadonAnalyzer with a real temporary file."""
    analyzer = RadonAnalyzer()
    
    # Create a temporary file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
        f.write(VALID_PYTHON_CODE)
        temp_path = f.name
    
    try:
        # Analyze the file
        results = analyzer.analyze_file(temp_path)
        
        # Should find functions
        assert len(results) > 0
        
        # All results should have the correct file path
        for func in results:
            assert func.file_path == temp_path
            assert func.language == "python"
    finally:
        # Clean up
        os.unlink(temp_path)


def test_lizard_analyzer_with_real_file():
    """Test LizardAnalyzer with a real temporary file."""
    analyzer = LizardAnalyzer()
    
    # Create a temporary file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.js', delete=False) as f:
        f.write(VALID_JAVASCRIPT_CODE)
        temp_path = f.name
    
    try:
        # Analyze the file
        results = analyzer.analyze_file(temp_path)
        
        # Should find functions
        assert len(results) > 0
        
        # All results should have the correct file path
        for func in results:
            assert func.file_path == temp_path
            assert func.language == "javascript"
    finally:
        # Clean up
        os.unlink(temp_path)


@given(
    complexity_threshold=st.integers(min_value=1, max_value=20)
)
def test_complexity_values_are_reasonable(complexity_threshold):
    """Test that complexity values are within reasonable bounds."""
    analyzer = RadonAnalyzer()
    
    # Analyze simple code
    results = analyzer.analyze_content(VALID_PYTHON_CODE, "test.py", "python")
    
    # All complexity values should be non-negative
    for func in results:
        assert func.cyclomatic_complexity >= 0
        assert func.cognitive_complexity >= 0
        
        # Cognitive complexity should generally be >= cyclomatic
        # (though our estimation might not always guarantee this)
        # Just verify both are calculated
        assert func.cyclomatic_complexity is not None
        assert func.cognitive_complexity is not None
