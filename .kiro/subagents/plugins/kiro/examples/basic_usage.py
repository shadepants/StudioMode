"""
Basic usage example for Kiro plugin.

This example demonstrates the basic usage of the Kiro plugin adapters:
- KiroContextProvider
- KiroFileSystemAdapter
- KiroTemplateEngine
"""

import asyncio
from typing import Dict, Any


# Mock Kiro tools for demonstration
class MockKiroTools:
    """Mock Kiro tools for demonstration purposes."""
    
    async def readFile(self, path: str, explanation: str) -> str:
        """Mock file read operation."""
        print(f"📖 Reading file: {path}")
        
        # Simulate reading steering files
        if "tech.md" in path:
            return "# Technology Stack\n\nPython 3.10+, FastAPI, LangGraph"
        elif "structure.md" in path:
            return "# Project Structure\n\nCore in .core/, plugins in plugins/"
        elif "Python-Conventions.md" in path:
            return "# Python Conventions\n\nUse async/await, type hints"
        elif "product.md" in path:
            return "# Product\n\nStudio Mode - Multi-agent development system"
        else:
            return f"# Content of {path}"
    
    async def fsWrite(self, path: str, text: str) -> None:
        """Mock file write operation."""
        print(f"✍️  Writing file: {path} ({len(text)} characters)")
    
    async def strReplace(self, path: str, oldStr: str, newStr: str) -> None:
        """Mock file modification operation."""
        print(f"🔄 Modifying file: {path}")
        print(f"   Replacing: {oldStr[:50]}...")
        print(f"   With: {newStr[:50]}...")
    
    async def executePwsh(
        self,
        command: str,
        cwd: str = None,
        timeout: float = None
    ) -> str:
        """Mock command execution."""
        print(f"⚙️  Executing command: {command}")
        return f"Command output: {command}"
    
    async def listDirectory(
        self,
        path: str,
        depth: int = None,
        explanation: str = ""
    ) -> str:
        """Mock directory listing."""
        print(f"📁 Listing directory: {path}")
        return "file1.py\nfile2.py\nfile3.txt\n"


# Mock LLM client for demonstration
class MockLLMClient:
    """Mock LLM client for demonstration purposes."""
    
    async def generate(self, prompt: str) -> str:
        """Mock code generation."""
        print(f"🤖 Generating code with LLM...")
        print(f"   Prompt length: {len(prompt)} characters")
        
        return """
class CalculatorService:
    '''Simple calculator service.'''
    
    async def add(self, a: int, b: int) -> int:
        '''Add two numbers.'''
        return a + b
    
    async def subtract(self, a: int, b: int) -> int:
        '''Subtract two numbers.'''
        return a - b
"""


