"""Plugin hook type enumerations for GORO."""

from enum import Enum


class HookType(Enum):
    """Plugin hook types."""
    
    PRE_SYNC = "pre_sync"
    """Called before file synchronization operations."""
    
    POST_SYNC = "post_sync"
    """Called after file synchronization operations."""
    
    COMMAND = "command"
    """Handles user commands or actions."""
    
    STATUS = "status"
    """Provides status information for the plugin."""
