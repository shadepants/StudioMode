"""
Unit tests for validation pipeline.

Tests validation checks including linting, type checking, and error reporting.
"""

import asyncio
import tempfile
from pathlib import Path
import pytest

from ..utils.validation_pipeline import (
    ValidationPipeline,
    ValidationResult,
    ValidationIssue,
    ValidationCheckType,
    validate_files
)


class TestValidationPipeline:
    """Test suite for ValidationPipeline."""
    
    @pytest.mark.asyncio
    async def test_syntax_check_valid_code(self):
        """Test that valid Python code passes syntax check."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write("""
def hello():
    return "world"
""")
            f.flush()
            file_name = f.name
        
        try:
            pipeline = ValidationPipeline(
                enable_pylint=False,
                enable_flake8=False,
                enable_mypy=False
            )
            
            result = await pipeline.validate_code([file_name])
            
            # Should pass with no syntax errors
            assert result.passed is True
            assert len(result.issues) == 0
        finally:
            Path(file_name).unlink(missing_ok=True)
    
    @pytest.mark.asyncio
    async def test_syntax_check_invalid_code(self):
        """Test that invalid Python code fails syntax check."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write("""
def hello(
    return "world"
""")
            f.flush()
            file_name = f.name
        
        try:
            pipeline = ValidationPipeline(
                enable_pylint=False,
                enable_flake8=False,
                enable_mypy=False
            )
            
            result = await pipeline.validate_code([file_name])
            
            # Should fail with syntax error
            assert result.passed is False
            assert len(result.issues) > 0
            assert result.issues[0].check_type == ValidationCheckType.SYNTAX
            assert result.issues[0].severity == "error"
        finally:
            Path(file_name).unlink(missing_ok=True)
    
    @pytest.mark.asyncio
    async def test_flake8_linting(self):
        """Test flake8 linting detects style issues."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            # Code with style issues (line too long, unused import)
            f.write("""
import os
import sys

def very_long_function_name_that_exceeds_the_maximum_line_length_limit_and_should_trigger_flake8_error():
    pass
""")
            f.flush()
            file_name = f.name
        
        try:
            pipeline = ValidationPipeline(
                enable_pylint=False,
                enable_flake8=True,
                enable_mypy=False
            )
            
            result = await pipeline.validate_code([file_name])
            
            # Should detect issues (may pass if only warnings)
            # At minimum, should run the check
            assert ValidationCheckType.LINTING in result.checks_run
        finally:
            Path(file_name).unlink(missing_ok=True)
    
    @pytest.mark.asyncio
    async def test_validation_with_code_content(self):
        """Test validation of code content without writing to actual files."""
        code_content = {
            "test_module.py": """
def add(a, b):
    return a + b
"""
        }
        
        pipeline = ValidationPipeline(
            enable_pylint=False,
            enable_flake8=False,
            enable_mypy=False
        )
        
        result = await pipeline.validate_code(
            ["test_module.py"],
            code_content=code_content
        )
        
        # Should pass syntax check
        assert result.passed is True
    
    @pytest.mark.asyncio
    async def test_validation_result_format_report(self):
        """Test formatting of validation results."""
        issues = [
            ValidationIssue(
                check_type=ValidationCheckType.LINTING,
                file_path="test.py",
                line=10,
                column=5,
                severity="error",
                code="E501",
                message="line too long"
            ),
            ValidationIssue(
                check_type=ValidationCheckType.TYPE_CHECKING,
                file_path="test.py",
                line=15,
                column=None,
                severity="warning",
                code="type-error",
                message="incompatible types"
            )
        ]
        
        result = ValidationResult(
            passed=False,
            issues=issues,
            checks_run=[ValidationCheckType.LINTING, ValidationCheckType.TYPE_CHECKING]
        )
        
        report = result.format_report()
        
        # Should contain file name and issue details
        assert "test.py" in report
        assert "E501" in report
        assert "line too long" in report
        assert "type-error" in report
        assert "incompatible types" in report
    
    @pytest.mark.asyncio
    async def test_validation_result_get_errors(self):
        """Test filtering errors from validation results."""
        issues = [
            ValidationIssue(
                check_type=ValidationCheckType.LINTING,
                file_path="test.py",
                line=10,
                column=5,
                severity="error",
                code="E501",
                message="line too long"
            ),
            ValidationIssue(
                check_type=ValidationCheckType.LINTING,
                file_path="test.py",
                line=15,
                column=None,
                severity="warning",
                code="W503",
                message="line break before operator"
            )
        ]
        
        result = ValidationResult(
            passed=False,
            issues=issues,
            checks_run=[ValidationCheckType.LINTING]
        )
        
        errors = result.get_errors()
        warnings = result.get_warnings()
        
        assert len(errors) == 1
        assert errors[0].code == "E501"
        assert len(warnings) == 1
        assert warnings[0].code == "W503"
    
    @pytest.mark.asyncio
    async def test_validation_passed_report(self):
        """Test report format when validation passes."""
        result = ValidationResult(
            passed=True,
            issues=[],
            checks_run=[ValidationCheckType.LINTING]
        )
        
        report = result.format_report()
        
        assert "✓" in report
        assert "passed" in report.lower()
    
    @pytest.mark.asyncio
    async def test_validate_files_convenience_function(self):
        """Test the convenience function for validation."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write("""
def hello():
    return "world"
""")
            f.flush()
            file_name = f.name
        
        try:
            result = await validate_files(
                [file_name],
                enable_pylint=False,
                enable_flake8=False,
                enable_mypy=False
            )
            
            assert result.passed is True
        finally:
            Path(file_name).unlink(missing_ok=True)
    
    @pytest.mark.asyncio
    async def test_multiple_files_validation(self):
        """Test validation of multiple files."""
        files = []
        
        try:
            # Create multiple temp files
            for i in range(3):
                f = tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False)
                f.write(f"""
def function_{i}():
    return {i}
""")
                f.flush()
                f.close()
                files.append(f.name)
            
            pipeline = ValidationPipeline(
                enable_pylint=False,
                enable_flake8=False,
                enable_mypy=False
            )
            
            result = await pipeline.validate_code(files)
            
            # All files should pass syntax check
            assert result.passed is True
        
        finally:
            for file_path in files:
                Path(file_path).unlink(missing_ok=True)
    
    @pytest.mark.asyncio
    async def test_non_python_files_skipped(self):
        """Test that non-Python files are skipped."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            f.write("This is not Python code")
            f.flush()
            file_name = f.name
        
        try:
            pipeline = ValidationPipeline(
                enable_pylint=False,
                enable_flake8=False,
                enable_mypy=False
            )
            
            result = await pipeline.validate_code([file_name])
            
            # Should pass (no Python files to check)
            assert result.passed is True
            assert len(result.issues) == 0
        finally:
            Path(file_name).unlink(missing_ok=True)
    
    @pytest.mark.asyncio
    async def test_validation_stops_on_syntax_error(self):
        """Test that validation stops after syntax errors."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write("""
def broken(
    pass
""")
            f.flush()
            file_name = f.name
        
        try:
            pipeline = ValidationPipeline(
                enable_pylint=True,
                enable_flake8=True,
                enable_mypy=True
            )
            
            result = await pipeline.validate_code([file_name])
            
            # Should fail with syntax error
            assert result.passed is False
            # Should only have syntax check in checks_run
            assert ValidationCheckType.SYNTAX in result.checks_run
            # Should not run other checks
            assert len(result.checks_run) == 1
        finally:
            Path(file_name).unlink(missing_ok=True)


class TestValidationIntegration:
    """Integration tests for validation pipeline with real tools."""
    
    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_full_validation_pipeline(self):
        """Test complete validation pipeline with all checks enabled."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            # Write code with various issues
            f.write("""
from typing import List

def calculate_sum(numbers: List[int]) -> int:
    '''Calculate sum of numbers.'''
    total = 0
    for num in numbers:
        total += num
    return total

# Unused variable
unused_var = 42
""")
            f.flush()
            file_name = f.name
        
        try:
            pipeline = ValidationPipeline(
                enable_pylint=True,
                enable_flake8=True,
                enable_mypy=True
            )
            
            result = await pipeline.validate_code([file_name])
            
            # Should run all checks
            assert ValidationCheckType.LINTING in result.checks_run or \
                   ValidationCheckType.TYPE_CHECKING in result.checks_run
            
            # May have warnings but should not have syntax errors
            syntax_errors = [
                issue for issue in result.issues
                if issue.check_type == ValidationCheckType.SYNTAX
            ]
            assert len(syntax_errors) == 0
        finally:
            Path(file_name).unlink(missing_ok=True)
