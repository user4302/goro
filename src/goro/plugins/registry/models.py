"""Plugin model classes for GORO."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Type, Union


@dataclass
class PluginEntry:
    """Entry point for a plugin within a repository context."""
    
    plugin_name: str
    hook_type: str  # String instead of enum for simpler usage
    handler_func: Callable
    repo_path: Path
    
    def __hash__(self):
        return hash((self.plugin_name, self.repo_path, self.hook_type))
    
    def __eq__(self, other):
        if not isinstance(other, PluginEntry):
            return False
        return (self.plugin_name == other.plugin_name and 
                self.repo_path == other.repo_path and 
                self.hook_type == other.hook_type)


class Plugin:
    """Base model for plugin metadata."""
    
    def __init__(
        self,
        name: str,
        display_name: Optional[str] = None,
        version: str = "0.1.0",
        description: str = "",
        enabled: bool = True,
        pre_sync_handler: Optional[Callable] = None,
        post_sync_handler: Optional[Callable] = None,
        command_handler: Optional[Callable] = None,
        status_handler: Optional[Callable] = None,
        config_params: Optional[Dict[str, Any]] = None,
    ):
        self.name = name
        self.display_name = display_name or name
        self.version = version
        self.description = description
        self.enabled = enabled
        self.pre_sync_handler = pre_sync_handler
        self.post_sync_handler = post_sync_handler
        self.command_handler = command_handler
        self.status_handler = status_handler
        self.config_params = config_params or {}
    
    @classmethod
    def from_dict(cls, data: dict) -> "Plugin":
        """Create Plugin instance from dictionary."""
        return cls(
            name=data.get("name"),
            display_name=data.get("display_name"),
            version=data.get("version", "0.1.0"),
            description=data.get("description", ""),
            enabled=data.get("enabled", True),
            pre_sync_handler=data.get("pre_sync_handler"),
            post_sync_handler=data.get("post_sync_handler"),
            command_handler=data.get("command_handler"),
            status_handler=data.get("status_handler"),
            config_params=data.get("config_params", {}),
        )
