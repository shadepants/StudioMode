"""
Configuration for Kiro Plugin.

This module provides configuration settings specific to the Kiro plugin,
including paths to steering files, validation rules, and template settings.
"""

from typing import Dict, Any, List
from pathlib import Path


class KiroConfig:
    """
    Configuration for Kiro plugin.
    
    This class centralizes all Kiro-specific configuration, making it easy
    to customize the plugin behavior without modifying the adapter implementations.
    """
    
    # Steering file paths
    STEERING_DIR = Path(".kiro/steering")
    TECH_FILE = STEERING_DIR / "tech.md"
    STRUCTURE_FILE = STEERING_DIR / "structure.md"
    CONVENTIONS_FILE = STEERING_DIR / "Python-Conventions.md"
    PRODUCT_FILE = STEERING_DIR / "product.md"
    
    # Studio Mode validation rules
    VALIDATION_RULES: Dict[str, Any] = {
        "required_imports": [
            "from .core.config.settings import",
            "from .core.services.base_service import BaseAgentService"
        ],
        "forbidden_imports": [
            "import os.environ"  # Use config instead
        ],
        "required_base_class": "BaseAgentService",
        "async_required": True,
        "memory_client_pattern": "AsyncMemoryClient",
        "config_import_pattern": "from .core.config.settings"
    }
    
    # Template configuration
    TEMPLATE_CONFIG: Dict[str, Any] = {
        "service_template": "studio_mode",
        "function_template": "async_first",
        "test_framework": "pytest",
        "test_style": "property_based",
        "doc_style": "google",
        "import_style": "absolute_from_core"
    }
    
    @classmethod
    def get_steering_files(cls) -> Dict[str, Path]:
        """
        Get dictionary of steering file paths.
        
        Returns:
            Dictionary mapping context keys to file paths
        """
        return {
            "tech": cls.TECH_FILE,
            "structure": cls.STRUCTURE_FILE,
            "conventions": cls.CONVENTIONS_FILE,
            "product": cls.PRODUCT_FILE
        }
    
    @classmethod
    def get_validation_rules(cls) -> Dict[str, Any]:
        """
        Get validation rules for Studio Mode.
        
        Returns:
            Dictionary of validation rules
        """
        return cls.VALIDATION_RULES.copy()
    
    @classmethod
    def get_template_config(cls) -> Dict[str, Any]:
        """
        Get template configuration.
        
        Returns:
            Dictionary of template settings
        """
        return cls.TEMPLATE_CONFIG.copy()
