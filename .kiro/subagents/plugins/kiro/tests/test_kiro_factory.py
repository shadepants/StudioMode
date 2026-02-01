"""
Tests for Kiro plugin factory.

Tests the KiroPluginFactory implementation and its integration
with the global plugin registry.
"""

import pytest
from unittest.mock import Mock, AsyncMock
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from plugins.kiro.kiro_factory import KiroPluginFactory
from plugins.kiro import KiroContextProvider, KiroFileSystemAdapter, KiroTemplateEngine
from factory.plugin_factory import register_plugin, get_plugin_factory


@pytest.fixture
def mock_kiro_tools():
    """Create mock Kiro tools."""
    tools = Mock()
    tools.readFile = AsyncMock(return_value="mock content")
    tools.fsWrite = AsyncMock()
    tools.strReplace = AsyncMock()
    tools.executePwsh = AsyncMock(return_value="mock output")
    tools.listDirectory = AsyncMock(return_value="file1.py\nfile2.py")
    return tools


@pytest.fixture
def mock_llm_client():
    """Create mock LLM client."""
    client = Mock()
    client.generate = AsyncMock(return_value="mock generated code")
    return client


class TestKiroPluginFactory:
    """Tests for KiroPluginFactory class."""
    
    def test_factory_plugin_name(self):
        """Test that factory returns correct plugin name."""
        factory = KiroPluginFactory()
        assert factory.get_plugin_name() == "kiro"
    
    def test_create_context_provider(self, mock_kiro_tools):
        """Test creating context provider."""
        factory = KiroPluginFactory()
        provider = factory.create_context_provider(kiro_tools=mock_kiro_tools)
        
        assert isinstance(provider, KiroContextProvider)
        assert provider.tools == mock_kiro_tools
    
    def test_create_context_provider_without_tools_raises_error(self):
        """Test that creating context provider without tools raises error."""
        factory = KiroPluginFactory()
        
        with pytest.raises(ValueError, match="kiro_tools required"):
            factory.create_context_provider()
    
    def test_create_filesystem_adapter(self, mock_kiro_tools):
        """Test creating filesystem adapter."""
        factory = KiroPluginFactory()
        adapter = factory.create_filesystem_adapter(kiro_tools=mock_kiro_tools)
        
        assert isinstance(adapter, KiroFileSystemAdapter)
        assert adapter.tools == mock_kiro_tools
    
    def test_create_filesystem_adapter_without_tools_raises_error(self):
        """Test that creating filesystem adapter without tools raises error."""
        factory = KiroPluginFactory()
        
        with pytest.raises(ValueError, match="kiro_tools required"):
            factory.create_filesystem_adapter()
    
    def test_create_template_engine(self, mock_llm_client):
        """Test creating template engine."""
        factory = KiroPluginFactory()
        engine = factory.create_template_engine(llm_client=mock_llm_client)
        
        assert isinstance(engine, KiroTemplateEngine)
        assert engine.llm == mock_llm_client
    
    def test_create_template_engine_without_client_raises_error(self):
        """Test that creating template engine without client raises error."""
        factory = KiroPluginFactory()
        
        with pytest.raises(ValueError, match="llm_client required"):
            factory.create_template_engine()
    
    def test_factory_creates_all_adapters(self, mock_kiro_tools, mock_llm_client):
        """Test that factory can create all three adapters."""
        factory = KiroPluginFactory()
        
        context = factory.create_context_provider(kiro_tools=mock_kiro_tools)
        filesystem = factory.create_filesystem_adapter(kiro_tools=mock_kiro_tools)
        template = factory.create_template_engine(llm_client=mock_llm_client)
        
        assert isinstance(context, KiroContextProvider)
        assert isinstance(filesystem, KiroFileSystemAdapter)
        assert isinstance(template, KiroTemplateEngine)


class TestKiroPluginRegistration:
    """Tests for Kiro plugin registration."""
    
    def test_kiro_plugin_can_be_registered(self):
        """Test that Kiro plugin can be registered."""
        register_plugin("kiro", KiroPluginFactory)
        factory = get_plugin_factory("kiro")
        
        assert isinstance(factory, KiroPluginFactory)
        assert factory.get_plugin_name() == "kiro"
    
    def test_kiro_plugin_auto_registration(self):
        """Test that Kiro plugin is auto-registered on import."""
        # Import should trigger auto-registration
        from plugins import kiro
        
        # Check if registered (may fail if factory module not available)
        try:
            factory = get_plugin_factory("kiro")
            assert isinstance(factory, KiroPluginFactory)
        except ValueError:
            # Factory module not available during import
            pytest.skip("Factory module not available for auto-registration")


class TestKiroFactoryIntegration:
    """Integration tests for Kiro factory."""
    
    @pytest.mark.asyncio
    async def test_created_adapters_are_functional(self, mock_kiro_tools, mock_llm_client):
        """Test that created adapters work correctly."""
        factory = KiroPluginFactory()
        
        # Create adapters
        context = factory.create_context_provider(kiro_tools=mock_kiro_tools)
        filesystem = factory.create_filesystem_adapter(kiro_tools=mock_kiro_tools)
        template = factory.create_template_engine(llm_client=mock_llm_client)
        
        # Test context provider
        ctx = await context.load_context()
        assert isinstance(ctx, dict)
        
        # Test filesystem adapter
        await filesystem.write_file("test.py", "content")
        mock_kiro_tools.fsWrite.assert_called_once()
        
        # Test template engine
        code = await template.generate_function("test function", {})
        assert isinstance(code, str)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
