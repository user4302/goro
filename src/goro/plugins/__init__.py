"""Plugin system package for GORO."""

from .registry import Plugin, Registry, HookType, PluginEntry
from .loader import PluginLoader

__all__ = [
    "Plugin",
    "Registry", 
    "HookType",
    "PluginEntry",
    "PluginLoader",
]
