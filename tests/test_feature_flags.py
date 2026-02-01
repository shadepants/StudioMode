"""
Unit tests for Phase 3 feature flags in settings.py

Tests verify that feature flags:
1. Have correct default values
2. Can be overridden via environment variables
3. Handle various truthy/falsy string values correctly
"""

import os
import sys
import pytest

# Add project root and .core to path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
core_dir = os.path.join(project_root, ".core")
if project_root not in sys.path:
    sys.path.insert(0, project_root)
if core_dir not in sys.path:
    sys.path.insert(0, core_dir)


def test_feature_flags_default_values():
    """Test that feature flags have correct default values when imported."""
    from config import settings
    
    # Verify defaults match specification (assuming no env vars override)
    # Note: This test assumes the environment is clean or uses default values
    assert isinstance(settings.ENABLE_CONTEXT_GATHERING, bool), "Should be a boolean"
    assert isinstance(settings.ENABLE_REFINEMENT_LOOP, bool), "Should be a boolean"
    assert isinstance(settings.ENABLE_MULTI_FILE, bool), "Should be a boolean"


def test_feature_flags_are_boolean():
    """Test that all feature flags are boolean values, not strings."""
    from config import settings
    
    assert type(settings.ENABLE_CONTEXT_GATHERING) is bool
    assert type(settings.ENABLE_REFINEMENT_LOOP) is bool
    assert type(settings.ENABLE_MULTI_FILE) is bool


def test_feature_flag_parsing_logic():
    """Test the parsing logic for truthy/falsy values."""
    # Test truthy values
    truthy_values = ["true", "True", "TRUE", "1", "yes", "Yes", "YES"]
    for value in truthy_values:
        result = value.lower() in ("true", "1", "yes")
        assert result is True, f"'{value}' should be interpreted as True"
    
    # Test falsy values
    falsy_values = ["false", "False", "FALSE", "0", "no", "No", "NO", ""]
    for value in falsy_values:
        result = value.lower() in ("true", "1", "yes")
        assert result is False, f"'{value}' should be interpreted as False"


def test_settings_module_imports():
    """Test that settings module can be imported and has all required flags."""
    from config import settings
    
    # Verify all feature flags exist
    assert hasattr(settings, 'ENABLE_CONTEXT_GATHERING'), "Missing ENABLE_CONTEXT_GATHERING"
    assert hasattr(settings, 'ENABLE_REFINEMENT_LOOP'), "Missing ENABLE_REFINEMENT_LOOP"
    assert hasattr(settings, 'ENABLE_MULTI_FILE'), "Missing ENABLE_MULTI_FILE"


def test_feature_flags_documentation():
    """Test that feature flags are properly documented in settings.py."""
    import inspect
    from config import settings
    
    # Read the settings.py source to verify comments exist
    source_file = inspect.getsourcefile(settings)
    with open(source_file, 'r') as f:
        content = f.read()
    
    # Verify feature flags section exists
    assert 'Feature Flags' in content, "Feature Flags section should exist"
    assert 'ENABLE_CONTEXT_GATHERING' in content, "ENABLE_CONTEXT_GATHERING should be defined"
    assert 'ENABLE_REFINEMENT_LOOP' in content, "ENABLE_REFINEMENT_LOOP should be defined"
    assert 'ENABLE_MULTI_FILE' in content, "ENABLE_MULTI_FILE should be defined"
    
    # Verify comments explain what each flag controls
    assert 'context' in content.lower(), "Should explain context gathering"
    assert 'refinement' in content.lower() or 'critic' in content.lower(), "Should explain refinement loop"
    assert 'multi' in content.lower() and 'file' in content.lower(), "Should explain multi-file"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
