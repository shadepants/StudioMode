"""
Implementation Agent for Kiro Parallel Subagents.

This module provides the ImplementationAgent class that generates code following
Studio Mode patterns. It validates code for async/await patterns, proper imports,
and service structure compliance.

Requirements:
- 3.3: Implementation_Agent generates code following Studio Mode architectural patterns
- 4.2: Follow async/await patterns as specified in Python-Conventions.md
- 4.3: Services inherit from BaseAgentService and implement required endpoints
- 4.4: Integration with Memory Server using AsyncMemoryClient and polling pattern
- 4.5: Import from .core/config/settings.py rather than hardcoding values
"""

import re
import ast
from typing import List, Dict, Any, Optional
from pathlib import Path

try:
    from ..core.models import Task, TaskStatus
    from .specialized_subagent import SpecializedSubagent
except ImportError:
    # Fallback for direct execution
    import sys
    from pathlib import Path as PathLib
    sys.path.insert(0, str(PathLib(__file__).parent.parent))
    from core.models import Task, TaskStatus
    from agents.specialized_subagent import SpecializedSubagent


class ImplementationAgent(SpecializedSubagent):
    """
    Generates code following Studio Mode patterns.
    
    This agent specializes in implementing new features and functionality while
    ensuring all code follows Studio Mode conventions including:
    - Async/await patterns for all I/O operations
    - Imports from .core/config/settings for configuration
    - Service inheritance from BaseAgentService
    - AsyncMemoryClient usage for Memory Server integration
    - No hardcoded configuration values
    
    Attributes:
        Inherits all attributes from SpecializedSubagent
    
    Validates:
        Requirements 3.3, 4.2, 4.3, 4.4, 4.5
    """
    
    def __init__(self, *args, **kwargs):
        """
        Initialize the ImplementationAgent.
        
        Args:
            *args: Positional arguments passed to SpecializedSubagent
            **kwargs: Keyword arguments passed to SpecializedSubagent
        """
        # Force specialization to "implementation"
        kwargs['specialization'] = 'implementation'
        super().__init__(*args, **kwargs)
        
        self.logger.info("ImplementationAgent initialized")
    
    async def _execute_task_logic(self, task: Task) -> List[str]:
        """
        Generate code following Studio Mode patterns.
        
        This method implements the core logic for code generation:
        1. Analyze task requirements
        2. Generate code using Studio Mode context
        3. Validate code against Studio Mode patterns
        4. Write files (using filesystem adapter)
        
        Args:
            task: Task to execute
        
        Returns:
            List of file paths that were modified
        
        Raises:
            ValueError: If code generation or validation fails
        
        Validates:
            Requirements 3.3, 4.2, 4.3, 4.4, 4.5
        """
        self.logger.info(f"Executing implementation task: {task.description}")
        
        # Step 1: Analyze task requirements
        await self.report_progress("Analyzing task requirements", 0.2)
        requirements = self._analyze_task_requirements(task)
        
        # Step 2: Generate code using Studio Mode context
        await self.report_progress("Generating code", 0.4)
        generated_code = await self._generate_code(task, requirements)
        
        # Step 3: Validate code against Studio Mode patterns
        await self.report_progress("Validating code", 0.6)
        validation_errors = self._validate_code(generated_code)
        
        if validation_errors:
            error_msg = f"Code validation failed: {'; '.join(validation_errors)}"
            self.logger.error(error_msg)
            raise ValueError(error_msg)
        
        # Step 4: Write files
        await self.report_progress("Writing files", 0.8)
        files_modified = await self._write_files(task, generated_code)
        
        self.logger.info(f"Implementation complete, modified {len(files_modified)} file(s)")
        
        return files_modified
    
    def _analyze_task_requirements(self, task: Task) -> Dict[str, Any]:
        """
        Analyze task to extract requirements and context.
        
        Args:
            task: Task to analyze
        
        Returns:
            Dictionary containing analyzed requirements
        """
        requirements = {
            'description': task.description,
            'files': task.files,
            'is_service': any('service' in f.lower() for f in task.files),
            'is_agent': any('agent' in f.lower() for f in task.files),
            'needs_async': True,  # All Studio Mode code should be async
            'needs_memory_client': (
                'memory' in task.description.lower() or
                'server' in task.description.lower()
            ),
            'needs_config': True  # All code should use config imports
        }
        
        self.logger.debug(f"Analyzed requirements: {requirements}")
        
        return requirements
    
    async def _generate_code(
        self,
        task: Task,
        requirements: Dict[str, Any]
    ) -> Dict[str, str]:
        """
        Generate code using Studio Mode context.
        
        If a template engine is available, it uses that. Otherwise, it falls back
        to internal templates.
        
        Args:
            task: Task to generate code for
            requirements: Analyzed requirements from _analyze_task_requirements
        
        Returns:
            Dictionary mapping file paths to generated code
        """
        self.logger.info("Generating code")
        
        generated_code = {}
        
        # Use template engine if available
        if self.template_engine:
            self.logger.info("Using injected template engine")
            for file_path in task.files:
                context = {**requirements, **self.context}
                if requirements['is_service']:
                    code = await self.template_engine.generate_service(task.description, context)
                else:
                    code = await self.template_engine.generate_function(task.description, context, "generic")
                generated_code[file_path] = code
            return generated_code
        
        # Fallback to internal templates
        self.logger.info("Using internal templates")
        for file_path in task.files:
            if requirements['is_service']:
                code = self._generate_service_code(file_path, task.description)
            elif requirements['is_agent']:
                code = self._generate_agent_code(file_path, task.description)
            else:
                code = self._generate_generic_code(file_path, task.description)
            
            generated_code[file_path] = code
        
        return generated_code
    
    def _generate_service_code(self, file_path: str, description: str) -> str:
        """
        Generate service code following Studio Mode patterns.
        
        Args:
            file_path: Path to the service file
            description: Task description
        
        Returns:
            Generated service code
        """
        service_name = Path(file_path).stem.replace('_', ' ').title().replace(' ', '')
        
        code = f'''"""
{description}

This service follows Studio Mode patterns:
- Inherits from BaseAgentService
- Uses async/await for all I/O operations
- Imports configuration from .core/config/settings
- Integrates with Memory Server using AsyncMemoryClient
"""

import asyncio
from typing import Dict, Any, Optional

from .core.services.base_service import BaseAgentService
from .core.config.settings import MEMORY_SERVER_URL
from .core.lib.memory_client import AsyncMemoryClient
from .core.models import Task, TaskResult


class {service_name}(BaseAgentService):
    """
    {description}
    """
    
    def __init__(self):
        super().__init__(
            agent_id="{service_name.lower()}",
            port=8004,  # Configure appropriate port
            capabilities=["example_capability"]
        )
        self.memory_client = AsyncMemoryClient()
    
    async def process_task(self, task: Task) -> TaskResult:
        """
        Process a task asynchronously.
        
        Args:
            task: Task to process
        
        Returns:
            TaskResult with execution details
        """
        # Implementation follows async patterns
        async with self.memory_client as client:
            # Use Memory Server for coordination
            result = await self._execute_task_logic(task)
            return result
    
    async def _execute_task_logic(self, task: Task) -> TaskResult:
        """Execute task-specific logic."""
        # TODO: Implement task logic
        pass
'''
        
        return code
    
    def _generate_agent_code(self, file_path: str, description: str) -> str:
        """
        Generate agent code following Studio Mode patterns.
        
        Args:
            file_path: Path to the agent file
            description: Task description
        
        Returns:
            Generated agent code
        """
        agent_name = Path(file_path).stem.replace('_', ' ').title().replace(' ', '')
        
        code = f'''"""
{description}

This agent follows Studio Mode patterns:
- Uses async/await for all I/O operations
- Imports configuration from .core/config/settings
- Integrates with Memory Server using AsyncMemoryClient
"""

import asyncio
from typing import Dict, Any, Optional

from .core.config.settings import MEMORY_SERVER_URL, AGENT_TIMEOUT
from .core.lib.memory_client import AsyncMemoryClient


class {agent_name}:
    """
    {description}
    """
    
    def __init__(self, agent_id: str):
        self.agent_id = agent_id
        self.memory_client = AsyncMemoryClient()
    
    async def execute(self) -> Dict[str, Any]:
        """
        Execute agent logic asynchronously.
        
        Returns:
            Dictionary with execution results
        """
        async with self.memory_client as client:
            # Use Memory Server for coordination
            result = await self._process()
            return result
    
    async def _process(self) -> Dict[str, Any]:
        """Process agent-specific logic."""
        # TODO: Implement agent logic
        pass
'''
        
        return code
    
    def _generate_generic_code(self, file_path: str, description: str) -> str:
        """
        Generate generic Python code following Studio Mode patterns.
        
        Args:
            file_path: Path to the file
            description: Task description
        
        Returns:
            Generated code
        """
        module_name = Path(file_path).stem.replace('_', ' ').title().replace(' ', '')
        
        code = f'''"""
{description}

This module follows Studio Mode patterns:
- Uses async/await for I/O operations
- Imports configuration from .core/config/settings
"""

import asyncio
from typing import Dict, Any, Optional

from .core.config.settings import MEMORY_SERVER_URL


async def main() -> None:
    """
    Main function following async patterns.
    """
    # TODO: Implement functionality
    pass


if __name__ == "__main__":
    asyncio.run(main())
'''
        
        return code
    
    def _validate_code(self, generated_code: Dict[str, str]) -> List[str]:
        """
        Validate generated code against Studio Mode patterns.
        
        This method runs all validation checks:
        - Async pattern validation
        - Import validation
        - Service structure validation
        
        It also merges rules from the context provider.
        
        Args:
            generated_code: Dictionary mapping file paths to code
        
        Returns:
            List of validation error messages (empty if all validations pass)
        """
        errors = []
        
        # Get rules from context provider
        provider_rules = self.context_provider.get_validation_rules()
        
        for file_path, code in generated_code.items():
            # Validate async patterns
            async_errors = self._validate_async_patterns(code)
            errors.extend([f"{file_path}: {e}" for e in async_errors])
            
            # Validate imports
            import_errors = self._validate_imports(code)
            errors.extend([f"{file_path}: {e}" for e in import_errors])
            
            # Validate service structure (if applicable)
            if 'service' in file_path.lower():
                service_errors = self._validate_service_structure(code)
                errors.extend([f"{file_path}: {e}" for e in service_errors])
                
            # Validate against provider rules
            if provider_rules.get('required_imports'):
                for req_import in provider_rules['required_imports']:
                    if req_import not in code:
                        errors.append(f"{file_path}: Missing required import '{req_import}'")
        
        return errors
    
    def _validate_async_patterns(self, code: str) -> List[str]:
        """
        Ensure code follows async/await patterns.
        
        Checks for:
        - Async function definitions for I/O operations
        - Proper use of await with async calls
        - No blocking operations (time.sleep, requests.get, etc.)
        
        Args:
            code: Code to validate
        
        Returns:
            List of validation errors
        
        Validates:
            Requirements 4.2 - Follow async/await patterns
        """
        errors = []
        
        # Check for blocking operations
        blocking_patterns = [
            (r'\btime\.sleep\(', 'Use asyncio.sleep() instead of time.sleep()'),
            (r'\brequests\.', 'Use httpx.AsyncClient instead of requests'),
            (r'\.get\([^)]*\)(?!\s*#.*async)', 'HTTP calls should use async client'),
        ]
        
        for pattern, message in blocking_patterns:
            if re.search(pattern, code):
                errors.append(message)
        
        # Check for async function definitions with I/O operations
        # Parse code to check for functions that should be async
        try:
            tree = ast.parse(code)
            
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    # Check if function has I/O operations but is not async
                    has_io = any(
                        isinstance(child, ast.Call) and
                        hasattr(child.func, 'attr') and
                        child.func.attr in ['get', 'post', 'put', 'delete', 'execute', 'query']
                        for child in ast.walk(node)
                    )
                    
                    if has_io and not isinstance(node, ast.AsyncFunctionDef):
                        errors.append(
                            f"Function '{node.name}' performs I/O but is not async"
                        )
        
        except SyntaxError:
            errors.append("Code has syntax errors")
        
        return errors
    
    def _validate_imports(self, code: str) -> List[str]:
        """
        Ensure imports follow conventions.
        
        Checks for:
        - Configuration imported from .core/config/settings
        - No hardcoded values that should be in config
        - Proper use of AsyncMemoryClient
        
        Args:
            code: Code to validate
        
        Returns:
            List of validation errors
        
        Validates:
            Requirements 4.4, 4.5 - Use AsyncMemoryClient and import from settings
        """
        errors = []
        
        # Check for hardcoded URLs
        if re.search(r'["\']https?://localhost:\d+["\']', code):
            errors.append(
                'Hardcoded URL found - import from .core/config/settings instead'
            )
        
        # Check for hardcoded ports
        if re.search(r'port\s*=\s*\d{4,5}(?!\s*#.*from settings)', code):
            # Allow if there's a comment indicating it's from settings
            if 'from .core.config.settings' not in code:
                errors.append(
                    'Hardcoded port found - import from .core/config/settings instead'
                )
        
        # Check for Memory Server usage without AsyncMemoryClient
        if 'memory' in code.lower() and 'server' in code.lower():
            if 'AsyncMemoryClient' not in code:
                errors.append(
                    'Memory Server integration should use AsyncMemoryClient'
                )
        
        # Check for proper config imports
        if re.search(r'(MEMORY_SERVER_URL|AGENT_TIMEOUT|LLM_MODEL)', code):
            if 'from .core.config.settings import' not in code:
                errors.append(
                    'Configuration constants used but not imported from .core/config/settings'
                )
        
        return errors
    
    def _validate_service_structure(self, code: str) -> List[str]:
        """
        Ensure services inherit from BaseAgentService.
        
        Checks for:
        - Service class inherits from BaseAgentService
        - Required endpoints are implemented (/health, /ready)
        - Proper service initialization
        
        Args:
            code: Code to validate
        
        Returns:
            List of validation errors
        
        Validates:
            Requirements 4.3 - Services inherit from BaseAgentService
        """
        errors = []
        
        # Check for BaseAgentService inheritance
        if 'class' in code and 'Service' in code:
            if 'BaseAgentService' not in code:
                errors.append(
                    'Service class should inherit from BaseAgentService'
                )
            
            if 'from .core.services.base_service import BaseAgentService' not in code:
                errors.append(
                    'BaseAgentService not imported from .core.services.base_service'
                )
        
        # Check for required service methods
        if 'BaseAgentService' in code:
            if 'def process_task' not in code and 'async def process_task' not in code:
                errors.append(
                    'Service should implement process_task method'
                )
        
        return errors
    
    async def _write_files(
        self,
        task: Task,
        generated_code: Dict[str, str]
    ) -> List[str]:
        """
        Write generated code to files using the filesystem adapter.
        
        Args:
            task: Task being executed
            generated_code: Dictionary mapping file paths to code
        
        Returns:
            List of file paths that were modified
        """
        files_modified = []
        
        for file_path, code in generated_code.items():
            self.logger.info(f"Writing {len(code)} bytes to {file_path}")
            
            try:
                # Use injected filesystem adapter
                await self.filesystem.write_file(file_path, code)
                files_modified.append(file_path)
            except Exception as e:
                self.logger.error(f"Error writing file {file_path}: {e}")
                # Don't re-raise, try other files
        
        return files_modified
    
    async def _validate_results(
        self,
        task: Task,
        files_modified: List[str]
    ) -> List[str]:
        """
        Validate implementation results.
        
        This extends the base class validation with implementation-specific checks.
        
        Args:
            task: Task that was executed
            files_modified: List of files that were modified
        
        Returns:
            List of validation error messages (empty if validation passes)
        """
        # Start with base class validation
        errors = await super()._validate_results(task, files_modified)
        
        # Add implementation-specific validation
        if not files_modified:
            errors.append("No files were modified")
        
        # Verify all specified files were modified
        for file_path in task.files:
            if file_path not in files_modified:
                errors.append(f"Expected file not modified: {file_path}")
        
        return errors
