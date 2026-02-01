# Validation Pipeline Integration Guide

## Overview

The validation pipeline provides automated code quality checks for the parallel subagent system. It integrates linting (pylint, flake8), type checking (mypy), and syntax validation to ensure generated code meets quality standards before task completion.

**Requirements Validated:** 6.1, 6.2, 6.5

## Quick Start

### Basic Usage

```python
from utils.validation_pipeline import validate_files

# Validate files on disk
result = await validate_files(
    file_paths=["path/to/file1.py", "path/to/file2.py"],
    enable_pylint=True,
    enable_flake8=True,
    enable_mypy=True
)

if result.passed:
    print("✓ All validation checks passed")
else:
    print(result.format_report())
```

### Validating Code Before Writing

```python
from utils.validation_pipeline import ValidationPipeline

# Validate code content without writing to disk
pipeline = ValidationPipeline()

code_content = {
    "new_service.py": """
from typing import Optional
import asyncio

async def fetch_data(url: str) -> Optional[dict]:
    # Implementation here
    pass
"""
}

result = await pipeline.validate_code(
    file_paths=["new_service.py"],
    code_content=code_content
)
```

## Integration with Specialized Subagents

### Implementation Agent Integration

The Implementation Agent should validate generated code before marking tasks complete:

```python
class ImplementationAgent(SpecializedSubagent):
    """Generates code following Studio Mode patterns."""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.validation_pipeline = ValidationPipeline(
            enable_pylint=True,
            enable_flake8=True,
            enable_mypy=True
        )
    
    async def _execute_task_logic(self, task: Task) -> List[str]:
        """Generate and validate code."""
        # Step 1: Generate code
        generated_code = await self._generate_code(task)
        
        # Step 2: Validate code BEFORE writing to disk
        validation_result = await self.validation_pipeline.validate_code(
            file_paths=list(generated_code.keys()),
            code_content=generated_code
        )
        
        # Step 3: Check validation results
        if not validation_result.passed:
            error_report = validation_result.format_report()
            self.logger.error(f"Code validation failed:\n{error_report}")
            raise ValueError(f"Generated code failed validation:\n{error_report}")
        
        # Step 4: Write validated code to disk
        modified_files = []
        for file_path, code in generated_code.items():
            # Use Kiro tools to write files
            await self._write_file(file_path, code)
            modified_files.append(file_path)
        
        return modified_files
```

### Testing Agent Integration

The Testing Agent should validate test code before execution:

```python
class TestingAgent(SpecializedSubagent):
    """Writes unit tests and property-based tests."""
    
    async def _execute_task_logic(self, task: Task) -> List[str]:
        """Generate and validate test code."""
        # Generate test code
        test_code = await self._generate_tests(task)
        
        # Validate test code
        validation_result = await validate_files(
            file_paths=list(test_code.keys()),
            code_content=test_code
        )
        
        if not validation_result.passed:
            # Report validation failures
            await self.report_progress(
                f"Test validation failed: {len(validation_result.get_errors())} errors",
                0.5
            )
            raise ValueError(validation_result.format_report())
        
        # Write and execute tests
        # ...
```

### Refactoring Agent Integration

The Refactoring Agent should validate refactored code maintains quality:

```python
class RefactoringAgent(SpecializedSubagent):
    """Improves code quality without changing behavior."""
    
    async def _execute_task_logic(self, task: Task) -> List[str]:
        """Refactor and validate code."""
        # Read original code
        original_files = task.files
        
        # Validate original code (baseline)
        baseline_result = await validate_files(original_files)
        baseline_errors = len(baseline_result.get_errors())
        
        # Perform refactoring
        refactored_code = await self._refactor_code(task)
        
        # Validate refactored code
        refactored_result = await validate_files(
            file_paths=list(refactored_code.keys()),
            code_content=refactored_code
        )
        
        refactored_errors = len(refactored_result.get_errors())
        
        # Ensure refactoring didn't introduce new errors
        if refactored_errors > baseline_errors:
            raise ValueError(
                f"Refactoring introduced {refactored_errors - baseline_errors} new errors"
            )
        
        # Write refactored code
        # ...
```

## Validation Result Handling

### Checking Validation Status

```python
result = await validate_files(["file.py"])

# Check overall pass/fail
if result.passed:
    print("All checks passed")

# Get specific issue types
errors = result.get_errors()
warnings = result.get_warnings()

print(f"Found {len(errors)} errors and {len(warnings)} warnings")

# Check which checks were run
if ValidationCheckType.LINTING in result.checks_run:
    print("Linting checks completed")
```

### Formatting Reports

```python
result = await validate_files(["file.py"])

# Get formatted report
report = result.format_report()
print(report)

# Example output:
# ✗ Validation failed with the following issues:
#
# file.py:
#   ✗ linting:10:5 [E501]: line too long (88 > 79 characters)
#   ⚠ linting:15 [W503]: line break before binary operator
#   ✗ type_checking:20 [type-error]: Incompatible types in assignment
```

### Filtering Issues

```python
result = await validate_files(["file.py"])

# Get only errors (not warnings)
errors = result.get_errors()

# Get only warnings
warnings = result.get_warnings()

# Filter by check type
linting_issues = [
    issue for issue in result.issues
    if issue.check_type == ValidationCheckType.LINTING
]

type_issues = [
    issue for issue in result.issues
    if issue.check_type == ValidationCheckType.TYPE_CHECKING
]
```

## Configuration

### Custom Configuration Files

