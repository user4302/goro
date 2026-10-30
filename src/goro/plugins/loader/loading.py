"""
Plugin Loading Module.

Handles dynamic loading of plugin modules using importlib.machinery.
"""

import importlib.util
import sys
import traceback
from pathlib import Path
from typing import Optional, Type, Any


def load_plugin_module(
    plugin_path: Path,
    module_name: str,
) -> Optional[Type]:
    """
    Load a plugin module from file using importlib.machinery.SourceFileLoader.
    
    This is a SAFE dynamic loading approach that does NOT require installing
    the script as a Python package.
    
    Args:
        plugin_path: Path to the plugin module file (.py)
        module_name: Python module name (unique identifier without .py extension)
        
    Returns:
        Module object if loaded successfully, None otherwise
    """
    try:
        plugin_dir = plugin_path.parent
        
        # Add parent directory to sys.path if needed
        if str(plugin_dir) not in sys.path:
            sys.path.insert(0, str(plugin_dir))
        
        # Use importlib.machinery for proper module loading
        loader = importlib.machinery.SourceFileLoader(module_name, plugin_path)
        spec = importlib.util.spec_from_loader(module_name, loader=loader, origin=str(plugin_path))
        
        if spec is None or spec.loader is None:
            print(f"[yellow]Failed to create loader for '{module_name}'[/]")
            return None
        
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module  # Register module in sys.modules
        
        # Execute the module (imports will fail gracefully if dependencies missing)
        try:
            loader.exec_module(module)
        except ImportError as e:
            print(f"[yellow]ImportWarning for '{module_name}': Missing dependency - {e}[/]")
            return None
        
        return module
        
    except SyntaxError as e:
        print(f"[red]SyntaxError in '{plugin_path.name}': {e}[/]")
        print(f"  Line {e.lineno}: {e.text.strip() if e.text else ''}[/]")
        return None
    except ImportError as e:
        print(f"[red]ImportError loading '{module_name}': Missing dependency - {e}[/]")
        traceback.print_exc()
        return None
    except Exception as e:
        print(f"[red]Error loading '{module_name}': {e}[/]")
        traceback.print_exc()
        return None


def get_plugin_class_from_module(module: Any) -> Optional[Type]:
    """
    Extract plugin class from a loaded module.
    
    Args:
        module: Loaded module object (or module dict if using exec_module)
        
    Returns:
        Plugin class or None if not found
    """
    try:
        # Handle both module objects and module dicts from exec_module
        if hasattr(module, '__class__'):
            ns = vars(module)
        else:
            ns = module
        
        # Look for Plugin class in module namespace
        if "Plugin" in ns:
            plugin_class = ns["Plugin"]
            
            return plugin_class

        return None

    except Exception as e:
        print(f"[red]Error extracting plugin class from module: {e}[/]")
        return None


async def load_plugin_safely(
    plugin_path: Path,
    module_name: str,
) -> Optional[Type]:
    """
    Load a plugin with comprehensive error handling.
    
    Args:
        plugin_path: Path to the plugin file
        module_name: Module name for registration
        
    Returns:
        Loaded class (Plugin or module itself) if successful, None otherwise
    """
    try:
        # Add parent dir to path
        plugin_dir = plugin_path.parent
        if str(plugin_dir) not in sys.path:
            sys.path.insert(0, str(plugin_dir))
        
        # Import the module using importlib.machinery
        module = load_plugin_module(plugin_path, module_name)

        if module is None:
            return None
        
        # Get Plugin class from module (or return module itself if no class found)
        plugin_class = get_plugin_class_from_module(module)

        if plugin_class is None:
            print(f"[yellow]Warning: Module '{module_name}' does not define a 'Plugin' class. Returning module as-is.[/]")
            # Return module as callable/inspectable object
            return module
        
        return plugin_class

    except Exception as e:
        error_msg = f"Failed to load plugin from '{plugin_path.name}': {e}"
        print(f"[red]{error_msg}[/]")
        return None
