"""
Retry utilities for handling transient failures.

Provides exponential backoff retry logic for async operations.
"""

import asyncio
import logging
from typing import TypeVar, Callable, Optional, Type, Tuple
from functools import wraps

logger = logging.getLogger(__name__)

T = TypeVar('T')


async def retry_async(
    func: Callable[..., T],
    max_attempts: int = 3,
    delay: float = 1.0,
    backoff: float = 2.0,
    exceptions: Tuple[Type[Exception], ...] = (Exception,)
) -> T:
    """
    Retry async function with exponential backoff.
    
    This function retries an async operation multiple times with increasing
    delays between attempts. Useful for handling transient failures like
    network timeouts, temporary file locks, or rate limiting.
    
    Args:
        func: Async function to retry
        max_attempts: Maximum number of attempts (default: 3)
        delay: Initial delay between retries in seconds (default: 1.0)
        backoff: Backoff multiplier for delay (default: 2.0)
        exceptions: Tuple of exception types to catch and retry (default: all)
    
    Returns:
        Result from successful function call
    
    Raises:
        Last exception if all attempts fail
    
    Example:
        ```python
        async def flaky_operation():
            # Operation that might fail
            return await api_call()
        
        # Retry up to 3 times with exponential backoff
        result = await retry_async(flaky_operation)
        ```
    """
    last_exception = None
    current_delay = delay
    
    for attempt in range(1, max_attempts + 1):
        try:
            logger.debug(f"Attempt {attempt}/{max_attempts}")
            return await func()
        except exceptions as e:
            last_exception = e
            
            if attempt < max_attempts:
                logger.warning(
                    f"Attempt {attempt} failed: {e}. "
                    f"Retrying in {current_delay:.1f}s..."
                )
                await asyncio.sleep(current_delay)
                current_delay *= backoff
            else:
                logger.error(
                    f"All {max_attempts} attempts failed. "
                    f"Last error: {e}"
                )
    
    raise last_exception


def with_retry(
    max_attempts: int = 3,
    delay: float = 1.0,
    backoff: float = 2.0,
    exceptions: Tuple[Type[Exception], ...] = (Exception,)
):
    """
    Decorator to add retry logic to async functions.
    
    This decorator wraps an async function with retry logic, automatically
    retrying on failure with exponential backoff.
    
    Args:
        max_attempts: Maximum number of attempts (default: 3)
        delay: Initial delay between retries in seconds (default: 1.0)
        backoff: Backoff multiplier for delay (default: 2.0)
        exceptions: Tuple of exception types to catch and retry (default: all)
    
    Returns:
        Decorated function with retry logic
    
    Example:
        ```python
        @with_retry(max_attempts=5, delay=2.0)
        async def fetch_data():
            return await api_call()
        
        # Automatically retries up to 5 times
        data = await fetch_data()
        ```
    """
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        async def wrapper(*args, **kwargs) -> T:
            async def operation():
                return await func(*args, **kwargs)
            
            return await retry_async(
                operation,
                max_attempts=max_attempts,
                delay=delay,
                backoff=backoff,
                exceptions=exceptions
            )
        
        return wrapper
    
    return decorator


class RetryConfig:
    """
    Configuration for retry behavior.
    
    This class provides a centralized way to configure retry behavior
    for different types of operations.
    
    Attributes:
        max_attempts: Maximum number of retry attempts
        initial_delay: Initial delay between retries (seconds)
        backoff_factor: Multiplier for delay after each attempt
        max_delay: Maximum delay between retries (seconds)
        exceptions: Tuple of exception types to retry on
    
    Example:
        ```python
        # Configure retry for file operations
        file_retry = RetryConfig(
            max_attempts=5,
            initial_delay=0.5,
            backoff_factor=2.0,
            max_delay=10.0,
            exceptions=(IOError, OSError)
        )
        
        # Use configuration
        result = await retry_async(
            file_operation,
            max_attempts=file_retry.max_attempts,
            delay=file_retry.initial_delay,
            backoff=file_retry.backoff_factor,
            exceptions=file_retry.exceptions
        )
        ```
    """
    
    def __init__(
        self,
        max_attempts: int = 3,
        initial_delay: float = 1.0,
        backoff_factor: float = 2.0,
        max_delay: float = 60.0,
        exceptions: Tuple[Type[Exception], ...] = (Exception,)
    ):
        """Initialize retry configuration."""
        self.max_attempts = max_attempts
        self.initial_delay = initial_delay
        self.backoff_factor = backoff_factor
        self.max_delay = max_delay
        self.exceptions = exceptions
    
    def calculate_delay(self, attempt: int) -> float:
        """
        Calculate delay for given attempt number.
        
        Args:
            attempt: Attempt number (1-indexed)
        
        Returns:
            Delay in seconds, capped at max_delay
        """
        delay = self.initial_delay * (self.backoff_factor ** (attempt - 1))
        return min(delay, self.max_delay)
    
    async def retry(self, func: Callable[..., T]) -> T:
        """
        Retry function using this configuration.
        
        Args:
            func: Async function to retry
        
        Returns:
            Result from successful function call
        
        Raises:
            Last exception if all attempts fail
        """
        return await retry_async(
            func,
            max_attempts=self.max_attempts,
            delay=self.initial_delay,
            backoff=self.backoff_factor,
            exceptions=self.exceptions
        )


# Predefined retry configurations for common scenarios

# File operations (quick retries for locks)
FILE_RETRY = RetryConfig(
    max_attempts=5,
    initial_delay=0.1,
    backoff_factor=2.0,
    max_delay=5.0,
    exceptions=(IOError, OSError, PermissionError)
)

# Network operations (longer delays for timeouts)
NETWORK_RETRY = RetryConfig(
    max_attempts=3,
    initial_delay=2.0,
    backoff_factor=2.0,
    max_delay=30.0,
    exceptions=(TimeoutError, ConnectionError)
)

# LLM operations (handle rate limits)
LLM_RETRY = RetryConfig(
    max_attempts=3,
    initial_delay=5.0,
    backoff_factor=3.0,
    max_delay=60.0,
    exceptions=(TimeoutError, RuntimeError)
)

# Command execution (handle temporary failures)
COMMAND_RETRY = RetryConfig(
    max_attempts=3,
    initial_delay=1.0,
    backoff_factor=2.0,
    max_delay=10.0,
    exceptions=(RuntimeError, OSError)
)
