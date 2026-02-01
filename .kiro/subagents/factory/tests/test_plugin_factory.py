"""Tests for plugin factory pattern."""

import pytest
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from factory.plugin_factory import (
    PluginFactory,
    PluginRegistry,
    register_plugin,
    get_plugin_factory,
    list_plugins,
    clear_registry
)


class MockPluginFactory(PluginFactory):
    """Mock factory for testing."""
    
    def create_context_provider(self, **kwargs):
        return "mock_context"
    
    def create_filesystem_adapter(self, **kwargs):
        return "mock_filesystem"
    
    def create_template_engine(self, **kwargs):
        return "mock_template"
    
    def get_plugin_name(self) -> str:
        return "mock"


@pytest.fixture(autouse=True)
def clear_global_registry():
    """Clear global registry before and after each test."""
    clear_registry()
    yield
    clear_registry()


def test_register_plugin():
    """Test registering a plugin."""
    register_plugin("mock", MockPluginFactory)
    assert "mock" in list_plugins()


def test_get_plugin_factory():
    """Test getting factory instance."""
    register_plugin("mock", MockPluginFactory)
    factory = get_plugin_factory("mock")
    assert isinstance(factory, MockPluginFactory)


def test_factory_creates_adapters():
    """Test that factory can create adapters."""
    factory = MockPluginFactory()
    assert factory.create_context_provider() == "mock_context"
    assert factory.create_filesystem_adapter() == "mock_filesystem"
    assert factory.create_template_engine() == "mock_template"
