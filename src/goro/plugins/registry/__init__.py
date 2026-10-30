"""Plugin registry system for GORO - Main entry point."""

# Import models
from .models import Plugin, PluginConfig, PluginEntry

# Import enums
from .enums import HookType

# Import core registry manager
from .manager import Registry

# Import hook management utilities
from .hooks import (
    create_plugin_entry, 
    register_hooks,
    get_hooks_for_repo, 
    execute_hooks_async,
)

__all__ = [
    # Enums
    "HookType",
    
    # Core models
    "Plugin",
    "PluginConfig", 
    "PluginEntry",
    
    # Main registry
    "Registry",
    
    # Hook utilities
    "create_plugin_entry",
    "register_hooks",
    "get_hooks_for_repo",
    "execute_hooks_async",
]
