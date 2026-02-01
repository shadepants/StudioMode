"""
Documentation Agent for Kiro Parallel Subagents.

This module provides the DocumentationAgent class that creates and updates
documentation including docstrings, README files, and guides. It follows
Google-style docstring conventions and validates documentation format.

Requirements:
- 3.5: Documentation_Agent creates/updates documentation following project conventions
"""

import re
import ast
from typing import List, Dict, Any, Optional, Set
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


class DocumentationAgent(SpecializedSubagent):
    """
    Creates and updates documentation.
    
    This agent specializes in creating comprehensive documentation by:
    - Generating Python docstrings following Google style
    - Updating README files with new features and changes
    - Creating user guides and API documentation
    - Validating documentation format and completeness
    - Following project documentation conventions
    
    Attributes:
        Inherits all attributes from SpecializedSubagent
    
    Validates:
        Requirements 3.5
    """
    
    def __init__(self, *args, **kwargs):
        """
        Initialize the DocumentationAgent.
        
        Args:
            *args: Positional arguments passed to SpecializedSubagent
            **kwargs: Keyword arguments passed to SpecializedSubagent
        """
        # Force specialization to "documentation"
        kwargs['specialization'] = 'documentation'
        super().__init__(*args, **kwargs)
        
        self.logger.info("DocumentationAgent initialized")
    
    async def _execute_task_logic(self, task: Task) -> List[str]:
        """
        Create or update documentation.
        
        This method implements the core logic for documentation generation:
        1. Analyze what needs to be documented
        2. Identify documentation type (docstrings, README, guides)
        3. Generate appropriate documentation using template engine
        4. Validate documentation format
        5. Write documentation files
        
        Args:
            task: Task to execute
        
        Returns:
            List of file paths that were modified (documentation files)
        
        Raises:
            ValueError: If documentation generation or validation fails
        
        Validates:
            Requirements 3.5
        """
        self.logger.info(f"Executing documentation task: {task.description}")
        
        if not self.template_engine:
            raise ValueError("Template engine is required for DocumentationAgent")
        
        # Step 1: Analyze what needs to be documented
        await self.report_progress("Analyzing documentation requirements", 0.2)
        doc_analysis = await self._analyze_documentation_needs(task)
        
        # Step 2: Generate documentation based on type
        await self.report_progress("Generating documentation", 0.5)
        generated_docs = await self._generate_documentation(task, doc_analysis)
        
        # Step 3: Validate documentation format
        await self.report_progress("Validating documentation", 0.7)
        validation_errors = self._validate_documentation(generated_docs, doc_analysis)
        
        if validation_errors:
            error_msg = f"Documentation validation failed: {'; '.join(validation_errors)}"
            self.logger.error(error_msg)
            raise ValueError(error_msg)
        
        # Step 4: Write documentation files
        await self.report_progress("Writing documentation files", 0.9)
        files_modified = await self._write_documentation_files(task, generated_docs)
        
        self.logger.info(
            f"Documentation complete, modified {len(files_modified)} file(s)"
        )
        
        return files_modified
    
    async def _analyze_documentation_needs(self, task: Task) -> Dict[str, Any]:
        """
        Analyze what documentation needs to be created or updated.
        
        This method examines the task to determine:
        - What type of documentation is needed (docstrings, README, guides)
        - What code needs to be documented
        - What changes need to be reflected in documentation
        
        Args:
            task: Task containing documentation requirements
        
        Returns:
            Dictionary containing documentation analysis results
        """
        analysis = {
            'description': task.description,
            'doc_types': set(),
            'source_files': [],
            'readme_files': [],
            'guide_files': [],
            'code_content': {},
            'changes': []
        }
        
        # Analyze task description to determine documentation types
        desc_lower = task.description.lower()
        
        if 'docstring' in desc_lower or 'document code' in desc_lower:
            analysis['doc_types'].add('docstrings')
        
        if 'readme' in desc_lower:
            analysis['doc_types'].add('readme')
        
        if 'guide' in desc_lower or 'tutorial' in desc_lower:
            analysis['doc_types'].add('guide')
        
        # If no specific type mentioned, infer from files
        if not analysis['doc_types']:
            for file_path in task.files:
                if 'README' in file_path:
                    analysis['doc_types'].add('readme')
                elif file_path.endswith('.md'):
                    analysis['doc_types'].add('guide')
                elif file_path.endswith('.py'):
                    analysis['doc_types'].add('docstrings')
        
        # Categorize files
        for file_path in task.files:
            if 'README' in file_path:
                analysis['readme_files'].append(file_path)
            elif file_path.endswith('.md'):
                analysis['guide_files'].append(file_path)
            elif file_path.endswith('.py'):
                analysis['source_files'].append(file_path)
        
        # Load source file content for docstring generation
        for source_file in analysis['source_files']:
            try:
                # Use injected filesystem adapter
                if await self.filesystem.file_exists(source_file):
                    content = await self.filesystem.read_file(source_file)
                    analysis['code_content'][source_file] = content
                    self.logger.debug(f"Loaded source file: {source_file}")
                else:
                    self.logger.warning(f"Source file not found: {source_file}")
                    analysis['code_content'][source_file] = ""
            except Exception as e:
                self.logger.error(f"Error loading source file {source_file}: {e}")
                analysis['code_content'][source_file] = ""
        
        # Extract changes from task description
        # Look for patterns like "Added X", "Implemented Y", "Fixed Z"
        change_patterns = [
            r'(?:added|implemented|created|built)\s+([^.]+)',
            r'(?:fixed|resolved|corrected)\s+([^.]+)',
            r'(?:updated|modified|changed)\s+([^.]+)',
            r'(?:removed|deleted)\s+([^.]+)'
        ]
        
        for pattern in change_patterns:
            matches = re.finditer(pattern, desc_lower, re.IGNORECASE)
            for match in matches:
                analysis['changes'].append(match.group(0))
        
        self.logger.debug(
            f"Documentation analysis: types={analysis['doc_types']}, "
            f"source_files={len(analysis['source_files'])}, "
            f"readme_files={len(analysis['readme_files'])}, "
            f"guide_files={len(analysis['guide_files'])}"
        )
        
        return analysis
    
    async def _generate_documentation(
        self,
        task: Task,
        doc_analysis: Dict[str, Any]
    ) -> Dict[str, str]:
        """
        Generate documentation based on analysis using template engine.
        
        Args:
            task: Task being executed
            doc_analysis: Analysis results
        
        Returns:
            Dictionary mapping file paths to generated documentation
        """
        generated_docs = {}
        
        context = {
            **self.context,
            **doc_analysis
        }
        
        # Generate docstrings for source files
        if 'docstrings' in doc_analysis['doc_types']:
            for source_file, code in doc_analysis['code_content'].items():
                if not code:
                    continue
                
                doc_code = await self.template_engine.generate_documentation(
                    code=code,
                    context=context,
                    doc_type="docstring"
                )
                generated_docs[source_file] = doc_code
        
        # Generate README updates
        if 'readme' in doc_analysis['doc_types']:
            for readme_file in doc_analysis['readme_files']:
                # Read existing content if available
                existing_content = ""
                if await self.filesystem.file_exists(readme_file):
                    existing_content = await self.filesystem.read_file(readme_file)
                
                # Update context with existing content
                file_context = {**context, "existing_content": existing_content}
                
                readme_content = await self.template_engine.generate_documentation(
                    code=existing_content, # Pass existing content as "code"
                    context=file_context,
                    doc_type="readme"
                )
                generated_docs[readme_file] = readme_content
            
            # If no README files but needed, generate one
            if not doc_analysis['readme_files'] and doc_analysis['changes']:
                readme_content = await self.template_engine.generate_documentation(
                    code="",
                    context=context,
                    doc_type="readme"
                )
                generated_docs["README.md"] = readme_content
        
        # Generate guides
        if 'guide' in doc_analysis['doc_types']:
            for guide_file in doc_analysis['guide_files']:
                guide_content = await self.template_engine.generate_documentation(
                    code="",
                    context={**context, "guide_title": Path(guide_file).stem},
                    doc_type="guide"
                )
                generated_docs[guide_file] = guide_content
        
        return generated_docs
    
    def _validate_documentation(
        self,
        generated_docs: Dict[str, str],
        doc_analysis: Dict[str, Any]
    ) -> List[str]:
        """
        Validate documentation format and completeness.
        
        Args:
            generated_docs: Generated documentation
            doc_analysis: Documentation analysis results
        
        Returns:
            List of validation errors
        """
        errors = []
        
        for file_path, content in generated_docs.items():
            # Validate based on file type
            if file_path.endswith('.py'):
                # Validate Python docstrings
                docstring_errors = self._validate_docstrings(content, file_path)
                errors.extend(docstring_errors)
            
            elif 'README' in file_path:
                # Validate README format
                readme_errors = self._validate_readme(content, file_path)
                errors.extend(readme_errors)
            
            elif file_path.endswith('.md'):
                # Validate Markdown format
                markdown_errors = self._validate_markdown(content, file_path)
                errors.extend(markdown_errors)
        
        return errors
    
    def _validate_docstrings(self, code: str, file_path: str) -> List[str]:
        """
        Validate Python docstrings follow Google style.
        
        Args:
            code: Python code to validate
            file_path: Path to the file
        
        Returns:
            List of validation errors
        """
        errors = []
        
        try:
            tree = ast.parse(code)
            
            # Check for module docstring
            has_module_docstring = (
                tree.body and
                isinstance(tree.body[0], ast.Expr) and
                isinstance(tree.body[0].value, ast.Constant) and
                isinstance(tree.body[0].value.value, str)
            )
            
            if not has_module_docstring:
                errors.append(f"{file_path}: Missing module docstring")
            
            # Check classes and functions for docstrings
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    # Skip private items
                    if node.name.startswith('_') and node.name != '__init__':
                        continue
                    
                    has_docstring = (
                        node.body and
                        isinstance(node.body[0], ast.Expr) and
                        isinstance(node.body[0].value, ast.Constant) and
                        isinstance(node.body[0].value.value, str)
                    )
                    
                    if not has_docstring:
                        item_type = 'class' if isinstance(node, ast.ClassDef) else 'function'
                        errors.append(
                            f"{file_path}: {item_type} '{node.name}' missing docstring"
                        )
        
        except SyntaxError:
            errors.append(f"{file_path}: Syntax error in code")
        
        return errors
    
    def _validate_readme(self, content: str, file_path: str) -> List[str]:
        """
        Validate README format and completeness.
        
        Args:
            content: README content
            file_path: Path to the README file
        
        Returns:
            List of validation errors
        """
        errors = []
        
        # Check for title (# heading)
        if not re.search(r'^#\s+.+', content, re.MULTILINE):
            errors.append(f"{file_path}: Missing title (# heading)")
        
        # Check for required sections (at least some content)
        if len(content.strip()) < 50:
            errors.append(f"{file_path}: README content too short (< 50 characters)")
        
        return errors
    
    def _validate_markdown(self, content: str, file_path: str) -> List[str]:
        """
        Validate Markdown format.
        
        Args:
            content: Markdown content
            file_path: Path to the Markdown file
        
        Returns:
            List of validation errors
        """
        errors = []
        
        # Check for title
        if not re.search(r'^#\s+.+', content, re.MULTILINE):
            errors.append(f"{file_path}: Missing title (# heading)")
        
        # Check for minimum content
        if len(content.strip()) < 100:
            errors.append(f"{file_path}: Content too short (< 100 characters)")
        
        return errors
    
    async def _write_documentation_files(
        self,
        task: Task,
        generated_docs: Dict[str, str]
    ) -> List[str]:
        """
        Write generated documentation to files using filesystem adapter.
        
        Args:
            task: Task being executed
            generated_docs: Dictionary mapping file paths to documentation
        
        Returns:
            List of file paths that were modified
        """
        files_modified = []
        
        for file_path, content in generated_docs.items():
            self.logger.info(f"Writing {len(content)} bytes to {file_path}")
            
            try:
                # Use injected filesystem adapter
                if await self.filesystem.file_exists(file_path):
                    await self.filesystem.modify_file(file_path, "", content) # Replace entire content
                else:
                    await self.filesystem.write_file(file_path, content)
                
                files_modified.append(file_path)
            except Exception as e:
                self.logger.error(f"Error writing file {file_path}: {e}")
        
        return files_modified
    
    async def _validate_results(
        self,
        task: Task,
        files_modified: List[str]
    ) -> List[str]:
        """
        Validate documentation results.
        
        Args:
            task: Task that was executed
            files_modified: List of files that were modified
        
        Returns:
            List of validation error messages
        """
        # Start with base class validation
        errors = await super()._validate_results(task, files_modified)
        
        # Add documentation-specific validation
        if not files_modified:
            errors.append("No documentation files were generated")
        
        return errors
