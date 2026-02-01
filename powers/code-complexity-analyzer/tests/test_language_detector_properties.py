"""Property-based tests for language detection.

Feature: code-complexity-analyzer
Tests universal properties for language detection system.
"""

from hypothesis import given, strategies as st, assume, settings, HealthCheck
import pytest

from src.core.language_detector import LanguageDetector


# Strategy for generating valid file extensions
@st.composite
def valid_file_extension_strategy(draw):
    """Generate valid file extensions with their expected languages."""
    extension_map = {
        ".py": "python",
        ".js": "javascript",
        ".jsx": "javascript",
        ".ts": "typescript",
        ".tsx": "typescript",
        ".java": "java",
        ".cs": "csharp",
        ".go": "go",
    }
    extension = draw(st.sampled_from(list(extension_map.keys())))
    return extension, extension_map[extension]


# Strategy for generating file paths with extensions
@st.composite
def file_path_with_extension_strategy(draw):
    """Generate file paths with valid extensions."""
    extension, language = draw(valid_file_extension_strategy())
    # Generate a reasonable file path
    path_parts = draw(st.lists(
        st.text(alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd")), min_size=1, max_size=20),
        min_size=1,
        max_size=5
    ))
    filename = draw(st.text(alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd")), min_size=1, max_size=20))
    file_path = "/".join(path_parts) + "/" + filename + extension
    return file_path, language


@given(file_data=file_path_with_extension_strategy())
def test_property_20_language_auto_detection(file_data):
    """
    Feature: code-complexity-analyzer
    Property 20: Language Auto-Detection
    
    **Validates: Requirements 7.8**
    
    For any file with a recognized extension, when no language is explicitly provided,
    the system SHALL correctly auto-detect the language from the file extension.
    """
    file_path, expected_language = file_data
    
    # Detect language from file path (no content provided)
    detected_language = LanguageDetector.detect(file_path)
    
    # The detected language must match the expected language for the extension
    assert detected_language == expected_language
    
    # The detected language must be in the list of supported languages
    assert detected_language in LanguageDetector.get_supported_languages()


@given(
    extension=st.sampled_from([".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".cs", ".go"]),
    filename=st.text(
        alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd"), whitelist_characters="_-"),
        min_size=1,
        max_size=50
    ).filter(lambda x: "." not in x and "/" not in x and "\\" not in x),
)
def test_extension_detection_consistency(extension, filename):
    """Test that extension detection is consistent regardless of filename."""
    file_path = f"{filename}{extension}"
    
    # Detect language
    language = LanguageDetector.detect_from_extension(file_path)
    
    # Language must be detected
    assert language is not None
    
    # Language must be supported
    assert language in LanguageDetector.get_supported_languages()
    
    # Same extension should always give same language
    language2 = LanguageDetector.detect_from_extension(f"different_{filename}{extension}")
    assert language == language2


@given(
    extension=st.sampled_from([".py", ".js", ".ts", ".java", ".cs", ".go"]),
)
def test_case_insensitive_extension_detection(extension):
    """Test that extension detection is case-insensitive."""
    # Create variations of the extension with different cases
    lower_ext = extension.lower()
    upper_ext = extension.upper()
    mixed_ext = extension[0].upper() + extension[1:].lower() if len(extension) > 1 else extension.upper()
    
    # All variations should detect the same language
    lang_lower = LanguageDetector.detect_from_extension(f"test{lower_ext}")
    lang_upper = LanguageDetector.detect_from_extension(f"test{upper_ext}")
    lang_mixed = LanguageDetector.detect_from_extension(f"test{mixed_ext}")
    
    # All should be the same
    assert lang_lower == lang_upper == lang_mixed
    assert lang_lower is not None


@given(
    language=st.sampled_from(["python", "javascript", "typescript", "java", "csharp", "go"]),
)
def test_supported_language_validation(language):
    """Test that all supported languages pass validation."""
    # Should not raise an error
    validated = LanguageDetector.validate_language(language)
    
    # Should return normalized (lowercase) version
    assert validated == language.lower()
    
    # Should be in supported list
    assert validated in LanguageDetector.get_supported_languages()


@given(
    content=st.text(min_size=10, max_size=500),
)
def test_content_detection_returns_valid_or_none(content):
    """Test that content-based detection returns valid language or None."""
    detected = LanguageDetector.detect_from_content(content)
    
    # If a language is detected, it must be supported
    if detected is not None:
        assert detected in LanguageDetector.get_supported_languages()


@given(
    path_parts=st.lists(st.text(min_size=1, max_size=20), min_size=1, max_size=5),
    extension=st.sampled_from([".py", ".js", ".ts", ".java", ".cs", ".go"]),
)
def test_detection_with_complex_paths(path_parts, extension):
    """Test that detection works with complex file paths."""
    # Create a complex path
    file_path = "/".join(path_parts) + "/file" + extension
    
    # Should detect language correctly
    language = LanguageDetector.detect(file_path)
    
    assert language is not None
    assert language in LanguageDetector.get_supported_languages()


def test_get_supported_languages_consistency():
    """Test that get_supported_languages returns consistent results."""
    # Call multiple times
    langs1 = LanguageDetector.get_supported_languages()
    langs2 = LanguageDetector.get_supported_languages()
    langs3 = LanguageDetector.get_supported_languages()
    
    # Should always return the same list
    assert langs1 == langs2 == langs3
    
    # Should be sorted
    assert langs1 == sorted(langs1)
    
    # Should contain expected languages
    expected = {"csharp", "go", "java", "javascript", "python", "typescript"}
    assert set(langs1) == expected


@given(
    language=st.sampled_from(["python", "javascript", "typescript", "java", "csharp", "go"]),
)
def test_is_supported_consistency(language):
    """Test that is_supported is consistent with get_supported_languages."""
    supported_list = LanguageDetector.get_supported_languages()
    
    # is_supported should return True for all languages in the list
    assert LanguageDetector.is_supported(language) == (language in supported_list)


# Sample code snippets for content-based detection
PYTHON_CODE = """
import os
from pathlib import Path

def hello_world():
    print("Hello, World!")

class MyClass:
    pass
"""

JAVASCRIPT_CODE = """
const express = require('express');
let count = 0;

function greet(name) {
    return `Hello, ${name}!`;
}
"""

TYPESCRIPT_CODE = """
interface User {
    name: string;
    age: number;
}

type ID = string | number;

const user: User = { name: "Alice", age: 30 };
"""

JAVA_CODE = """
package com.example;

import java.util.List;

public class HelloWorld {
    public static void main(String[] args) {
        System.out.println("Hello, World!");
    }
}
"""

CSHARP_CODE = """
using System;
using System.Collections.Generic;

namespace MyApp
{
    public class Program
    {
        public static void Main(string[] args)
        {
            Console.WriteLine("Hello, World!");
        }
    }
}
"""

GO_CODE = """
package main

import (
    "fmt"
)

func main() {
    fmt.Println("Hello, World!")
}
"""


@pytest.mark.parametrize("code,expected_lang", [
    (PYTHON_CODE, "python"),
    (JAVASCRIPT_CODE, "javascript"),
    (TYPESCRIPT_CODE, "typescript"),
    (JAVA_CODE, "java"),
    (CSHARP_CODE, "csharp"),
    (GO_CODE, "go"),
])
def test_content_based_detection_examples(code, expected_lang):
    """Test content-based detection with real code examples."""
    detected = LanguageDetector.detect_from_content(code)
    
    # Should detect the correct language
    assert detected == expected_lang


def test_empty_content_returns_none():
    """Test that empty content returns None."""
    assert LanguageDetector.detect_from_content("") is None
    assert LanguageDetector.detect_from_content("   ") is None
    assert LanguageDetector.detect_from_content("\n\n") is None


@given(
    unsupported_language=st.text(min_size=1, max_size=20).filter(
        lambda x: x.lower() not in ["python", "javascript", "typescript", "java", "csharp", "go"]
    )
)
def test_property_19_unsupported_language_error(unsupported_language):
    """
    Feature: code-complexity-analyzer
    Property 19: Unsupported Language Error
    
    **Validates: Requirements 7.7**
    
    For any unsupported language identifier, the system SHALL return an error
    message listing all supported languages.
    """
    # Attempting to validate an unsupported language should raise ValueError
    with pytest.raises(ValueError) as exc_info:
        LanguageDetector.validate_language(unsupported_language)
    
    # Error message must mention it's unsupported
    error_message = str(exc_info.value)
    assert "Unsupported language" in error_message or "unsupported" in error_message.lower()
    
    # Error message must list all supported languages
    supported_languages = LanguageDetector.get_supported_languages()
    for lang in supported_languages:
        assert lang in error_message


@settings(suppress_health_check=[HealthCheck.filter_too_much])
@given(
    unsupported_extension=st.text(min_size=2, max_size=10).filter(
        lambda x: x.startswith(".") and x not in [".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".cs", ".go"]
    )
)
def test_unsupported_extension_error(unsupported_extension):
    """Test that files with unsupported extensions raise appropriate errors."""
    file_path = f"test{unsupported_extension}"
    
    # Should raise ValueError when trying to detect
    with pytest.raises(ValueError) as exc_info:
        LanguageDetector.detect(file_path)
    
    # Error message should list supported languages
    error_message = str(exc_info.value)
    assert "Supported languages" in error_message or "supported" in error_message.lower()
    
    # Should mention all supported languages
    for lang in LanguageDetector.get_supported_languages():
        assert lang in error_message


@given(
    filename=st.text(min_size=1, max_size=50).filter(lambda x: "." not in x)
)
def test_file_without_extension_error(filename):
    """Test that files without extensions raise appropriate errors."""
    # File without extension should raise error
    with pytest.raises(ValueError) as exc_info:
        LanguageDetector.detect(filename)
    
    # Error should list supported languages
    error_message = str(exc_info.value)
    supported_languages = LanguageDetector.get_supported_languages()
    
    # At least some supported languages should be mentioned
    assert any(lang in error_message for lang in supported_languages)
