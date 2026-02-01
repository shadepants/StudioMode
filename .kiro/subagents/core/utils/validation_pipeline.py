"""
Validation pipeline for code quality assurance.

This module provides validation checks for generated code including:
- Linting checks (pylint, flake8)
- Type checking (mypy)
- Validation failure reporting

Requirements: 6.1, 6.2, 6.5
"""

import asyncio
import logging
import subprocess
import tempfile
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import List, Optional, Dict, Any

logger = logging.getLogger(__name__)


class ValidationCheckType(str, Enum):
    """Types of validation checks."""
    LINTING = "linting"
    TYPE_CHECKING = "type_checking"
    SYNTAX = "syntax"


@dataclass
class ValidationIssue:
    """Represents a single validation issue."""
    check_type: ValidationCheckType
    file_path: str
    line: Optional[int]
    column: Optional[int]
    severity: str  # "error", "warning", "info"
    code: Optional[str]  # Error code (e.g., "E501", "type-error")
    message: str


@dataclass
class ValidationResult:
    """Result of validation checks."""
    passed: bool
    issues: List[ValidationIssue]
    checks_run: List[ValidationCheckType]
    
    def get_errors(self) -> List[ValidationIssue]:
        """Get only error-level issues."""
        return [issue for issue in self.issues if issue.severity == "error"]
    
    def get_warnings(self) -> List[ValidationIssue]:
        """Get only warning-level issues."""
        return [issue for issue in self.issues if issue.severity == "warning"]
    
    def format_report(self) -> str:
        """Format validation result as a human-readable report."""
        if self.passed:
            return "✓ All validation checks passed"
        
        report_lines = ["✗ Validation failed with the following issues:\n"]
        
        # Group issues by file
        issues_by_file: Dict[str, List[ValidationIssue]] = {}
        for issue in self.issues:
            if issue.file_path not in issues_by_file:
                issues_by_file[issue.file_path] = []
            issues_by_file[issue.file_path].append(issue)
        
        # Format each file's issues
        for file_path, file_issues in issues_by_file.items():
            report_lines.append(f"\n{file_path}:")
            for issue in file_issues:
                location = ""
                if issue.line is not None:
                    location = f":{issue.line}"
                    if issue.column is not None:
                        location += f":{issue.column}"
                
                code_str = f" [{issue.code}]" if issue.code else ""
                severity_symbol = "✗" if issue.severity == "error" else "⚠"
                
                report_lines.append(
                    f"  {severity_symbol} {issue.check_type.value}{location}{code_str}: {issue.message}"
                )
        
        return "\n".join(report_lines)


