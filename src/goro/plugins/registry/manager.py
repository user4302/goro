"""Plugin registry and management for GORO."""

import asyncio
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from .enums import HookType
from ..loader import load_plugin_safely as _load_plugin_safely  # Import from existing loader


class Registry:
    """In-memory plugin registry for GORO."""
    
    _instance: Optional["Registry"] = None
    _lock = asyncio.Lock()
    
    def __init__(self):
        self._plugins: Dict[str, Any] = {}  # name -> Plugin instance
        self._entries: Dict[Path, List] = {}  # repo_path -> [PluginEntry objects]
        self._errors: List[Tuple] = []  # [(repo_path, error_message)]
    
    @classmethod
    def get_instance(cls) -> "Registry":
        """Get or create the singleton registry instance."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance
    
    def reset(self):
        """Reset registry (for testing)."""
        self._plugins.clear()
        self._entries.clear()
        self._errors.clear()
    
    async def load_plugin_from_config(
        self, 
        plugin_name: str, 
        config_path: Optional[Path] = None
    ) -> Optional[Any]:
        """
        Load a plugin specified in configuration.
        
        Args:
            plugin_name: Name of the plugin as defined in config (relative to ~/.goro/plugins/)
            config_path: Optional path to goro.yaml for custom plugin paths
            
        Returns:
            Loaded Plugin instance or None if loading failed
        """
        # Default and custom plugin directories
        base_dir = Path.home() / ".config" / "plugins"  # Default location
        
        # Build potential plugin paths
        potential_paths = [
            # ~/.goro/plugins/<plugin_name>/
            Path.home() / ".goro" / "plugins" / plugin_name,
            # ~/.config/plugins/<plugin_name>/  
            base_dir / plugin_name,
            # Absolute path if specified in config
            config_path / "plugins" / plugin_name if config_path else None,
        ]
        
        for potential_path in potential_paths:
            if potential_path and potential_path.exists() and potential_path.is_dir():
                # Try to load the module
                plugin_file = list(potential_path.glob("plugin.py"))[0] if any(potential_path.glob("*")) else None
                
                if plugin_file:
                    plugin_class = await _load_plugin_safely(
                        plugin_file, 
                        f"plugins.{plugin_name}"
                    )
                    
                    if plugin_class:
                        return plugin_class()
        
        # Try direct module import from ~/.goro/plugins/
        base_plugins_dir = Path.home() / ".goro" / "plugins"
        
        # Look for plugins that might be in a top-level directory matching the name
        potential_direct_paths = [
            base_plugins_dir / plugin_name,
        ]
        
        for path in potential_direct_paths:
            if path.exists() and path.is_dir():
                import sys
                
                # Add to path temporarily
                if str(path) not in sys.path:
                    sys.path.insert(0, str(path))
                
                try:
                    imported_module = __import__(f"plugins.{plugin_name}", fromlist=[""])
                    
                    if hasattr(imported_module, 'Plugin'):
                        plugin_class = getattr(imported_module, 'Plugin')
                        return plugin_class()
                        
                except Exception as e:
                    print(f"[red]Failed to import plugin module '{plugin_name}': {e}[/]")
                    continue
        
        return None
    
    async def load_all_plugins(self, config_path: Optional[Path] = None) -> None:
        """
        Load all registered plugins from directories and config.
        
        Args:
            config_path: Path to goro.yaml for custom plugin paths
        """
        # Default and custom plugin directories
        default_dirs = [
            Path.home() / ".goro" / "plugins",
            Path.home() / ".config" / "plugins",
        ]
        
        # Get additional paths from config if exists
        custom_paths: List[str] = []
        if config_path and config_path.exists():
            try:
                import yaml
                with open(config_path) as f:
                    config = yaml.safe_load(f) or {}
                
                if isinstance(config, dict) and "plugin_paths" in config:
                    custom_paths = config["plugin_paths"]
                    
            except Exception as e:
                print(f"[yellow]Warning: Could not read plugin paths from config: {e}[/]")
        
        all_dirs = default_dirs + [Path(p) for p in custom_paths if p]
        
        # Discover and load plugins from each directory
        discovered_plugins: Dict[str, Tuple] = {}
        
        for plugin_dir in all_dirs:
            if plugin_dir.exists() and plugin_dir.is_dir():
                from ..loader import discover_plugins
                discovered_plugins.update(discover_plugins(plugin_dir, custom_paths=[str(p) for p in all_dirs]))
        
        # Load each discovered plugin safely
        for name, (path_str, module_name) in discovered_plugins.items():
            try:
                await _load_plugin_safely(path_str, module_name)
                
            except Exception as e:
                error_msg = f"Error loading plugin '{name}' from '{path_str}': {e}"
                print(f"[red]{error_msg}[/]")