async def main():
    """Main example function."""
    print("=" * 70)
    print("KIRO PLUGIN BASIC USAGE EXAMPLE")
    print("=" * 70)
    print()
    
    # Initialize mock tools
    kiro_tools = MockKiroTools()
    llm_client = MockLLMClient()
    
    # Import adapters
    # Note: In real usage, import from plugins.kiro
    import sys
    import os
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..')))
    
    from plugins.kiro import (
        KiroContextProvider,
        KiroFileSystemAdapter,
        KiroTemplateEngine
    )
    
    # ========================================================================
    # 1. Context Provider Example
    # ========================================================================
    
    print("\n" + "=" * 70)
    print("1. CONTEXT PROVIDER EXAMPLE")
    print("=" * 70)
    print()
    
    provider = KiroContextProvider(kiro_tools)
    
    # Load context
    print("Loading project context...")
    context = await provider.load_context()
    
    print(f"\n✅ Context loaded successfully!")
    print(f"   Keys: {list(context.keys())}")
    for key, value in context.items():
        print(f"   {key}: {len(value)} characters")
    
    # Get validation rules
    print("\nGetting validation rules...")
    rules = provider.get_validation_rules()
    
    print(f"\n✅ Validation rules retrieved!")
    print(f"   Required imports: {len(rules.get('required_imports', []))}")
    print(f"   Async required: {rules.get('async_required', False)}")
    
    # Get template config
    print("\nGetting template configuration...")
    config = provider.get_template_config()
    
    print(f"\n✅ Template config retrieved!")
    print(f"   Test framework: {config.get('test_framework', 'N/A')}")
    print(f"   Doc style: {config.get('doc_style', 'N/A')}")
    
    # ========================================================================
    # 2. Filesystem Adapter Example
    # ========================================================================
    
    print("\n" + "=" * 70)
    print("2. FILESYSTEM ADAPTER EXAMPLE")
    print("=" * 70)
    print()
    
    adapter = KiroFileSystemAdapter(kiro_tools)
    
    # Write file
    print("Writing a new file...")
    await adapter.write_file(
        "example_service.py",
        "class ExampleService:\n    pass\n"
    )
    print("✅ File written successfully!")
    
    # Read file
    print("\nReading a file...")
    content = await adapter.read_file("example_service.py")
    print(f"✅ File read successfully! ({len(content)} characters)")
    
    # Modify file
    print("\nModifying a file...")
    await adapter.modify_file(
        "example_service.py",
        "pass",
        "async def process(self):\n        return 'processed'"
    )
    print("✅ File modified successfully!")
    
    # Execute command
    print("\nExecuting a command...")
    output = await adapter.execute_command("echo Hello World")
    print(f"✅ Command executed successfully!")
    print(f"   Output: {output}")
    
    # List files
    print("\nListing files...")
    files = await adapter.list_files(".", pattern="*.py")
    print(f"✅ Files listed successfully!")
    print(f"   Found {len(files)} Python files")
    
    # ========================================================================
    # 3. Template Engine Example
    # ========================================================================
    
    print("\n" + "=" * 70)
    print("3. TEMPLATE ENGINE EXAMPLE")
    print("=" * 70)
    print()
    
    engine = KiroTemplateEngine(llm_client)
    
    # Generate service
    print("Generating service code...")
    service_code = await engine.generate_service(
        description="Create a simple calculator service",
        context={
            "tech": "Python 3.10+",
            "conventions": "Use async/await, type hints"
        }
    )
    print(f"\n✅ Service code generated!")
    print(f"   Length: {len(service_code)} characters")
    print(f"\n   Preview:")
    print("   " + "\n   ".join(service_code.strip().split("\n")[:5]))
    print("   ...")
    
    # Validate code
    print("\nValidating generated code...")
    is_valid, errors = await engine.validate_generated_code(
        service_code,
        {
            "async_required": True,
            "required_imports": []
        }
    )
    
    if is_valid:
        print("✅ Code validation passed!")
    else:
        print("❌ Code validation failed:")
        for error in errors:
            print(f"   - {error}")
    
    # ========================================================================
    # 4. Complete Workflow Example
    # ========================================================================
    
    print("\n" + "=" * 70)
    print("4. COMPLETE WORKFLOW EXAMPLE")
    print("=" * 70)
    print()
    
    print("Executing complete workflow:")
    print("  1. Load context")
    print("  2. Generate code")
    print("  3. Validate code")
    print("  4. Write to file")
    print("  5. Run tests")
    print()
    
    # Step 1: Load context
    print("Step 1: Loading context...")
    context = await provider.load_context()
    print("✅ Context loaded")
    
    # Step 2: Generate code
    print("\nStep 2: Generating code...")
    code = await engine.generate_service(
        "Create authentication service",
        context
    )
    print(f"✅ Code generated ({len(code)} characters)")
    
    # Step 3: Validate code
    print("\nStep 3: Validating code...")
    rules = provider.get_validation_rules()
    is_valid, errors = await engine.validate_generated_code(code, rules)
    
    if is_valid:
        print("✅ Code is valid")
    else:
        print(f"⚠️  Code has {len(errors)} validation issues")
    
    # Step 4: Write to file
    print("\nStep 4: Writing to file...")
    await adapter.write_file("auth_service.py", code)
    print("✅ File written")
    
    # Step 5: Run tests
    print("\nStep 5: Running tests...")
    test_output = await adapter.execute_command("pytest tests/ -v")
    print("✅ Tests executed")
    print(f"   Output: {test_output[:50]}...")
    
    # ========================================================================
    # Summary
    # ========================================================================
    
    print("\n" + "=" * 70)
    print("EXAMPLE COMPLETE")
    print("=" * 70)
    print()
    print("✅ All operations completed successfully!")
    print()
    print("Key takeaways:")
    print("  • Context provider loads project-specific context")
    print("  • Filesystem adapter handles all file operations")
    print("  • Template engine generates and validates code")
    print("  • All adapters work together seamlessly")
    print()
    print("Next steps:")
    print("  • See advanced_usage.py for retry and monitoring")
    print("  • See error_handling.py for error handling patterns")
    print("  • See USAGE.md for complete documentation")
    print()


if __name__ == "__main__":
    asyncio.run(main())
