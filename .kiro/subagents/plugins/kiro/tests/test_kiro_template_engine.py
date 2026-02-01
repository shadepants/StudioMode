"""
Tests for KiroTemplateEngine.

This module tests the Kiro template engine implementation to ensure it
correctly generates code using LLM and validates against rules.
"""

import pytest
from plugins.kiro.kiro_template_engine import KiroTemplateEngine


class TestKiroTemplateEngine:
    """Test suite for KiroTemplateEngine."""
    
    @pytest.mark.asyncio
    async def test_generate_service(self, mock_llm_client, sample_context):
        """Test generating service code."""
        mock_llm_client.generate.return_value = """
from .core.services.base_service import BaseAgentService

class AuthService(BaseAgentService):
    async def login(self, username: str, password: str) -> bool:
        '''Authenticate user.'''
        pass
"""
        
        engine = KiroTemplateEngine(mock_llm_client)
        code = await engine.generate_service(
            "Create authentication service",
            sample_context
        )
        
        # Verify LLM was called
        mock_llm_client.generate.assert_called_once()
        
        # Verify generated code contains expected patterns
        assert "BaseAgentService" in code
        assert "async def" in code
    
    @pytest.mark.asyncio
    async def test_generate_function_async(self, mock_llm_client, sample_context):
        """Test generating async function."""
        mock_llm_client.generate.return_value = """
async def process_data(data: dict) -> dict:
    '''Process data asynchronously.'''
    return data
"""
        
        engine = KiroTemplateEngine(mock_llm_client)
        code = await engine.generate_function(
            "Process data",
            sample_context,
            function_type="async"
        )
        
        # Verify async function was generated
        assert "async def" in code
        mock_llm_client.generate.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_generate_function_sync(self, mock_llm_client, sample_context):
        """Test generating sync function."""
        mock_llm_client.generate.return_value = """
def calculate(x: int, y: int) -> int:
    '''Calculate sum.'''
    return x + y
"""
        
        engine = KiroTemplateEngine(mock_llm_client)
        code = await engine.generate_function(
            "Calculate sum",
            sample_context,
            function_type="sync"
        )
        
        # Verify sync function was generated
        assert "def calculate" in code
        mock_llm_client.generate.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_generate_test(self, mock_llm_client, sample_context):
        """Test generating test code."""
        mock_llm_client.generate.return_value = """
import pytest

@pytest.mark.asyncio
async def test_auth_service():
    '''Test authentication service.'''
    service = AuthService()
    result = await service.login("user", "pass")
    assert isinstance(result, bool)
"""
        
        engine = KiroTemplateEngine(mock_llm_client)
        code = await engine.generate_test(
            "class AuthService: pass",
            sample_context,
            test_type="unit"
        )
        
        # Verify test code was generated
        assert "pytest" in code
        assert "@pytest.mark.asyncio" in code
        mock_llm_client.generate.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_generate_documentation(self, mock_llm_client, sample_context):
        """Test generating documentation."""
        mock_llm_client.generate.return_value = """
'''
Process user authentication.

Args:
    username: User's username
    password: User's password

Returns:
    True if authentication successful, False otherwise

Raises:
    ValueError: If username or password is empty
'''
"""
        
        engine = KiroTemplateEngine(mock_llm_client)
        doc = await engine.generate_documentation(
            "async def login(username, password): pass",
            sample_context,
            doc_type="docstring"
        )
        
        # Verify documentation was generated
        assert "Args:" in doc
        assert "Returns:" in doc
        mock_llm_client.generate.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_validate_generated_code_valid(self, mock_llm_client, sample_validation_rules):
        """Test validating code that passes all rules."""
        code = """
from .core.config.settings import MEMORY_SERVER_URL
from .core.services.base_service import BaseAgentService

class MyService(BaseAgentService):
    async def process(self):
        client = AsyncMemoryClient()
        pass
"""
        
        engine = KiroTemplateEngine(mock_llm_client)
        is_valid, errors = await engine.validate_generated_code(code, sample_validation_rules)
        
        # Verify code is valid
        assert is_valid is True
        assert len(errors) == 0
    
    @pytest.mark.asyncio
    async def test_validate_generated_code_missing_async(self, mock_llm_client):
        """Test validating code that's missing async."""
        code = """
def process():
    pass
"""
        
        rules = {"async_required": True}
        
        engine = KiroTemplateEngine(mock_llm_client)
        is_valid, errors = await engine.validate_generated_code(code, rules)
        
        # Verify validation failed
        assert is_valid is False
        assert len(errors) > 0
        assert any("async" in error.lower() for error in errors)
    
    @pytest.mark.asyncio
    async def test_validate_generated_code_missing_import(self, mock_llm_client):
        """Test validating code with missing required import."""
        code = """
class MyService:
    pass
"""
        
        rules = {
            "required_imports": ["from .core.config.settings import"]
        }
        
        engine = KiroTemplateEngine(mock_llm_client)
        is_valid, errors = await engine.validate_generated_code(code, rules)
        
        # Verify validation failed
        assert is_valid is False
        assert len(errors) > 0
        assert any("import" in error.lower() for error in errors)
    
    @pytest.mark.asyncio
    async def test_validate_generated_code_forbidden_import(self, mock_llm_client):
        """Test validating code with forbidden import."""
        code = """
import os.environ

def get_config():
    return os.environ.get('KEY')
"""
        
        rules = {
            "forbidden_imports": ["import os.environ"]
        }
        
        engine = KiroTemplateEngine(mock_llm_client)
        is_valid, errors = await engine.validate_generated_code(code, rules)
        
        # Verify validation failed
        assert is_valid is False
        assert len(errors) > 0
        assert any("forbidden" in error.lower() for error in errors)
    
    @pytest.mark.asyncio
    async def test_validate_generated_code_missing_base_class(self, mock_llm_client):
        """Test validating code missing required base class."""
        code = """
class MyService:
    pass
"""
        
        rules = {
            "required_base_class": "BaseAgentService"
        }
        
        engine = KiroTemplateEngine(mock_llm_client)
        is_valid, errors = await engine.validate_generated_code(code, rules)
        
        # Verify validation failed
        assert is_valid is False
        assert len(errors) > 0
        assert any("BaseAgentService" in error for error in errors)
    
    @pytest.mark.asyncio
    async def test_template_engine_interface_compliance(self, mock_llm_client):
        """Test that KiroTemplateEngine implements TemplateEngine interface correctly."""
        engine = KiroTemplateEngine(mock_llm_client)
        
        # Test that all required methods exist and are callable
        assert hasattr(engine, 'generate_service')
        assert hasattr(engine, 'generate_function')
        assert hasattr(engine, 'generate_test')
        assert hasattr(engine, 'generate_documentation')
        assert hasattr(engine, 'validate_generated_code')
        
        # Test that methods are async
        import inspect
        assert inspect.iscoroutinefunction(engine.generate_service)
        assert inspect.iscoroutinefunction(engine.generate_function)
        assert inspect.iscoroutinefunction(engine.generate_test)
        assert inspect.iscoroutinefunction(engine.generate_documentation)
        assert inspect.iscoroutinefunction(engine.validate_generated_code)
