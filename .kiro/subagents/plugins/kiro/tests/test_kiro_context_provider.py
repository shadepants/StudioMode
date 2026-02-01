"""
Tests for KiroContextProvider.

This module tests the Kiro context provider implementation to ensure it
correctly loads context from steering files and provides validation rules.
"""

import pytest
from plugins.kiro.kiro_context_provider import KiroContextProvider


class TestKiroContextProvider:
    """Test suite for KiroContextProvider."""
    
    @pytest.mark.asyncio
    async def test_load_context_success(self, mock_kiro_tools):
        """Test successful context loading from steering files."""
        # Configure mock to return different content for each file
        async def mock_read_file(path, explanation):
            if "tech.md" in path:
                return "Python 3.10+, FastAPI"
            elif "structure.md" in path:
                return "Core in .core/"
            elif "Python-Conventions.md" in path:
                return "Use async/await"
            elif "product.md" in path:
                return "Studio Mode system"
            return ""
        
        mock_kiro_tools.readFile.side_effect = mock_read_file
        
        # Create provider and load context
        provider = KiroContextProvider(mock_kiro_tools)
        context = await provider.load_context()
        
        # Verify context was loaded
        assert "tech" in context
        assert "structure" in context
        assert "conventions" in context
        assert "product" in context
        
        assert "Python 3.10+" in context["tech"]
        assert "Core in .core/" in context["structure"]
        assert "async/await" in context["conventions"]
        assert "Studio Mode" in context["product"]
        
        # Verify readFile was called for each steering file
        assert mock_kiro_tools.readFile.call_count == 4
    
    @pytest.mark.asyncio
    async def test_load_context_missing_file(self, mock_kiro_tools):
        """Test context loading when some files are missing."""
        # Configure mock to raise FileNotFoundError for some files
        async def mock_read_file(path, explanation):
            if "tech.md" in path:
                return "Python 3.10+"
            else:
                raise FileNotFoundError(f"File not found: {path}")
        
        mock_kiro_tools.readFile.side_effect = mock_read_file
        
        # Create provider and load context
        provider = KiroContextProvider(mock_kiro_tools)
        context = await provider.load_context()
        
        # Verify context was loaded with empty strings for missing files
        assert "tech" in context
        assert "Python 3.10+" in context["tech"]
        
        # Missing files should have empty content
        assert context["structure"] == ""
        assert context["conventions"] == ""
        assert context["product"] == ""
    
    def test_get_validation_rules(self, mock_kiro_tools):
        """Test getting validation rules."""
        provider = KiroContextProvider(mock_kiro_tools)
        rules = provider.get_validation_rules()
        
        # Verify required fields are present
        assert "required_imports" in rules
        assert "forbidden_imports" in rules
        assert "required_base_class" in rules
        assert "async_required" in rules
        
        # Verify specific rules
        assert "from .core.config.settings import" in rules["required_imports"]
        assert "BaseAgentService" == rules["required_base_class"]
        assert rules["async_required"] is True
    
    def test_get_template_config(self, mock_kiro_tools):
        """Test getting template configuration."""
        provider = KiroContextProvider(mock_kiro_tools)
        config = provider.get_template_config()
        
        # Verify required fields are present
        assert "service_template" in config
        assert "test_framework" in config
        assert "test_style" in config
        assert "doc_style" in config
        
        # Verify specific config values
        assert config["service_template"] == "studio_mode"
        assert config["test_framework"] == "pytest"
        assert config["test_style"] == "property_based"
        assert config["doc_style"] == "google"
    
    @pytest.mark.asyncio
    async def test_context_provider_interface_compliance(self, mock_kiro_tools):
        """Test that KiroContextProvider implements ContextProvider interface correctly."""
        provider = KiroContextProvider(mock_kiro_tools)
        
        # Test that all required methods exist and are callable
        assert hasattr(provider, 'load_context')
        assert hasattr(provider, 'get_validation_rules')
        assert hasattr(provider, 'get_template_config')
        
        # Test that methods return correct types
        context = await provider.load_context()
        assert isinstance(context, dict)
        
        rules = provider.get_validation_rules()
        assert isinstance(rules, dict)
        
        config = provider.get_template_config()
        assert isinstance(config, dict)
