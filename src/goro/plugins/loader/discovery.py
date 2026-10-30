"""
Plugin Discovery Module.

Handles finding and cataloging available plugins in directories.
"""

from pathlib import Path
from typing import Dict, List, Tuple


def ensure_plugin_directory(plugin_dir: Path) -> Path:
    """
    Ensure the plugin directory exists, creating it if necessary.
    
    Args:
        plugin_dir: The plugin directory path to check/create
        
    Returns:
        Path to the (now existing) plugin directory
    """
    if not plugin_dir.exists():
        print(f"[dim]Creating default plugins directory: {plugin_dir}[/dim]")
        plugin_dir.mkdir(parents=True, exist_ok=True)
    
    return plugin_dir


def filter_plugin_file(filename: str) -> bool:
    """
    Determine if a file should be considered as a valid plugin.
    
    Args:
        filename: Name of the file
        
    Returns:
        True if the file is a valid plugin, False otherwise
    """
    # Skip __init__.py files
    if filename.startswith("__"):
        return False
    
    # Skip private modules (starting with _)
    if filename.startswith("_"):
        return False
    
    # Only allow .py files
    if not filename.endswith(".py"):
        return False
    
    return True


class PluginDiscoveryError(Exception):
    """Exception raised during plugin discovery."""
    pass


def discover_plugins(
    plugin_dir: Path,
    custom_paths: List[str] = None,
) -> Dict[str, Tuple[Path, str]]:
    """
    Discover available plugins in directories.
    
    Args:
        plugin_dir: Base directory for plugins (e.g., ~/.goro/plugins/)
        custom_paths: Optional list of additional paths to scan
        
    Returns:
        Dictionary mapping plugin identifiers to (path, module_name) tuples
        
        Example output:
        {
            "copier": (Path("/home/user/.goro/plugins/copier.py"), "plugins.copier"),
            "my_custom_plugin": (Path("/custom/path/my_custom_plugin.py"), "custom_plugins.my_custom_plugin"),
        }
    """
    discovered: Dict[str, Tuple[Path, str]] = {}
    
    # Ensure default plugin directory exists
    ensure_plugin_directory(plugin_dir)
    
    # Scan base directory for plugins
    if plugin_dir.exists() and plugin_dir.is_dir():
        py_files = list(plugin_dir.glob("*.py"))
        
        for py_file in py_files:
            module_name = py_file.stem
            if not filter_plugin_file(module_name):
                continue
            
            # Use descriptive module name based on file location
            discovered[module_name] = (py_file, module_name)
    
    # Scan custom paths from config
    if custom_paths:
        for path_str in custom_paths:
            custom_path = Path(path_str)
            if not custom_path.exists() or not custom_path.is_dir():
                continue
            
            py_files = list(custom_path.glob("*.py"))
            
            for py_file in py_files:
                module_name = py_file.stem
                if not filter_plugin_file(module_name):
                    continue
                
                # Use unique name based on full path to avoid conflicts
                relative_name = py_file.relative_to(custom_path).stem
                discovered[relative_name] = (py_file, f"custom_plugins.{relative_name}")
    
    return discovered
