"""
Generation Engine for Engineer Service
=======================================
Handles code generation with context awareness, style compliance,
and multi-file support.
"""

import asyncio
import logging
import re
import time
from typing import Optional, Dict, Any, List
from pathlib import Path

# Handle imports for both relative and absolute contexts
try:
    from ..models.generation_result import GenerationResult
    from ..models.generation_context import GenerationContext
    from ..config.settings import (
        DEFAULT_MODEL,
        FALLBACK_MODEL,
        DEFAULT_TIMEOUT,
        MAX_FILES_PER_TASK,
        WORKSPACE_DIR
    )
    from .resilience import BackoffStrategy, CircuitBreaker, retry_with_backoff
except (ImportError, ValueError):
    from models.generation_result import GenerationResult
    from models.generation_context import GenerationContext
    from config.settings import (
        DEFAULT_MODEL,
        FALLBACK_MODEL,
        DEFAULT_TIMEOUT,
        MAX_FILES_PER_TASK,
        WORKSPACE_DIR
    )
    from resilience import BackoffStrategy, CircuitBreaker, retry_with_backoff

logger = logging.getLogger(__name__)


class GenerationEngine:
    """
    Code generation engine with context awareness and style compliance.
    Implements Phase 8 Resilience patterns.
    """
    
    def __init__(
        self,
        llm_client: Optional[Any] = None,
        governor: Optional[Any] = None,
        model: str = DEFAULT_MODEL,
        fallback_model: str = FALLBACK_MODEL,
        timeout: int = DEFAULT_TIMEOUT
    ):
        self.llm_client = llm_client
        self.governor = governor
        self.model = model
        self.fallback_model = fallback_model
        self.timeout = timeout
        
        # Phase 8 Resilience Primitives
        self.backoff = BackoffStrategy(base=2.0, cap=60.0, jitter_range=0.15)
        self.circuit = CircuitBreaker(name=f"llm-{model}", failure_threshold=3)
        
        logger.debug(
            "GenerationEngine initialized with Resilience",
            extra={
                "model": model,
                "fallback": fallback_model,
                "timeout": timeout,
                "circuit": self.circuit.name
            }
        )
    
    async def generate_code(
        self,
        task: Dict[str, Any],
        context: GenerationContext,
        revision_number: int = 0,
        critic_feedback: Optional[str] = None
    ) -> GenerationResult:
        """
        Generate code using jittered retries, circuit breakers, and failover.
        """
        task_id = task.get("id", "unknown")
        task_text = task.get("text", "")
        
        logger.info(
            "Starting code generation (Resilient)",
            extra={"task_id": task_id, "model": self.model}
        )
        
        try:
            # Build prompt with context
            prompt = await self._build_prompt(
                task_text=task_text,
                context=context,
                revision_number=revision_number,
                critic_feedback=critic_feedback
            )
            
            # Setup LLM Client
            if self.llm_client is None:
                import litellm
                self.llm_client = litellm

            # Pre-flight: Estimate tokens for bucket check (Phase 8 Gas Gauge)
            # Rough estimate: ~4 chars per token
            estimated_tokens = (len(prompt) // 4) + 500 # buffer for response
            
            # Helper for the retry loop
            async def _make_call():
                # --- Phase 8: Provider Failover Logic ---
                # Use primary model unless circuit is OPEN
                current_model = self.model
                if not self.circuit.can_attempt() and self.fallback_model:
                    logger.warning(f"[Resilience] Circuit {self.circuit.name} is OPEN. Failing over to {self.fallback_model}")
                    current_model = self.fallback_model

                # 1. Token-Aware Gating (Phase 8)
                if self.governor and hasattr(self.governor, 'check_llm_rate'):
                    can_proceed = await self.governor.check_llm_rate(
                        agent_id="engineer", 
                        estimated_tokens=estimated_tokens
                    )
                    if not can_proceed:
                        raise RuntimeError("Rate limit/Token bucket exhausted")

                return await self.llm_client.acompletion(
                    model=current_model,
                    messages=[
                        {"role": "system", "content": "You are a code generation assistant."},
                        {"role": "user", "content": prompt}
                    ],
                    timeout=self.timeout
                )

            # Execute with Jittered Backoff and Circuit Breaker
            try:
                # We retry on common API errors (429, 500, 503)
                # litellm maps these to specific exceptions
                from litellm.exceptions import RateLimitError, ServiceUnavailableError
                retry_exceptions = (RateLimitError, ServiceUnavailableError, RuntimeError, asyncio.TimeoutError)
            except ImportError:
                retry_exceptions = (Exception,)

            response = await retry_with_backoff(
                func=_make_call,
                max_attempts=3,
                backoff=self.backoff,
                circuit=self.circuit,
                retry_on_exceptions=retry_exceptions
            )
            
            # Log usage with governor
            if self.governor and hasattr(response, 'usage'):
                # Legacy support for log_llm_call
                if hasattr(self.governor, 'log_llm_call'):
                    await self.governor.log_llm_call(
                        agent_id="engineer",
                        tokens=response.usage.total_tokens
                    )
            
            # Extract generated code
            llm_response = response.choices[0].message.content
                
                # Parse for multi-file output
                files = await self._parse_generated_code(llm_response)
                
                # If no files found, treat entire response as single file
                if not files:
                    # Try to extract from markdown code block
                    code_match = re.search(r'```(?:python)?\s*\n(.*?)```', llm_response, re.DOTALL)
                    if code_match:
                        code_content = code_match.group(1).strip()
                    else:
                        code_content = llm_response.strip()
                    
                    # Use target file from task metadata if available
                    target_file = task.get("metadata", {}).get("target_file", "generated_code.py")
                    files = {target_file: code_content}
                
                # Process each generated file
                for file_path, code_content in list(files.items()):
                    # Validate why-comments
                    is_valid, density = await self._validate_why_comments(code_content)
                    if not is_valid:
                        logger.warning(
                            "Generated code has low comment density",
                            extra={
                                "file": file_path,
                                "density": round(density, 3),
                                "min_required": 0.05
                            }
                        )
                    
                    # Detect dependencies
                    imports = await self._detect_dependencies(code_content)
                    logger.debug(
                        "Dependencies detected",
                        extra={
                            "file": file_path,
                            "imports": len(imports)
                        }
                    )
                    
                    # Add missing imports if needed
                    updated_code = await self._add_missing_imports(code_content, imports)
                    files[file_path] = updated_code
                
                # Extract explanation from response
                explanation_match = re.search(r'(?:Explanation|Summary):\s*(.+?)(?:\n\n|$)', llm_response, re.DOTALL | re.IGNORECASE)
                explanation = explanation_match.group(1).strip() if explanation_match else "Code generated successfully"
                
                result = GenerationResult(
                    task_id=task_id,
                    files=files,
                    explanation=explanation,
                    revision_number=revision_number,
                    context_used=context,
                    success=True
                )
                
                logger.info(
                    "Code generation completed",
                    extra={
                        "task_id": task_id,
                        "files_generated": len(result.files),
                        "revision_number": revision_number,
                        "llm_tokens": response.usage.total_tokens if hasattr(response, 'usage') else 0
                    }
                )
                
                return result
                
            except asyncio.TimeoutError:
                logger.error(
                    "LLM call timed out",
                    extra={
                        "task_id": task_id,
                        "timeout": self.timeout
                    }
                )
                raise
            
        except asyncio.TimeoutError:
            logger.error(
                "Code generation timeout",
                extra={
                    "task_id": task_id,
                    "timeout": self.timeout
                }
            )
            raise
        except Exception as e:
            logger.exception(
                "Code generation failed",
                extra={
                    "task_id": task_id,
                    "error": str(e)
                }
            )
            return GenerationResult(
                task_id=task_id,
                files={},
                explanation="",
                success=False,
                error_message=str(e)
            )
    
    async def _build_prompt(
        self,
        task_text: str,
        context: GenerationContext,
        revision_number: int = 0,
        critic_feedback: Optional[str] = None
    ) -> str:
        """
        Build context-aware prompt for code generation.
        
        Prompt structure:
        - System: Engineer persona + style guidelines
        - Context: Similar patterns, related files, dependencies
        - Task: Task description
        - Revision: Previous attempt and feedback (if applicable)
        - Output format: File structure specification
        
        Args:
            task_text: Task description
            context: GenerationContext with all gathered information
            revision_number: Current revision number
            critic_feedback: Optional feedback from Critic
        
        Returns:
            Complete prompt string for LLM
        """
        logger.debug(
            "Building prompt",
            extra={
                "task_length": len(task_text),
                "revision_number": revision_number,
                "has_feedback": critic_feedback is not None
            }
        )
        
        # System prompt with Engineer persona
        system_prompt = """You are the C.O.R.E. Engineer. Your primary objective is implementation, debugging, and optimization.

Follow the "Refinist" approach: Functional Core (v0.1) first, then hardening.

Key principles:
- Write "Why-comments" that explain design decisions, not obvious code
- Follow the detected code style conventions
- Generate clean, readable, maintainable code
- Focus on delivery and test-driven verification
"""
        
        # Add style guidelines from context
        style_guide = context.style_guide
        style_section = f"""
Code Style Guidelines:
- Indentation: {style_guide.indentation_type} ({len(style_guide.indentation)} characters)
- Naming convention: {style_guide.naming_convention}
- Docstring style: {style_guide.docstring_style}
- Quote style: {style_guide.quote_style}
- Max line length: {style_guide.max_line_length}
"""
        
        # Add similar patterns as examples
        patterns_section = ""
        if context.similar_patterns:
            patterns_section = "\nSimilar Code Patterns (for reference):\n"
            for i, pattern in enumerate(context.similar_patterns[:3], 1):
                patterns_section += f"\nExample {i} (from {pattern.file_path}):\n```python\n{pattern.content[:500]}\n```\n"
        
        # Add related files as context
        files_section = ""
        if context.related_files:
            files_section = "\nRelated Files:\n"
            for file_path, content in list(context.related_files.items())[:3]:
                files_section += f"\nFile: {file_path}\n```python\n{content[:1000]}\n```\n"
        
        # Build main prompt
        prompt = f"""{system_prompt}

{style_section}

{patterns_section}

{files_section}

Task: {task_text}
"""
        
        # Add revision context if applicable
        if revision_number > 0 and critic_feedback:
            prompt += f"""

This is revision #{revision_number}. The previous attempt received the following feedback:

{critic_feedback}

Please address the feedback while maintaining functionality.
"""
        
        # Add output format instructions
        prompt += """

Output Format:
Generate code in markdown code blocks with file paths as headers.

For single file:
```python
# File: path/to/file.py
<code here>
```

For multiple files:
```python
# File: path/to/file1.py
<code here>
```

```python
# File: path/to/file2.py
<code here>
```

Include why-comments for complex logic. Ensure all imports are present.
"""
        
        logger.debug(
            "Prompt built",
            extra={
                "prompt_length": len(prompt),
                "has_patterns": len(context.similar_patterns) > 0,
                "has_files": len(context.related_files) > 0
            }
        )
        
        return prompt
    
    async def _parse_generated_code(
        self,
        llm_response: str,
        max_files: int = MAX_FILES_PER_TASK
    ) -> Dict[str, str]:
        """
        Parse LLM response for multiple code blocks.
        
        Extracts file paths from markdown headers and code content from blocks.
        Validates paths are within workspace boundaries.
        
        Args:
            llm_response: Raw response from LLM
            max_files: Maximum number of files to extract
        
        Returns:
            Dictionary mapping file path to code content
        """
        logger.debug(
            "Parsing generated code",
            extra={
                "response_length": len(llm_response),
                "max_files": max_files
            }
        )
        
        files = {}
        
        # Pattern to match code blocks with file headers
        # Matches: ```python\n# File: path/to/file.py\n<code>```
        pattern = r'```(?:python)?\s*\n#\s*File:\s*([^\n]+)\n(.*?)```'
        matches = re.findall(pattern, llm_response, re.DOTALL)
        
        workspace_path = Path(WORKSPACE_DIR).resolve()
        
        for file_path_str, code_content in matches[:max_files]:
            # Clean up file path
            file_path_str = file_path_str.strip()
            
            try:
                # Validate path is within workspace
                file_path = Path(file_path_str)
                
                # If relative, resolve against workspace
                if not file_path.is_absolute():
                    full_path = (workspace_path / file_path).resolve()
                else:
                    full_path = file_path.resolve()
                
                # Check if within workspace or .core
                allowed_bases = [
                    workspace_path,
                    Path.cwd().resolve(),
                    (Path.cwd() / '.core').resolve()
                ]
                
                is_within_bounds = any(
                    str(full_path).startswith(str(base)) for base in allowed_bases
                )
                
                if not is_within_bounds:
                    logger.warning(
                        "Generated file path outside workspace, skipping",
                        extra={"path": file_path_str}
                    )
                    continue
                
                # Store with relative path
                try:
                    relative_path = full_path.relative_to(Path.cwd())
                    files[str(relative_path)] = code_content.strip()
                except ValueError:
                    # If can't make relative, use as-is
                    files[file_path_str] = code_content.strip()
                
            except Exception as e:
                logger.error(
                    "Error processing file path",
                    extra={
                        "path": file_path_str,
                        "error": str(e)
                    }
                )
                continue
        
        logger.info(
            "Code parsing completed",
            extra={
                "files_extracted": len(files),
                "matches_found": len(matches)
            }
        )
        
        return files
    
    async def _detect_dependencies(
        self,
        code: str
    ) -> List[str]:
        """
        Detect required imports from generated code.
        
        Analyzes import statements and returns a list of dependencies.
        Organizes imports per PEP 8: stdlib, third-party, local.
        
        Args:
            code: Generated code to analyze
        
        Returns:
            List of import statements
        """
        logger.debug(
            "Detecting dependencies",
            extra={"code_length": len(code)}
        )
        
        imports = []
        
        # Extract import statements
        import_pattern = r'^(?:from\s+[\w.]+\s+)?import\s+[\w.,\s]+(?:\s+as\s+\w+)?'
        matches = re.findall(import_pattern, code, re.MULTILINE)
        
        imports.extend(matches)
        
        logger.debug(
            "Dependencies detected",
            extra={"import_count": len(imports)}
        )
        
        return imports
    
    async def _validate_why_comments(
        self,
        code: str,
        min_comment_density: float = 0.05
    ) -> tuple[bool, float]:
        """
        Validate that generated code includes why-comments for complex logic.
        
        Checks comment density and looks for explanatory comments (not just
        docstrings or type hints). Why-comments explain reasoning, not just
        what the code does.
        
        Args:
            code: Generated code to validate
            min_comment_density: Minimum ratio of comment lines to code lines
        
        Returns:
            Tuple of (is_valid, actual_density)
        """
        logger.debug(
            "Validating why-comments",
            extra={"code_length": len(code)}
        )
        
        lines = code.split('\n')
        code_lines = 0
        comment_lines = 0
        in_docstring = False
        docstring_delimiter = None
        
        for line in lines:
            stripped = line.strip()
            
            # Skip empty lines
            if not stripped:
                continue
            
            # Track docstrings (don't count as why-comments)
            if '"""' in stripped or "'''" in stripped:
                if not in_docstring:
                    in_docstring = True
                    docstring_delimiter = '"""' if '"""' in stripped else "'''"
                elif docstring_delimiter in stripped:
                    in_docstring = False
                    docstring_delimiter = None
                continue
            
            if in_docstring:
                continue
            
            # Count why-comments (lines starting with #)
            if stripped.startswith('#'):
                # Look for why-comment indicators
                why_indicators = ['why:', 'because', 'reason:', 'note:', 'important:']
                if any(indicator in stripped.lower() for indicator in why_indicators):
                    comment_lines += 1
                elif len(stripped) > 10:  # Substantial comment, likely explanatory
                    comment_lines += 1
            else:
                code_lines += 1
        
        # Calculate density
        if code_lines == 0:
            density = 0.0
        else:
            density = comment_lines / code_lines
        
        is_valid = density >= min_comment_density
        
        logger.info(
            "Why-comment validation completed",
            extra={
                "code_lines": code_lines,
                "comment_lines": comment_lines,
                "density": round(density, 3),
                "is_valid": is_valid,
                "min_required": min_comment_density
            }
        )
        
        return is_valid, density
    
    async def _add_missing_imports(
        self,
        code: str,
        detected_imports: List[str]
    ) -> str:
        """
        Add missing import statements to generated code.
        
        Analyzes code for undefined names and adds appropriate import statements
        at the top of the file. Organizes imports per PEP 8: stdlib, third-party, local.
        
        Args:
            code: Generated code to analyze
            detected_imports: List of import statements already detected
        
        Returns:
            Updated code with missing imports added
        """
        logger.debug(
            "Adding missing imports",
            extra={
                "code_length": len(code),
                "detected_imports": len(detected_imports)
            }
        )
        
        try:
            import ast
        except ImportError:
            logger.warning("ast module not available, skipping import insertion")
            return code
        
        # Parse code to find undefined names
        try:
            tree = ast.parse(code)
        except SyntaxError as e:
            logger.warning(
                "Failed to parse code for import detection",
                extra={"error": str(e)}
            )
            return code
        
        # Collect all names used in the code
        used_names = set()
        defined_names = set()
        
        for node in ast.walk(tree):
            # Track defined names (functions, classes, variables)
            if isinstance(node, ast.FunctionDef):
                defined_names.add(node.name)
            elif isinstance(node, ast.ClassDef):
                defined_names.add(node.name)
            elif isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        defined_names.add(target.id)
            
            # Track used names
            elif isinstance(node, ast.Name):
                used_names.add(node.id)
            elif isinstance(node, ast.Attribute):
                # For module.function calls, track the module
                if isinstance(node.value, ast.Name):
                    used_names.add(node.value.id)
        
        # Find undefined names (used but not defined)
        undefined_names = used_names - defined_names
        
        # Common stdlib modules and their typical usage patterns
        stdlib_modules = {
            'os': ['import os'],
            'sys': ['import sys'],
            'Path': ['from pathlib import Path'],
            'pathlib': ['import pathlib'],
            'asyncio': ['import asyncio'],
            'logging': ['import logging'],
            're': ['import re'],
            'json': ['import json'],
            'datetime': ['import datetime'],
            'time': ['import time'],
            'typing': ['import typing'],
            'Optional': ['from typing import Optional'],
            'List': ['from typing import List'],
            'Dict': ['from typing import Dict'],
            'Any': ['from typing import Any'],
            'Tuple': ['from typing import Tuple'],
            'Union': ['from typing import Union'],
        }
        
        # Common third-party modules
        third_party_modules = {
            'httpx': ['import httpx'],
            'pytest': ['import pytest'],
            'Mock': ['from unittest.mock import Mock'],
            'AsyncMock': ['from unittest.mock import AsyncMock'],
            'patch': ['from unittest.mock import patch'],
        }
        
        # Determine which imports are needed
        needed_imports = []
        
        for name in undefined_names:
            # Check stdlib
            if name in stdlib_modules:
                import_stmts = stdlib_modules[name]
                for import_stmt in import_stmts:
                    # Extract the actual import statement string
                    if import_stmt not in detected_imports and import_stmt not in needed_imports:
                        needed_imports.append(import_stmt)
            
            # Check third-party
            elif name in third_party_modules:
                import_stmts = third_party_modules[name]
                for import_stmt in import_stmts:
                    # Extract the actual import statement string
                    if import_stmt not in detected_imports and import_stmt not in needed_imports:
                        needed_imports.append(import_stmt)
        
        # If no new imports needed, return original code
        if not needed_imports:
            logger.debug("No missing imports detected")
            return code
        
        # Organize imports per PEP 8: stdlib, third-party, local
        stdlib_imports = []
        third_party_imports = []
        
        for import_stmt in needed_imports:
            # Determine if stdlib or third-party based on module name
            module_name = import_stmt.split()[1] if 'import' in import_stmt else ''
            
            if module_name in stdlib_modules:
                stdlib_imports.append(import_stmt)
            else:
                third_party_imports.append(import_stmt)
        
        # Build import section
        import_lines = []
        
        if stdlib_imports:
            import_lines.extend(sorted(stdlib_imports))
        
        if third_party_imports:
            if stdlib_imports:
                import_lines.append('')  # Blank line between groups
            import_lines.extend(sorted(third_party_imports))
        
        # Find where to insert imports (after module docstring if present)
        lines = code.split('\n')
        insert_index = None
        in_docstring = False
        docstring_found = False
        
        for i, line in enumerate(lines):
            stripped = line.strip()
            
            # Check for module docstring at start
            if i == 0 and (stripped.startswith('"""') or stripped.startswith("'''")):
                in_docstring = True
                docstring_found = True
                if stripped.count('"""') == 2 or stripped.count("'''") == 2:
                    # Single-line docstring
                    insert_index = i + 1
                    break
                continue
            
            if in_docstring:
                if '"""' in stripped or "'''" in stripped:
                    insert_index = i + 1
                    break
                continue
            
            # If we find an import or code, insert before it
            if stripped and not stripped.startswith('#'):
                if not docstring_found:
                    # No docstring found, insert at very top
                    insert_index = 0
                else:
                    insert_index = i
                break
        
        # If we never found a good insertion point, default to top
        if insert_index is None:
            insert_index = 0
        
        # Insert imports
        if insert_index == 0:
            # No docstring, insert at top
            updated_code = '\n'.join(import_lines) + '\n\n' + code
        else:
            # Insert after docstring
            updated_code = '\n'.join(lines[:insert_index]) + '\n\n' + '\n'.join(import_lines) + '\n\n' + '\n'.join(lines[insert_index:])
        
        logger.info(
            "Missing imports added",
            extra={
                "imports_added": len(needed_imports),
                "stdlib_imports": len(stdlib_imports),
                "third_party_imports": len(third_party_imports)
            }
        )
        
        return updated_code
