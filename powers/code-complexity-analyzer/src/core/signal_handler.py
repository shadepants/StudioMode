"""
Signal handling for graceful interruption.

This module provides signal handling to ensure clean shutdown on SIGINT/SIGTERM.
"""

import signal
import sys
from typing import Callable, Optional


class SignalHandler:
    """
    Handles SIGINT and SIGTERM signals for graceful shutdown.
    
    Allows cleanup operations to run before exiting.
    """
    
    def __init__(self):
        """Initialize signal handler."""
        self.interrupted = False
        self.cleanup_callbacks: list[Callable] = []
        self._original_sigint = None
        self._original_sigterm = None
    
    def register_cleanup(self, callback: Callable):
        """
        Register a cleanup callback to run on interruption.
        
        Args:
            callback: Function to call during cleanup
        """
        self.cleanup_callbacks.append(callback)
    
    def setup(self):
        """Set up signal handlers."""
        self._original_sigint = signal.signal(signal.SIGINT, self._handle_signal)
        self._original_sigterm = signal.signal(signal.SIGTERM, self._handle_signal)
    
    def restore(self):
        """Restore original signal handlers."""
        if self._original_sigint:
            signal.signal(signal.SIGINT, self._original_sigint)
        if self._original_sigterm:
            signal.signal(signal.SIGTERM, self._original_sigterm)
    
    def _handle_signal(self, signum, frame):
        """
        Handle interrupt signal.
        
        Args:
            signum: Signal number
            frame: Current stack frame
        """
        if self.interrupted:
            # Already interrupted - force exit
            print("\nForced exit", file=sys.stderr)
            sys.exit(1)
        
        self.interrupted = True
        signal_name = "SIGINT" if signum == signal.SIGINT else "SIGTERM"
        print(f"\n{signal_name} received - cleaning up...", file=sys.stderr)
        
        # Run cleanup callbacks
        for callback in self.cleanup_callbacks:
            try:
                callback()
            except Exception as e:
                print(f"Error during cleanup: {e}", file=sys.stderr)
        
        print("Cleanup complete - exiting", file=sys.stderr)
        sys.exit(0)
    
    def check_interrupted(self):
        """
        Check if interrupted and raise KeyboardInterrupt if so.
        
        This allows long-running operations to check for interruption.
        """
        if self.interrupted:
            raise KeyboardInterrupt("Operation interrupted")


# Global signal handler instance
_global_handler: Optional[SignalHandler] = None


def get_signal_handler() -> SignalHandler:
    """
    Get the global signal handler instance.
    
    Returns:
        Global SignalHandler instance
    """
    global _global_handler
    if _global_handler is None:
        _global_handler = SignalHandler()
    return _global_handler


def setup_signal_handling():
    """Set up global signal handling."""
    handler = get_signal_handler()
    handler.setup()


def register_cleanup(callback: Callable):
    """
    Register a cleanup callback.
    
    Args:
        callback: Function to call during cleanup
    """
    handler = get_signal_handler()
    handler.register_cleanup(callback)


def check_interrupted():
    """Check if operation was interrupted."""
    handler = get_signal_handler()
    handler.check_interrupted()
