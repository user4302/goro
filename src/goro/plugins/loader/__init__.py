"""
Plugin Loader Package - Central entry point for plugin loading utilities.

This package provides functionality for discovering and loading plugins dynamically.

Usage:
    from goro.plugins.loader import discover_plugins, load_plugin_safely
    
    plugins = discover_plugins(Path("~/plugins"))
    plugin_class = await load_plugin_safely(plugins["my_plugin"][0], "my_plugin")
"""

from .discovery import (
    ensure_plugin_directory,
    filter_plugin_file,
    discover_plugins,
    PluginDiscoveryError,
)
from .loading import (
    load_plugin_module,
    get_plugin_class_from_module,
    load_plugin_safely,
)

__all__ = [
    # Discovery utilities
    "ensure_plugin_directory",
    "filter_plugin_file", 
    "discover_plugins",
    "PluginDiscoveryError",
    # Loading utilities
    "load_plugin_module",
    "get_plugin_class_from_module",
    "load_plugin_safely",
]
