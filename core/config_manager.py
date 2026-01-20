"""
Configuration Manager
Handles loading, saving, and validating configuration files.
"""

import yaml
import os
from pathlib import Path
from typing import Dict, Any, Optional


class ConfigManager:
    """Manages application configuration."""

    DEFAULT_CONFIG_PATH = "config.yaml"
    TEMPLATE_PATH = "config.yaml.template"

    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize the configuration manager.

        Args:
            config_path: Path to configuration file
        """
        self.config_path = config_path or self.DEFAULT_CONFIG_PATH
        self.config: Dict[str, Any] = {}

    def load(self) -> Dict[str, Any]:
        """
        Load configuration from file.

        Returns:
            Configuration dictionary
        """
        if not os.path.exists(self.config_path):
            # Create default config from template
            if os.path.exists(self.TEMPLATE_PATH):
                self._create_default_config()
            else:
                raise FileNotFoundError(
                    f"Configuration file not found: {self.config_path}"
                )

        with open(self.config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f) or {}

        self._validate_config()
        return self.config

    def save(self, config: Dict[str, Any]) -> None:
        """
        Save configuration to file.

        Args:
            config: Configuration dictionary to save
        """
        self.config = config
        self._validate_config()

        with open(self.config_path, 'w', encoding='utf-8') as f:
            yaml.dump(config, f, default_flow_style=False, allow_unicode=True)

    def update(self, updates: Dict[str, Any]) -> None:
        """
        Update configuration with new values.

        Args:
            updates: Dictionary of updates to apply
        """
        self._deep_update(self.config, updates)
        self.save(self.config)

    def get(self, key_path: str, default: Any = None) -> Any:
        """
        Get configuration value by dot-separated key path.

        Args:
            key_path: Dot-separated key path (e.g., "model_a.api_key")
            default: Default value if key not found

        Returns:
            Configuration value
        """
        keys = key_path.split('.')
        value = self.config

        for key in keys:
            if isinstance(value, dict):
                value = value.get(key)
                if value is None:
                    return default
            else:
                return default

        return value

    def _validate_config(self) -> None:
        """Validate configuration structure and required fields."""
        required_sections = ['model_a', 'model_b', 'dataset', 'test']

        for section in required_sections:
            if section not in self.config:
                raise ValueError(f"Missing required configuration section: {section}")

        # Validate model configurations
        for model_key in ['model_a', 'model_b']:
            model_config = self.config.get(model_key, {})
            required_model_fields = ['provider', 'api_key', 'model_name']

            for field in required_model_fields:
                if not model_config.get(field):
                    raise ValueError(
                        f"Missing required field '{field}' in {model_key} configuration"
                    )

        # Validate dataset configuration
        dataset_config = self.config.get('dataset', {})
        if not dataset_config.get('path'):
            raise ValueError("Dataset path is required")

    def _create_default_config(self) -> None:
        """Create default configuration file from template."""
        import shutil
        shutil.copy(self.TEMPLATE_PATH, self.config_path)

    @staticmethod
    def _deep_update(base: Dict, updates: Dict) -> None:
        """
        Recursively update nested dictionary.

        Args:
            base: Base dictionary to update
            updates: Updates to apply
        """
        for key, value in updates.items():
            if isinstance(value, dict) and key in base and isinstance(base[key], dict):
                ConfigManager._deep_update(base[key], value)
            else:
                base[key] = value


# Singleton instance
_config_manager: Optional[ConfigManager] = None


def get_config_manager(config_path: Optional[str] = None) -> ConfigManager:
    """
    Get or create configuration manager singleton.

    Args:
        config_path: Path to configuration file

    Returns:
        ConfigManager instance
    """
    global _config_manager

    if _config_manager is None:
        _config_manager = ConfigManager(config_path)
        try:
            _config_manager.load()
        except FileNotFoundError:
            # Config will be created when user saves settings
            pass

    return _config_manager
