"""
Error Handler

Provides clear error messages with remediation guidance.
Handles different error categories and recovery strategies.
"""

import logging
from typing import Optional, Any

from .models import (
    ErrorContext,
    FormattedError,
    ErrorResponse,
)


logger = logging.getLogger(__name__)


class ErrorHandler:
    """
    Handles errors with clear messages and remediation guidance.
    
    For MVP, provides basic error formatting. Advanced error recovery
    and retry logic will be added in full feature release.
    """
    
    def __init__(self):
        """Initialize the error handler."""
        logger.info("ErrorHandler initialized")
    
    def format_error(
        self,
        error: Exception,
        context: ErrorContext
    ) -> FormattedError:
        """
        Format an error with clear message and remediation steps.
        
        Args:
            error: The exception that occurred
            context: Context information about the error
        
        Returns:
            FormattedError with title, description, and suggested fixes
        """
        error_type = type(error).__name__
        error_message = str(error)
        
        logger.debug(f"Formatting error: {error_type} - {error_message}")
        
        # Determine error category and create appropriate response
        if context.error_category == "configuration":
            return self._format_configuration_error(error, context)
        elif context.error_category == "strategy":
            return self._format_strategy_error(error, context)
        elif context.error_category == "execution":
            return self._format_execution_error(error, context)
        elif context.error_category == "timeout":
            return self._format_timeout_error(error, context)
        else:
            return self._format_generic_error(error, context)
    
    def _format_configuration_error(
        self,
        error: Exception,
        context: ErrorContext
    ) -> FormattedError:
        """Format configuration error."""
        return FormattedError(
            title="Configuration Error",
            description=f"Invalid configuration: {str(error)}",
            context={
                "error_type": type(error).__name__,
                "configuration": context.configuration.dict() if context.configuration else None
            },
            suggested_fixes=[
                "Check that all configuration values are within valid ranges",
                "Ensure num_examples is at least 1",
                "Verify timeout_seconds is positive",
                "Check that seed is between 0 and 2^32-1"
            ],
            documentation_link="https://kiro.dev/powers/pbt/configuration",
            severity="error"
        )
    
    def _format_strategy_error(
        self,
        error: Exception,
        context: ErrorContext
    ) -> FormattedError:
        """Format strategy generation error."""
        return FormattedError(
            title="Strategy Generation Error",
            description=f"Failed to generate test strategy: {str(error)}",
            context={
                "error_type": type(error).__name__,
                "function": context.function_name
            },
            suggested_fixes=[
                "Ensure all function parameters have type annotations",
                "Check that type annotations use supported types",
                "For custom types, consider providing a custom strategy",
                "Verify that generic types (List, Dict) have type arguments"
            ],
            documentation_link="https://kiro.dev/powers/pbt/type-strategies",
            severity="error"
        )
    
    def _format_execution_error(
        self,
        error: Exception,
        context: ErrorContext
    ) -> FormattedError:
        """Format test execution error."""
        return FormattedError(
            title="Test Execution Error",
            description=f"Test execution failed: {str(error)}",
            context={
                "error_type": type(error).__name__,
                "test_id": context.test_id,
                "stack_trace": context.stack_trace
            },
            suggested_fixes=[
                "Check that the test code is syntactically correct",
                "Verify that all required imports are present",
                "Ensure the function under test is accessible",
                "Check that Hypothesis is installed (pip install hypothesis)"
            ],
            documentation_link="https://kiro.dev/powers/pbt/troubleshooting",
            severity="error"
        )
    
    def _format_timeout_error(
        self,
        error: Exception,
        context: ErrorContext
    ) -> FormattedError:
        """Format timeout error."""
        timeout = context.configuration.timeout_seconds if context.configuration else 60
        
        return FormattedError(
            title="Test Timeout",
            description=f"Test execution timed out after {timeout} seconds",
            context={
                "test_id": context.test_id,
                "timeout_seconds": timeout
            },
            suggested_fixes=[
                f"Increase timeout_seconds (currently {timeout})",
                "Reduce num_examples to test fewer cases",
                "Optimize the function under test for better performance",
                "Check for infinite loops or blocking operations"
            ],
            documentation_link="https://kiro.dev/powers/pbt/performance",
            severity="warning"
        )
    
    def _format_generic_error(
        self,
        error: Exception,
        context: ErrorContext
    ) -> FormattedError:
        """Format generic error."""
        return FormattedError(
            title=f"{type(error).__name__}",
            description=str(error),
            context={
                "error_type": type(error).__name__,
                "category": context.error_category,
                "stack_trace": context.stack_trace
            },
            suggested_fixes=[
                "Check the error message for specific details",
                "Review the stack trace if available",
                "Consult the documentation for guidance"
            ],
            documentation_link="https://kiro.dev/powers/pbt/troubleshooting",
            severity="error"
        )
    
    def handle_configuration_error(
        self,
        error: Exception,
        context: Optional[ErrorContext] = None
    ) -> ErrorResponse:
        """
        Handle configuration errors with specific guidance.
        
        Args:
            error: Configuration error
            context: Optional error context
        
        Returns:
            ErrorResponse with formatted error and recovery options
        """
        if context is None:
            context = ErrorContext(error_category="configuration")
        
        formatted_error = self._format_configuration_error(error, context)
        
        return ErrorResponse(
            formatted_error=formatted_error,
            recovery_action="Fix configuration and retry",
            retry_possible=True,
            partial_results=None
        )
    
    def handle_strategy_error(
        self,
        error: Exception,
        context: Optional[ErrorContext] = None
    ) -> ErrorResponse:
        """
        Handle strategy generation errors.
        
        Args:
            error: Strategy error
            context: Optional error context
        
        Returns:
            ErrorResponse with formatted error and recovery options
        """
        if context is None:
            context = ErrorContext(error_category="strategy")
        
        formatted_error = self._format_strategy_error(error, context)
        
        return ErrorResponse(
            formatted_error=formatted_error,
            recovery_action="Add type annotations or custom strategies",
            retry_possible=True,
            partial_results=None
        )
    
    def handle_execution_error(
        self,
        error: Exception,
        context: Optional[ErrorContext] = None
    ) -> ErrorResponse:
        """
        Handle test execution errors with recovery options.
        
        Args:
            error: Execution error
            context: Optional error context
        
        Returns:
            ErrorResponse with formatted error and recovery options
        """
        if context is None:
            context = ErrorContext(error_category="execution")
        
        formatted_error = self._format_execution_error(error, context)
        
        # Determine if retry is possible
        retry_possible = not isinstance(error, SyntaxError)
        
        return ErrorResponse(
            formatted_error=formatted_error,
            recovery_action="Fix the error and retry" if retry_possible else "Fix syntax errors",
            retry_possible=retry_possible,
            partial_results=None
        )
    
    async def retry_with_backoff(
        self,
        operation: Any,
        max_retries: int = 3,
        initial_backoff: float = 1.0,
        max_backoff: float = 60.0
    ) -> Any:
        """
        Retry an operation with exponential backoff.
        
        Retries the operation on exception with exponentially increasing delays.
        Useful for handling transient failures like network issues or temporary
        resource unavailability.
        
        Args:
            operation: Async callable to retry
            max_retries: Maximum number of retry attempts (default: 3)
            initial_backoff: Initial backoff delay in seconds (default: 1.0)
            max_backoff: Maximum backoff delay in seconds (default: 60.0)
        
        Returns:
            Result of the operation
        
        Raises:
            Exception: The last exception if all retries fail
        """
        import asyncio
        
        last_exception = None
        backoff = initial_backoff
        
        for attempt in range(max_retries + 1):  # +1 for initial attempt
            try:
                if attempt > 0:
                    logger.info(
                        f"Retry attempt {attempt}/{max_retries} "
                        f"after {backoff:.1f}s backoff"
                    )
                    await asyncio.sleep(backoff)
                    # Exponential backoff with cap
                    backoff = min(backoff * 2, max_backoff)
                
                # Execute the operation
                result = await operation()
                
                if attempt > 0:
                    logger.info(f"Operation succeeded on attempt {attempt + 1}")
                
                return result
                
            except Exception as e:
                last_exception = e
                
                if attempt < max_retries:
                    logger.warning(
                        f"Operation failed on attempt {attempt + 1}: {e}. "
                        f"Will retry ({max_retries - attempt} attempts remaining)"
                    )
                else:
                    logger.error(
                        f"Operation failed after {max_retries + 1} attempts: {e}"
                    )
        
        # All retries exhausted, raise the last exception
        raise last_exception
    
    def __repr__(self) -> str:
        """String representation."""
        return "ErrorHandler()"
