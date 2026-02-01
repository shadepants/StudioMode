"""
Configuration management for complexity analyzer.

This module handles loading and parsing configuration from .complexity.json or .complexity.yaml files.
"""

import json
import yaml
from pathlib import Path
from typing import Dict, Any, List, Optional


class ConfigManager:
    """
    Manages configuration for complexity analysis.
    
    Loads settings from .complexity.json or .complexity.yaml files and provides
    access to thresholds, exclude patterns, and other settings.
    """
    
    DEFAULT_CONFIG = {
        'thresholds': {
            'cyclomatic': 10,
            'cognitive': 15,
            'language_specific': {}
        },
        'exclude_patterns': [],
        'ci_mode': {
            'enabled': False,
            'baseline_file': '.complexity_baseline.json',
            'tolerance': 0.1
        },
        'performance': {
            'parallel_processing': True,
            'cache_results': True,
            'max_file_size_mb': 10
        }
    }
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize configuration manager.
        
        Args:
            config_path: Optional path to config file. If None, searches for
                        .complexity.json or .complexity.yaml in current directory.
        """
        self.config_path = config_path
        self.config = self.DEFAULT_CONFIG.copy()
        self.errors: List[str] = []
        
        if config_path:
            self._load_config(Path(config_path))
        else:
            self._auto_discover_config()
    
    def _auto_discover_config(self):
        """Auto-discover configuration file in current directory."""
        json_path = Path('.complexity.json')
        yaml_path = Path('.complexity.yaml')
        yml_path = Path('.complexity.yml')
        
        if json_path.exists():
            self._load_config(json_path)
        elif yaml_path.exists():
            self._load_config(yaml_path)
        elif yml_path.exists():
            self._load_config(yml_path)
    
    def _load_config(self, path: Path):
        """
        Load configuration from file.
        
        Args:
            path: Path to configuration file
        """
        try:
            if not path.exists():
                self.errors.append(f"Configuration file not found: {path}")
                return
            
            with open(path, 'r', encoding='utf-8') as f:
                if path.suffix == '.json':
                    user_config = json.load(f)
                elif path.suffix in ['.yaml', '.yml']:
                    user_config = yaml.safe_load(f)
                else:
                    self.errors.append(f"Unsupported config format: {path.suffix}")
                    return
            
            # Validate and merge configuration
            self._merge_config(user_config)
            
        except json.JSONDecodeError as e:
            self.errors.append(f"Invalid JSON in config file: {e}")
        except yaml.YAMLError as e:
            self.errors.append(f"Invalid YAML in config file: {e}")
        except Exception as e:
            self.errors.append(f"Error loading config: {e}")
    
    def _merge_config(self, user_config: Dict[str, Any]):
        """
        Merge user configuration with defaults.
        
        Args:
            user_config: User-provided configuration dictionary
        """
        # Merge thresholds
        if 'thresholds' in user_config:
            thresholds = user_config['thresholds']
            
            if 'cyclomatic' in thresholds:
                if self._validate_threshold(thresholds['cyclomatic']):
                    self.config['thresholds']['cyclomatic'] = thresholds['cyclomatic']
                else:
                    self.errors.append("Invalid cyclomatic threshold (must be positive number)")
            
            if 'cognitive' in thresholds:
                if self._validate_threshold(thresholds['cognitive']):
                    self.config['thresholds']['cognitive'] = thresholds['cognitive']
                else:
                    self.errors.append("Invalid cognitive threshold (must be positive number)")
            
            if 'language_specific' in thresholds:
                self.config['thresholds']['language_specific'] = thresholds['language_specific']
        
        # Merge exclude patterns
        if 'exclude_patterns' in user_config:
            patterns = user_config['exclude_patterns']
            if isinstance(patterns, list):
                self.config['exclude_patterns'] = patterns
            else:
                self.errors.append("exclude_patterns must be a list")
        
        # Merge CI/CD settings
        if 'ci_mode' in user_config:
            ci_config = user_config['ci_mode']
            if isinstance(ci_config, dict):
                self.config['ci_mode'].update(ci_config)
            else:
                self.errors.append("ci_mode must be a dictionary")
        
        # Merge performance settings
        if 'performance' in user_config:
            perf_config = user_config['performance']
            if isinstance(perf_config, dict):
                self.config['performance'].update(perf_config)
            else:
                self.errors.append("performance must be a dictionary")
    
    def _validate_threshold(self, value: Any) -> bool:
        """
        Validate threshold value.
        
        Args:
            value: Threshold value to validate
        
        Returns:
            True if valid, False otherwise
        """
        return isinstance(value, (int, float)) and value > 0
    
    def get_threshold(self, metric: str, language: Optional[str] = None) -> int:
        """
        Get threshold for a metric.
        
        Args:
            metric: Metric name ('cyclomatic' or 'cognitive')
            language: Optional language for language-specific threshold
        
        Returns:
            Threshold value
        """
        # Check language-specific threshold first
        if language:
            lang_thresholds = self.config['thresholds']['language_specific'].get(language, {})
            if metric in lang_thresholds:
                return lang_thresholds[metric]
        
        # Fall back to global threshold
        return self.config['thresholds'].get(metric, self.DEFAULT_CONFIG['thresholds'][metric])
    
    def get_exclude_patterns(self) -> List[str]:
        """
        Get list of exclude patterns.
        
        Returns:
            List of glob patterns to exclude
        """
        return self.config['exclude_patterns']
    
    def is_ci_mode_enabled(self) -> bool:
        """
        Check if CI/CD mode is enabled.
        
        Returns:
            True if CI mode is enabled
        """
        return self.config['ci_mode']['enabled']
    
    def get_baseline_file(self) -> str:
        """
        Get baseline file path for CI/CD mode.
        
        Returns:
            Path to baseline file
        """
        return self.config['ci_mode']['baseline_file']
    
    def get_baseline_tolerance(self) -> float:
        """
        Get baseline tolerance for CI/CD mode.
        
        Returns:
            Tolerance value (e.g., 0.1 for 10%)
        """
        return self.config['ci_mode']['tolerance']
    
    def is_parallel_processing_enabled(self) -> bool:
        """
        Check if parallel processing is enabled.
        
        Returns:
            True if parallel processing is enabled
        """
        return self.config['performance']['parallel_processing']
    
    def is_caching_enabled(self) -> bool:
        """
        Check if result caching is enabled.
        
        Returns:
            True if caching is enabled
        """
        return self.config['performance']['cache_results']
    
    def get_max_file_size_mb(self) -> int:
        """
        Get maximum file size for analysis.
        
        Returns:
            Maximum file size in megabytes
        """
        return self.config['performance']['max_file_size_mb']
    
    def has_errors(self) -> bool:
        """
        Check if there were errors loading configuration.
        
        Returns:
            True if errors occurred
        """
        return len(self.errors) > 0
    
    def get_errors(self) -> List[str]:
        """
        Get list of configuration errors.
        
        Returns:
            List of error messages
        """
        return self.errors
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Get configuration as dictionary.
        
        Returns:
            Configuration dictionary
        """
        return self.config.copy()
    
    def save_config(self, path: Optional[str] = None):
        """
        Save current configuration to file.
        
        Args:
            path: Optional path to save to. If None, uses original config path.
        """
        save_path = Path(path) if path else (Path(self.config_path) if self.config_path else Path('.complexity.json'))
        
        with open(save_path, 'w', encoding='utf-8') as f:
            if save_path.suffix == '.json':
                json.dump(self.config, f, indent=2)
            elif save_path.suffix in ['.yaml', '.yml']:
                yaml.dump(self.config, f, default_flow_style=False)
            else:
                # Default to JSON
                json.dump(self.config, f, indent=2)
