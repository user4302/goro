"""Configuration management for GORO."""

import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

from pydantic import BaseModel, Field


def is_dev_workspace() -> bool:
    """Check if running in local development workspace.
    
    Returns:
        True if pyproject.toml exists at cwd or a local override config exists
    """
    # Check for project root indicators (dev mode)
    pyproject = Path.cwd() / "pyproject.toml"
    if pyproject.exists():
        return True
    
    # Check for local override config in workspace root
    local_config_paths = [
        Path.cwd() / "goro" / "config.json",
        Path.cwd() / "config.json",
    ]
    
    return any(p.exists() for p in local_config_paths)


class RepoConfig(BaseModel):
    """Configuration for a single repository."""

    name: str
    path: Path
    plugins: List[str] = Field(default_factory=list)
    enabled: bool = True
    
    # Plugin-specific configuration per repo
    plugin_config: Dict[str, dict] = Field(default_factory=dict)
    
    # Timing directives for plugins
    plugin_timing: Dict[str, str] = Field(default_factory=dict)  # "before" or "after"
    
    # Plugin parameters to inject
    plugin_params: Dict[str, dict] = Field(default_factory=dict)

    class Config:
        json_encoders = {Path: str}
        arbitrary_types_allowed = True

    def __init__(self, **data):
        if "path" in data and not isinstance(data["path"], Path):
            data["path"] = Path(data["path"]).expanduser().resolve()
        super().__init__(**data)
    
    def dict(self, **kwargs):
        """Override dict() to ensure path is serialized as string."""
        d = super().dict(**kwargs)
        d["path"] = str(d["path"])
        return d


class Config(BaseModel):
    """Main configuration class for the application."""

    repos: Dict[str, RepoConfig] = Field(default_factory=dict)
    default_plugins: List[str] = Field(default_factory=list)
    config_path: Optional[Path] = None
    
    # Plugin system settings
    plugin_paths: List[str] = Field(default_factory=list)
    enable_plugins: bool = True

    class Config:
        json_encoders = {Path: str}

    @classmethod
    def get_config_path(cls, env: str = "prod") -> Path:
        """Get the path to the configuration file.
        
        Environment-Aware Routing Logic:
        - Development (uv run): Routes to workspace root if pyproject.toml exists
        - Production (binary): Falls back to ~/.config/goro/config.json
        
        Args:
            env: Environment name ('dev' or 'prod')
            
        Returns:
            Path to config file
            
        Raises:
            RuntimeError: If no configuration path can be determined
        """
        # Environment 1: Development workspace detection
        if is_dev_workspace():
            # Dev mode - use local workspace root
            workspace_root = Path.cwd()
            
            # Priority order for dev configs
            config_paths = [
                workspace_root / f"goro.{env}.json",           # Env-specific
                workspace_root / ".goro" / f"{env}.json",     # Env-specific in .goro
                workspace_root / "goro.config.json",          # Generic override
                workspace_root / ".goro" / "config.json",     # Generic in .goro
            ]
            
            for config_path in config_paths:
                if config_path.exists():
                    return config_path
            
            # Default to project root for dev mode - always use dev.config.json
            default_dev_config = workspace_root / "dev.config.json"
            if not default_dev_config.exists():
                # Fallback to env-specific path only if it differs from default
                env_default = workspace_root / f"{env}.json"
                if env != "prod" or env_default.exists():
                    return env_default
            
            return default_dev_config
        
        # Environment 2: Production (installed binary)
        env_config_path = Path.home() / f".config" / "goro" / f"{env}.json"
        
        if env_config_path.exists():
            return env_config_path
        
        # Fall back to default production config
        config_dir = Path.home() / ".config" / "goro"
        config_dir.mkdir(parents=True, exist_ok=True)
        return config_dir / "config.json"

    @classmethod
    def load(cls, env: str = "prod") -> "Config":
        """Load configuration from file.
        
        Args:
            env: Environment name ('dev' or 'prod')
            
        Returns:
            Config instance
            
        Notes:
            - Dev workspace: Loads from local project root configs
            - Production: Loads from ~/.config/goro/
        """
        config_path = cls.get_config_path(env)
        if not config_path.exists():
            # Return empty but functional config on missing file
            return cls()

        try:
            with open(config_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                return cls(**data)
        except (json.JSONDecodeError, OSError) as e:
            # If there's an error loading the config, return a default one
            import logging
            logger = logging.getLogger(__name__)
            logger.warning(
                f"Failed to load config from {config_path}: {e}. "
                "Using empty configuration."
            )
            return cls()

    def save(self) -> None:
        """Save configuration to file.
        
        Automatically resolves the correct config path based on environment
        and saves to either local workspace (dev) or global location (prod).
        """
        # Use saved custom path if set, otherwise resolve environment path
        target_path = self.config_path or self.get_config_path()
        
        config_dir = target_path.parent
        config_dir.mkdir(parents=True, exist_ok=True)
        
        with open(target_path, "w", encoding="utf-8") as f:
            # Convert all Path objects to strings before serialization
            config_dict = self.dict(
                exclude={"config_path"},
                exclude_none=True,
            )
            
            # Ensure all paths in repos are strings
            if "repos" in config_dict:
                for repo_name, repo_data in config_dict["repos"].items():
                    if isinstance(repo_data, dict) and "path" in repo_data:
                        repo_data["path"] = str(repo_data["path"])
            
            json.dump(
                config_dict,
                f,
                indent=2,
                ensure_ascii=False,
            )

    def add_repo(self, name: str, path: Path) -> None:
        """Add a new repository to the configuration.

        Args:
            name: Short name for the repository
            path: Path to the repository
        """
        self.repos[name] = RepoConfig(name=name, path=path)
        self.save()

    def remove_repo(self, name: str) -> bool:
        """Remove a repository from the configuration.

        Args:
            name: Name of the repository to remove

        Returns:
            bool: True if the repository was removed, False if it didn't exist
        """
        if name in self.repos:
            del self.repos[name]
            self.save()
            return True
        return False
    
    def get_repo_config(self, repo_name: str) -> Optional[RepoConfig]:
        """Get configuration for a specific repository.
        
        Args:
            repo_name: Name of the repository
            
        Returns:
            RepoConfig instance or None if not found
        """
        # Case-insensitive search
        return next((r for r in self.repos.values() if r.name.lower() == repo_name.lower()), None)