class ValidationPipeline:
    """
    Pipeline for running code quality validation checks.
    
    Supports:
    - Linting with pylint and flake8
    - Type checking with mypy
    - Syntax validation
    """
    
    def __init__(
        self,
        enable_pylint: bool = True,
        enable_flake8: bool = True,
        enable_mypy: bool = True,
        pylint_config: Optional[Path] = None,
        flake8_config: Optional[Path] = None,
        mypy_config: Optional[Path] = None
    ):
        """
        Initialize validation pipeline.
        
        Args:
            enable_pylint: Whether to run pylint checks
            enable_flake8: Whether to run flake8 checks
            enable_mypy: Whether to run mypy type checking
            pylint_config: Path to pylint configuration file
            flake8_config: Path to flake8 configuration file
            mypy_config: Path to mypy configuration file
        """
        self.enable_pylint = enable_pylint
        self.enable_flake8 = enable_flake8
        self.enable_mypy = enable_mypy
        self.pylint_config = pylint_config
        self.flake8_config = flake8_config
        self.mypy_config = mypy_config
    
    async def validate_code(
        self,
        file_paths: List[str],
        code_content: Optional[Dict[str, str]] = None
    ) -> ValidationResult:
        """
        Run validation checks on specified files.
        
        Args:
            file_paths: List of file paths to validate
            code_content: Optional dict mapping file paths to code content
                         (for validating code before writing to disk)
        
        Returns:
            ValidationResult with all issues found
        """
        all_issues: List[ValidationIssue] = []
        checks_run: List[ValidationCheckType] = []
        
        # If code_content provided, write to temp files
        temp_dir = None
        actual_paths = file_paths
        
        if code_content:
            temp_dir = tempfile.mkdtemp(prefix="validation_")
            actual_paths = []
            for file_path in file_paths:
                if file_path in code_content:
                    temp_path = Path(temp_dir) / Path(file_path).name
                    temp_path.write_text(code_content[file_path])
                    actual_paths.append(str(temp_path))
                else:
                    actual_paths.append(file_path)
        
        try:
            # Run syntax check first (fast fail)
            syntax_issues = await self._check_syntax(actual_paths)
            if syntax_issues:
                all_issues.extend(syntax_issues)
                checks_run.append(ValidationCheckType.SYNTAX)
                # Don't run other checks if syntax is invalid
                return ValidationResult(
                    passed=False,
                    issues=all_issues,
                    checks_run=checks_run
                )
            
            # Run linting and type checking in parallel
            tasks = []
            
            if self.enable_flake8:
                tasks.append(self._run_flake8(actual_paths))
                checks_run.append(ValidationCheckType.LINTING)
            
            if self.enable_pylint:
                tasks.append(self._run_pylint(actual_paths))
                checks_run.append(ValidationCheckType.LINTING)
            
            if self.enable_mypy:
                tasks.append(self._run_mypy(actual_paths))
                checks_run.append(ValidationCheckType.TYPE_CHECKING)
            
            if tasks:
                results = await asyncio.gather(*tasks, return_exceptions=True)
                for result in results:
                    if isinstance(result, Exception):
                        logger.error(f"Validation check failed: {result}")
                    elif isinstance(result, list):
                        all_issues.extend(result)
            
            # Determine if validation passed (no errors, warnings are OK)
            errors = [issue for issue in all_issues if issue.severity == "error"]
            passed = len(errors) == 0
            
            return ValidationResult(
                passed=passed,
                issues=all_issues,
                checks_run=checks_run
            )
        
        finally:
            # Clean up temp directory
            if temp_dir:
                import shutil
                shutil.rmtree(temp_dir, ignore_errors=True)
    
    async def _check_syntax(self, file_paths: List[str]) -> List[ValidationIssue]:
        """Check Python syntax by attempting to compile."""
        issues = []
        
        for file_path in file_paths:
            if not file_path.endswith('.py'):
                continue
            
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    code = f.read()
                compile(code, file_path, 'exec')
            except SyntaxError as e:
                issues.append(ValidationIssue(
                    check_type=ValidationCheckType.SYNTAX,
                    file_path=file_path,
                    line=e.lineno,
                    column=e.offset,
                    severity="error",
                    code="syntax-error",
                    message=e.msg
                ))
            except Exception as e:
                logger.error(f"Error checking syntax for {file_path}: {e}")
        
        return issues
    
    async def _run_flake8(self, file_paths: List[str]) -> List[ValidationIssue]:
        """Run flake8 linting checks."""
        issues = []
        
        # Filter to only Python files
        py_files = [f for f in file_paths if f.endswith('.py')]
        if not py_files:
            return issues
        
        try:
            cmd = ['flake8', '--format=%(path)s:%(row)d:%(col)d:%(code)s:%(text)s']
            
            if self.flake8_config:
                cmd.extend(['--config', str(self.flake8_config)])
            
            cmd.extend(py_files)
            
            result = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await result.communicate()
            
            if result.returncode != 0 and stdout:
                # Parse flake8 output
                for line in stdout.decode().strip().split('\n'):
                    if not line:
                        continue
                    
                    parts = line.split(':', 4)
                    if len(parts) >= 5:
                        file_path, line_num, col_num, code, message = parts
                        
                        # Determine severity (E/F = error, W = warning)
                        severity = "error" if code[0] in ('E', 'F') else "warning"
                        
                        issues.append(ValidationIssue(
                            check_type=ValidationCheckType.LINTING,
                            file_path=file_path.strip(),
                            line=int(line_num),
                            column=int(col_num),
                            severity=severity,
                            code=code.strip(),
                            message=message.strip()
                        ))
        
        except FileNotFoundError:
            logger.warning("flake8 not found, skipping flake8 checks")
        except Exception as e:
            logger.error(f"Error running flake8: {e}")
        
        return issues
    
    async def _run_pylint(self, file_paths: List[str]) -> List[ValidationIssue]:
        """Run pylint linting checks."""
        issues = []
        
        # Filter to only Python files
        py_files = [f for f in file_paths if f.endswith('.py')]
        if not py_files:
            return issues
        
        try:
            cmd = [
                'pylint',
                '--output-format=json',
                '--score=no'
            ]
            
            if self.pylint_config:
                cmd.extend(['--rcfile', str(self.pylint_config)])
            
            cmd.extend(py_files)
            
            result = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await result.communicate()
            
            if stdout:
                import json
                try:
                    pylint_results = json.loads(stdout.decode())
                    
                    for item in pylint_results:
                        # Map pylint message types to severity
                        msg_type = item.get('type', 'warning')
                        severity_map = {
                            'error': 'error',
                            'fatal': 'error',
                            'warning': 'warning',
                            'convention': 'info',
                            'refactor': 'info'
                        }
                        severity = severity_map.get(msg_type, 'warning')
                        
                        issues.append(ValidationIssue(
                            check_type=ValidationCheckType.LINTING,
                            file_path=item.get('path', ''),
                            line=item.get('line'),
                            column=item.get('column'),
                            severity=severity,
                            code=item.get('message-id', ''),
                            message=item.get('message', '')
                        ))
                
                except json.JSONDecodeError as e:
                    logger.error(f"Error parsing pylint output: {e}")
        
        except FileNotFoundError:
            logger.warning("pylint not found, skipping pylint checks")
        except Exception as e:
            logger.error(f"Error running pylint: {e}")
        
        return issues
    
    async def _run_mypy(self, file_paths: List[str]) -> List[ValidationIssue]:
        """Run mypy type checking."""
        issues = []
        
        # Filter to only Python files
        py_files = [f for f in file_paths if f.endswith('.py')]
        if not py_files:
            return issues
        
        try:
            cmd = [
                'mypy',
                '--show-column-numbers',
                '--no-error-summary'
            ]
            
            if self.mypy_config:
                cmd.extend(['--config-file', str(self.mypy_config)])
            
            cmd.extend(py_files)
            
            result = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await result.communicate()
            
            if result.returncode != 0 and stdout:
                # Parse mypy output: file.py:line:col: error: message
                for line in stdout.decode().strip().split('\n'):
                    if not line or ': note:' in line:
                        continue
                    
                    # Parse mypy output format
                    if ': error:' in line or ': warning:' in line:
                        parts = line.split(':', 4)
                        if len(parts) >= 5:
                            file_path = parts[0].strip()
                            line_num = parts[1].strip()
                            col_num = parts[2].strip()
                            severity_part = parts[3].strip()
                            message = parts[4].strip()
                            
                            severity = "error" if "error" in severity_part else "warning"
                            
                            issues.append(ValidationIssue(
                                check_type=ValidationCheckType.TYPE_CHECKING,
                                file_path=file_path,
                                line=int(line_num) if line_num.isdigit() else None,
                                column=int(col_num) if col_num.isdigit() else None,
                                severity=severity,
                                code="type-error",
                                message=message
                            ))
        
        except FileNotFoundError:
            logger.warning("mypy not found, skipping type checking")
        except Exception as e:
            logger.error(f"Error running mypy: {e}")
        
        return issues


async def validate_files(
    file_paths: List[str],
    code_content: Optional[Dict[str, str]] = None,
    enable_pylint: bool = True,
    enable_flake8: bool = True,
    enable_mypy: bool = True
) -> ValidationResult:
    """
    Convenience function to validate files with default settings.
    
    Args:
        file_paths: List of file paths to validate
        code_content: Optional dict mapping file paths to code content
        enable_pylint: Whether to run pylint
        enable_flake8: Whether to run flake8
        enable_mypy: Whether to run mypy type checking
    
    Returns:
        ValidationResult with all issues found
    """
    pipeline = ValidationPipeline(
        enable_pylint=enable_pylint,
        enable_flake8=enable_flake8,
        enable_mypy=enable_mypy
    )
    
    return await pipeline.validate_code(file_paths, code_content)
