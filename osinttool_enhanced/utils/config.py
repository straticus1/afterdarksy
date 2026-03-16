"""Configuration management for OSINT Tool Enhanced"""

import os
import re
from pathlib import Path
from typing import Any, Dict, Optional

try:
    import yaml
except ImportError:
    yaml = None


class Config:
    """Configuration loader with environment variable substitution"""

    _instance: Optional['Config'] = None
    _config: Dict[str, Any] = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self, config_path: Optional[str] = None):
        if not self._config:  # Only load once
            self.load(config_path)

    def load(self, config_path: Optional[str] = None) -> None:
        """Load configuration from YAML file"""
        if config_path is None:
            # Look for config in multiple locations
            search_paths = [
                Path.cwd() / 'config.yaml',
                Path(__file__).parent.parent / 'config.yaml',
                Path.home() / '.osinttool' / 'config.yaml',
            ]

            for path in search_paths:
                if path.exists():
                    config_path = str(path)
                    break

        if config_path and os.path.exists(config_path):
            if yaml is None:
                raise ImportError("PyYAML is required for config loading. Install: pip install pyyaml")

            with open(config_path, 'r') as f:
                raw_config = yaml.safe_load(f)
                self._config = self._substitute_env_vars(raw_config or {})
        else:
            # Use defaults if no config file found
            self._config = self._get_defaults()

    def _substitute_env_vars(self, obj: Any) -> Any:
        """Recursively substitute ${VAR} with environment variables"""
        if isinstance(obj, dict):
            return {k: self._substitute_env_vars(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._substitute_env_vars(item) for item in obj]
        elif isinstance(obj, str):
            # Replace ${VAR} or $VAR with environment variable
            def replacer(match):
                var_name = match.group(1) or match.group(2)
                return os.environ.get(var_name, match.group(0))

            return re.sub(r'\$\{([^}]+)\}|\$([A-Z_][A-Z0-9_]*)', replacer, obj)
        else:
            return obj

    def _get_defaults(self) -> Dict[str, Any]:
        """Return default configuration"""
        return {
            'rate_limits': {
                'default': 1.0,
                'instagram': 2.0,
                'facebook': 2.0,
                'twitter': 1.5,
                'linkedin': 2.0,
            },
            'features': {
                'username_enumeration': True,
                'reverse_image_search': True,
                'facial_recognition': False,
                'breach_checking': True,
                'phone_intelligence': True,
                'email_intelligence': True,
                'domain_intelligence': True,
                'reverse_geocoding': True,
                'timeline_generation': True,
                'network_graph': True,
            },
            'api_keys': {},
            'privacy': {
                'redact_by_default': True,
                'require_consent_for_faces': True,
                'audit_logging': True,
                'data_retention_days': 30,
            },
            'timeouts': {
                'default': 15,
                'image_download': 30,
                'profile_fetch': 20,
            },
            'output': {
                'default_format': 'json',
                'pretty_print': True,
                'include_raw_data': False,
            },
            'cache': {
                'enabled': True,
                'directory': '.osinttool-cache',
                'expire_hours': 24,
            }
        }

    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value using dot notation (e.g., 'rate_limits.instagram')"""
        keys = key.split('.')
        value = self._config

        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
                if value is None:
                    return default
            else:
                return default

        return value if value is not None else default

    def set(self, key: str, value: Any) -> None:
        """Set configuration value using dot notation"""
        keys = key.split('.')
        config = self._config

        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]

        config[keys[-1]] = value

    def is_feature_enabled(self, feature: str) -> bool:
        """Check if a feature is enabled"""
        return bool(self.get(f'features.{feature}', False))

    def get_rate_limit(self, platform: str) -> float:
        """Get rate limit for a platform"""
        return float(self.get(f'rate_limits.{platform}', self.get('rate_limits.default', 1.0)))

    def get_api_key(self, service: str) -> Optional[str]:
        """Get API key for a service"""
        return self.get(f'api_keys.{service}')

    def get_timeout(self, operation: str = 'default') -> int:
        """Get timeout for an operation"""
        return int(self.get(f'timeouts.{operation}', self.get('timeouts.default', 15)))

    @property
    def config(self) -> Dict[str, Any]:
        """Get entire configuration dictionary"""
        return self._config


# Singleton instance
config = Config()
