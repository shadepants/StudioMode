"""
Studio Template Engine Implementation.

This module implements the TemplateEngine interface for Studio Mode,
using LLM-based code generation with Studio-specific prompts and patterns.
"""

from typing import Dict, Any, Optional, List, Tuple
from core.interfaces.template_engine import TemplateEngine

class StudioTemplateEngine(TemplateEngine):
    """
    Template engine for Studio Mode.
    
    Uses LLM for code generation with Studio Mode patterns.
    """
    
    def __init__(self, llm_client):
        """
        Initialize with LLM client.
        
        Args:
            llm_client: Client for LLM generation
        """
        self.llm_client = llm_client
    
    async def generate_service(
        self,
        description: str,
        context: Dict[str, Any]
    ) -> str:
        """Generate service code."""
        prompt = f"""
Generate a Python service class based on this description:
{description}

Context:
{context}

Use Studio Mode patterns and conventions.
Inherit from BaseAgentService.
"""
        return await self.llm_client.generate(prompt)
    
    async def generate_function(
        self,
        description: str,
        context: Dict[str, Any],
        function_type: str = "sync"
    ) -> str:
        """Generate function code."""
        prompt = f"""
Generate a Python {function_type} function:
{description}

Context:
{context}
"""
        return await self.llm_client.generate(prompt)
    
    async def generate_test(
        self,
        code: str,
        context: Dict[str, Any],
        test_type: str = "unit"
    ) -> str:
        """Generate test code."""
        prompt = f"""
Generate {test_type} tests for this code:
{code}

Context:
{context}
"""
        return await self.llm_client.generate(prompt)
    
    async def generate_documentation(
        self,
        code: str,
        context: Dict[str, Any],
        doc_type: str = "docstring"
    ) -> str:
        """Generate documentation."""
        prompt = f"""
Generate {doc_type} documentation for:
{code}

Context:
{context}
"""
        return await self.llm_client.generate(prompt)
    
    async def validate_generated_code(
        self,
        code: str,
        validation_rules: Dict[str, Any]
    ) -> Tuple[bool, List[str]]:
        """
        Validate generated code.
        
        Args:
            code: Generated code
            validation_rules: Rules to validate against
            
        Returns:
            Tuple of (is_valid, list of errors)
        """
        errors = []
        
        # Basic validation
        if not code or len(code) < 10:
            errors.append("Generated code is too short")
            
        # Check required base class if specified
        required_base = validation_rules.get("required_base_class")
        if required_base and "class " in code and required_base not in code:
            errors.append(f"Missing required base class: {required_base}")
        
        return len(errors) == 0, errors
