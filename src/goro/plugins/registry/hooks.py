"""Plugin hook management for GORO."""

import asyncio
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from .enums import HookType
from .models import PluginEntry


def create_plugin_entry(
    plugin_name: str,
    hook_type: HookType,
    handler_func: Callable,
    repo_path: Path
) -> "PluginEntry":
    """
    Create a PluginEntry for a given plugin and hook.
    
    Args:
        plugin_name: Name of the plugin
        hook_type: Type of hook (PRE_SYNC, POST_SYNC, COMMAND, STATUS)
        handler_func: Handler function to call
        repo_path: Path to the repository
        
    Returns:
        PluginEntry object
    """
    return PluginEntry(
        plugin_name=plugin_name,
        hook_type=hook_type.value,
        handler_func=handler_func,
        repo_path=repo_path,
    )


def register_hooks(plugins: Dict[str, Any], repo_path: Path) -> List["PluginEntry"]:
    """
    Register all hooks for enabled plugins in a repository.
    
    Args:
        plugins: Dictionary of plugin_name -> Plugin instances
        repo_path: Path to the repository
        
    Returns:
        List of PluginEntry objects
    """
    entries: List = []
    
    for name, plugin in plugins.items():
        # Check if plugin is enabled
        if not getattr(plugin, 'enabled', True):
            continue
        
        try:
            # Pre-sync handler
            if hasattr(plugin, 'pre_sync_handler') and plugin.pre_sync_handler:
                entry = create_plugin_entry(
                    plugin_name=name,
                    hook_type=HookType.PRE_SYNC,
                    handler_func=plugin.pre_sync_handler,
                    repo_path=repo_path,
                )
                entries.append(entry)
            
            # Post-sync handler
            if hasattr(plugin, 'post_sync_handler') and plugin.post_sync_handler:
                entry = create_plugin_entry(
                    plugin_name=name,
                    hook_type=HookType.POST_SYNC,
                    handler_func=plugin.post_sync_handler,
                    repo_path=repo_path,
                )
                entries.append(entry)
                
        except Exception as e:
            error_msg = f"Error registering hooks for plugin '{name}': {e}"
            print(f"[red]Plugin registration error: {error_msg}[/]")
    
    return entries


def get_hooks_for_repo(entries: Dict[Path, List], repo_path: Path) -> List["PluginEntry"]:
    """
    Get all registered hooks for a repository.
    
    Args:
        entries: Dictionary mapping repo_path -> list of PluginEntry
        repo_path: Path to the repository
        
    Returns:
        List of PluginEntry objects
    """
    if repo_path in entries:
        return list(entries[repo_path])
    return []


async def execute_hooks_async(
    entries: List["PluginEntry"], 
    hook_type: HookType, 
    *args, 
    **kwargs
) -> bool:
    """
    Execute all hooks of a specific type asynchronously.
    
    Args:
        entries: List of PluginEntry objects
        hook_type: Type of hook to execute
        *args: Positional arguments for handlers
        **kwargs: Keyword arguments for handlers
        
    Returns:
        bool: True if all hooks executed successfully
    """
    # Filter entries by hook type
    hook_entries = [e for e in entries if e.hook_type == hook_type.value]
    
    results: List[Tuple[bool, Optional[str], Any]] = []
    errors: List[str] = []
    
    # Execute each hook asynchronously with error isolation
    async def execute_with_error_isolation(entry):
        """Execute a single hook with error isolation."""
        try:
            # Wrap handler in asyncio.to_run if not already coroutine
            coro = asyncio.to_run(
                entry.handler_func, 
                *args, 
                **kwargs
            ) if asyncio.iscoroutinefunction(entry.handler_func) else entry.handler_func
            
            result = await coro
            return True, None, result
        except asyncio.TimeoutError as e:
            print(f"[yellow]Hook timeout for {entry.plugin_name}: {str(e)[:100]}[/]")
            return False, f"Timeout: {e}", None
        except Exception as e:
            # Catch-all for any other errors
            error_msg = f"{entry.plugin_name}: {type(e).__name__}: {str(e)}"[:200]
            print(f"[red]Hook error for {entry.plugin_name}:[/]")
            print(f"  {error_msg}[/]")
            return False, error_msg, None
    
    # Execute all hooks concurrently (they are isolated)
    if hook_entries:
        tasks = [execute_with_error_isolation(e) for e in hook_entries]
        results.extend(await asyncio.gather(*tasks))
    
    # Check for failures but don't abort
    for success, error, result in results:
        if not success and error:
            errors.append(error)
    
    return len(errors) == 0