```python
from pathlib import Path

pipeline = ValidationPipeline(
    enable_pylint=True,
    enable_flake8=True,
    enable_mypy=True,
    pylint_config=Path(".pylintrc"),
    flake8_config=Path(".flake8"),
    mypy_config=Path("mypy.ini")
)
```

### Selective Validation

```python
# Only run linting (no type checking)
result = await validate_files(
    ["file.py"],
    enable_pylint=True,
    enable_flake8=True,
    enable_mypy=False
)

# Only run type checking
result = await validate_files(
    ["file.py"],
    enable_pylint=False,
    enable_flake8=False,
    enable_mypy=True
)
```

## Error Handling

### Handling Validation Failures

```python
try:
    result = await validate_files(["file.py"])
    
    if not result.passed:
        # Log validation failures
        logger.error(f"Validation failed:\n{result.format_report()}")
        
        # Report to progress tracker
        await progress_tracker.report_validation_failure(
            task_id=task.id,
            issues=result.issues
        )
        
        # Fail the task
        raise ValueError("Code validation failed")
        
except Exception as e:
    logger.exception(f"Validation error: {e}")
    # Handle error appropriately
```

### Handling Missing Tools

The validation pipeline gracefully handles missing tools (pylint, flake8, mypy):

```python
# If a tool is not installed, it logs a warning and continues
# Example log output:
# WARNING: pylint not found, skipping pylint checks
# WARNING: mypy not found, skipping type checking

# The validation will still run other available checks
result = await validate_files(["file.py"])

# Check which checks actually ran
print(f"Checks run: {result.checks_run}")
```

## Best Practices

### 1. Validate Before Writing

Always validate code before writing to disk to avoid creating invalid files:

```python
# Good: Validate first
result = await pipeline.validate_code(
    file_paths=["new_file.py"],
    code_content={"new_file.py": generated_code}
)

if result.passed:
    write_file("new_file.py", generated_code)

# Bad: Write then validate
write_file("new_file.py", generated_code)
result = await validate_files(["new_file.py"])  # Too late!
```

### 2. Report Validation Progress

Keep users informed during validation:

```python
await self.report_progress("Validating generated code", 0.6)

result = await validate_files(modified_files)

if result.passed:
    await self.report_progress("Validation passed", 0.8)
else:
    await self.report_progress(
        f"Validation failed: {len(result.get_errors())} errors",
        0.8
    )
```

### 3. Log Validation Results

Always log validation results for debugging:

```python
result = await validate_files(["file.py"])

if result.passed:
    logger.info(f"Validation passed for {len(file_paths)} files")
else:
    logger.error(
        f"Validation failed with {len(result.get_errors())} errors",
        extra={
            "files": file_paths,
            "errors": [issue.message for issue in result.get_errors()]
        }
    )
```

### 4. Handle Warnings Appropriately

Decide whether warnings should fail validation:

```python
result = await validate_files(["file.py"])

# Strict mode: Fail on any issues
if len(result.issues) > 0:
    raise ValueError("Validation found issues")

# Lenient mode: Only fail on errors
if len(result.get_errors()) > 0:
    raise ValueError("Validation found errors")

# Log warnings but continue
if len(result.get_warnings()) > 0:
    logger.warning(f"Validation warnings:\n{result.format_report()}")
```

## Testing

### Unit Testing with Validation

```python
import pytest
from utils.validation_pipeline import validate_files

@pytest.mark.asyncio
async def test_generated_code_passes_validation():
    """Test that generated code passes validation."""
    # Generate code
    code = generate_test_code()
    
    # Validate
    result = await validate_files(
        ["test.py"],
        code_content={"test.py": code}
    )
    
    # Assert validation passed
    assert result.passed, f"Validation failed:\n{result.format_report()}"
```

### Integration Testing

```python
@pytest.mark.asyncio
async def test_implementation_agent_validates_code():
    """Test that Implementation Agent validates generated code."""
    agent = ImplementationAgent(...)
    
    task = Task(
        type=TaskType.IMPLEMENTATION,
        description="Add new endpoint",
        files=["new_endpoint.py"]
    )
    
    # Execute task (should include validation)
    result = await agent.execute_task(task)
    
    # Verify validation was performed
    assert result.status == TaskStatus.COMPLETED
    
    # Verify generated files pass validation
    validation_result = await validate_files(result.files_modified)
    assert validation_result.passed
```

## Troubleshooting

### Issue: Validation tools not found

**Problem:** Warnings about missing pylint, flake8, or mypy

**Solution:** Install the tools:
```bash
pip install pylint flake8 mypy
```

### Issue: Validation too strict

**Problem:** Too many warnings causing failures

**Solution:** Configure tools with custom config files or disable specific checks:
```python
# Create .flake8 config file
[flake8]
max-line-length = 100
ignore = E203, W503

# Use custom config
pipeline = ValidationPipeline(flake8_config=Path(".flake8"))
```

### Issue: Slow validation

**Problem:** Validation takes too long for large files

**Solution:** Run checks in parallel (already implemented) or disable slower checks:
```python
# Disable slower checks for quick validation
result = await validate_files(
    files,
    enable_pylint=False,  # Pylint is slower
    enable_flake8=True,   # Flake8 is faster
    enable_mypy=False     # Mypy can be slow
)
```

## Requirements Validation

This validation pipeline satisfies the following requirements:

- **Requirement 6.1:** Automated validation checks run on generated code
- **Requirement 6.2:** Validation failures are reported with specific details
- **Requirement 6.5:** All generated code passes linting and type checking before task completion

The pipeline ensures code quality is maintained across all parallel subagent operations.
