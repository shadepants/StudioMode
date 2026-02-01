"""
Example demonstrating the validation pipeline usage.

This script shows how to use the validation pipeline to check code quality
before writing files or marking tasks complete.
"""

import asyncio
import tempfile
from pathlib import Path

# Add parent directory to path for imports
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.validation_pipeline import (
    ValidationPipeline,
    validate_files,
    ValidationCheckType
)


async def example_basic_validation():
    """Example 1: Basic file validation."""
    print("\n=== Example 1: Basic File Validation ===\n")
    
    # Create a temporary Python file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
        f.write("""
from typing import List

def calculate_sum(numbers: List[int]) -> int:
    '''Calculate the sum of a list of numbers.'''
    total = 0
    for num in numbers:
        total += num
    return total

if __name__ == '__main__':
    result = calculate_sum([1, 2, 3, 4, 5])
    print(f"Sum: {result}")
""")
        f.flush()
        temp_file = f.name
    
    try:
        # Validate the file
        result = await validate_files(
            [temp_file],
            enable_pylint=False,  # Disable for faster demo
            enable_flake8=True,
            enable_mypy=False
        )
        
        print(f"Validation passed: {result.passed}")
        print(f"Checks run: {result.checks_run}")
        print(f"Issues found: {len(result.issues)}")
        
        if not result.passed:
            print("\nValidation Report:")
            print(result.format_report())
        else:
            print("\n✓ All validation checks passed!")
    
    finally:
        Path(temp_file).unlink(missing_ok=True)


async def example_code_content_validation():
    """Example 2: Validate code content before writing to disk."""
    print("\n=== Example 2: Code Content Validation ===\n")
    
    # Code to validate (not yet written to disk)
    code_content = {
        "example_module.py": """
import asyncio
from typing import Optional

async def fetch_data(url: str, timeout: int = 30) -> Optional[dict]:
    '''Fetch data from a URL with timeout.'''
    try:
        # Simulated async operation
        await asyncio.sleep(0.1)
        return {"status": "success", "url": url}
    except Exception as e:
        print(f"Error fetching {url}: {e}")
        return None

async def main():
    result = await fetch_data("https://example.com")
    print(result)

if __name__ == '__main__':
    asyncio.run(main())
"""
    }
    
    # Validate without writing to disk
    pipeline = ValidationPipeline(
        enable_pylint=False,
        enable_flake8=True,
        enable_mypy=False
    )
    
    result = await pipeline.validate_code(
        file_paths=["example_module.py"],
        code_content=code_content
    )
    
    print(f"Validation passed: {result.passed}")
    
    if result.passed:
        print("✓ Code is valid - safe to write to disk")
    else:
        print("✗ Code has issues - fix before writing:")
        print(result.format_report())


async def example_validation_with_errors():
    """Example 3: Handling validation errors."""
    print("\n=== Example 3: Validation with Errors ===\n")
    
    # Code with intentional issues
    code_with_issues = {
        "buggy_code.py": """
def broken_function(
    # Missing closing parenthesis
    return "This won't compile"
"""
    }
    
    pipeline = ValidationPipeline(
        enable_pylint=False,
        enable_flake8=False,
        enable_mypy=False
    )
    
    result = await pipeline.validate_code(
        file_paths=["buggy_code.py"],
        code_content=code_with_issues
    )
    
    print(f"Validation passed: {result.passed}")
    print(f"Total issues: {len(result.issues)}")
    print(f"Errors: {len(result.get_errors())}")
    print(f"Warnings: {len(result.get_warnings())}")
    
    print("\nValidation Report:")
    print(result.format_report())
    
    # Show individual issues
    print("\nDetailed Issues:")
    for issue in result.issues:
        print(f"  - {issue.check_type.value}: {issue.message}")
        print(f"    Location: {issue.file_path}:{issue.line}:{issue.column}")
        print(f"    Severity: {issue.severity}")


async def example_filtering_issues():
    """Example 4: Filtering validation issues."""
    print("\n=== Example 4: Filtering Issues ===\n")
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
        # Code with style issues but no errors
        f.write("""
import os
import sys  # Unused import

def very_long_function_name_that_exceeds_line_length_and_triggers_warning():
    pass

x=1+2  # Missing spaces around operator
""")
        f.flush()
        temp_file = f.name
    
    try:
        result = await validate_files(
            [temp_file],
            enable_pylint=False,
            enable_flake8=True,
            enable_mypy=False
        )
        
        print(f"Total issues: {len(result.issues)}")
        
        # Filter by severity
        errors = result.get_errors()
        warnings = result.get_warnings()
        
        print(f"Errors: {len(errors)}")
        print(f"Warnings: {len(warnings)}")
        
        # Filter by check type
        linting_issues = [
            issue for issue in result.issues
            if issue.check_type == ValidationCheckType.LINTING
        ]
        
        print(f"Linting issues: {len(linting_issues)}")
        
        # Show only errors (if any)
        if errors:
            print("\nErrors found:")
            for error in errors:
                print(f"  - {error.message}")
        else:
            print("\n✓ No errors found (only warnings)")
    
    finally:
        Path(temp_file).unlink(missing_ok=True)


async def example_integration_pattern():
    """Example 5: Integration pattern for subagents."""
    print("\n=== Example 5: Subagent Integration Pattern ===\n")
    
    # Simulated code generation
    generated_code = {
        "new_service.py": """
from typing import Optional
import asyncio

async def process_request(data: dict) -> Optional[dict]:
    '''Process incoming request data.'''
    await asyncio.sleep(0.1)
    return {"processed": True, "data": data}
"""
    }
    
    print("Step 1: Generate code")
    print("Step 2: Validate code before writing")
    
    # Validate before writing
    pipeline = ValidationPipeline(
        enable_pylint=False,
        enable_flake8=True,
        enable_mypy=False
    )
    
    result = await pipeline.validate_code(
        file_paths=list(generated_code.keys()),
        code_content=generated_code
    )
    
    if not result.passed:
        print("✗ Validation failed - code will not be written")
        print(result.format_report())
        raise ValueError("Generated code failed validation")
    
    print("✓ Validation passed")
    print("Step 3: Write validated code to disk")
    print("Step 4: Mark task as complete")
    
    # In real implementation, would write files here
    print("\n✓ Task completed successfully with validated code")


async def main():
    """Run all examples."""
    print("=" * 60)
    print("Validation Pipeline Examples")
    print("=" * 60)
    
    try:
        await example_basic_validation()
        await example_code_content_validation()
        await example_validation_with_errors()
        await example_filtering_issues()
        await example_integration_pattern()
        
        print("\n" + "=" * 60)
        print("All examples completed!")
        print("=" * 60)
    
    except Exception as e:
        print(f"\nError running examples: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
