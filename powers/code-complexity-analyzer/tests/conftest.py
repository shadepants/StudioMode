"""Pytest configuration and shared fixtures."""

import pytest
import tempfile
import os
from pathlib import Path


@pytest.fixture
def temp_dir():
    """Create a temporary directory for test files."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def sample_python_file(temp_dir):
    """Create a sample Python file for testing."""
    file_path = temp_dir / "sample.py"
    content = '''
def simple_function(x):
    """A simple function."""
    return x + 1

def complex_function(a, b, c, d, e):
    """A complex function with high cyclomatic complexity."""
    if a > 0:
        if b > 0:
            if c > 0:
                if d > 0:
                    if e > 0:
                        return a + b + c + d + e
                    else:
                        return a + b + c + d
                else:
                    return a + b + c
            else:
                return a + b
        else:
            return a
    else:
        return 0
'''
    file_path.write_text(content)
    return file_path


@pytest.fixture
def sample_javascript_file(temp_dir):
    """Create a sample JavaScript file for testing."""
    file_path = temp_dir / "sample.js"
    content = '''
function simpleFunction(x) {
    return x + 1;
}

function complexFunction(a, b, c, d, e) {
    if (a > 0) {
        if (b > 0) {
            if (c > 0) {
                if (d > 0) {
                    if (e > 0) {
                        return a + b + c + d + e;
                    } else {
                        return a + b + c + d;
                    }
                } else {
                    return a + b + c;
                }
            } else {
                return a + b;
            }
        } else {
            return a;
        }
    } else {
        return 0;
    }
}
'''
    file_path.write_text(content)
    return file_path


@pytest.fixture
def sample_syntax_error_file(temp_dir):
    """Create a Python file with syntax errors."""
    file_path = temp_dir / "syntax_error.py"
    content = '''
def broken_function(
    # Missing closing parenthesis and body
'''
    file_path.write_text(content)
    return file_path
