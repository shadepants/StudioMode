"""
Resilience Primitives for Studio Mode
======================================
Provides jittered exponential backoff, circuit breakers, and retry logic
to handle the "Quota Wall" and service failures robustly.
"""

import asyncio
import random
import time
import logging
from typing import Optional, Callable, Any, List, Dict, Type

logger = logging.getLogger(__name__)

class BackoffStrategy:
    """
    Implements jittered exponential backoff for retrying failed operations.
    Formula: min(cap, base * 2**attempt) + jitter
    """
    def __init__(
        self, 
        base: float = 1.0, 
        cap: float = 60.0, 
        jitter_range: float = 0.1
    ):
        self.base = base
        self.cap = cap
        self.jitter_range = jitter_range

    def get_sleep_time(self, attempt: int) -> float:
        """Calculate sleep time for a given attempt number (0-indexed)."""
        # Exponential part: 1, 2, 4, 8, 16...
        sleep_time = min(self.cap, self.base * (2 ** attempt))
        
        # Add jitter (random noise within jitter_range percent of sleep_time)
        # Prevents "thundering herd" synchronization of multiple agents.
        jitter = random.uniform(-self.jitter_range, self.jitter_range) * sleep_time
        
        return max(0.1, sleep_time + jitter)

class CircuitBreaker:
    """
    State machine to prevent repeated calls to failing services.
    States: CLOSED (normal), OPEN (tripped), HALF_OPEN (testing recovery)
    """
    def __init__(
        self, 
        failure_threshold: int = 3, 
        recovery_timeout: float = 30.0,
        name: str = "default"
    ):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.name = name
        
        self.failures = 0
        self.state = "CLOSED"
        self.last_failure_time = 0.0

    def can_attempt(self) -> bool:
        """Check if an operation should be attempted based on current state."""
        if self.state == "CLOSED":
            return True
        
        if self.state == "OPEN":
            # Check if recovery timeout has passed
            if time.time() - self.last_failure_time > self.recovery_timeout:
                self.state = "HALF_OPEN"
                logger.info(f"[Resilience] Circuit {self.name} transitioned to HALF_OPEN")
                return True
            return False
        
        if self.state == "HALF_OPEN":
            # In a full impl, we'd limit concurrency here. 
            # For Studio Mode, we allow one trial call.
            return True
            
        return False

    def record_success(self):
        """Reset circuit on success."""
        if self.state != "CLOSED":
            logger.info(f"[Resilience] Circuit {self.name} transitioned to CLOSED (Recovered)")
        self.failures = 0
        self.state = "CLOSED"

    def record_failure(self):
        """Increment failure count and trip if threshold reached."""
        self.failures += 1
        self.last_failure_time = time.time()
        
        if self.failures >= self.failure_threshold:
            if self.state != "OPEN":
                logger.error(f"[Resilience] Circuit {self.name} TRIPPED! State: OPEN")
            self.state = "OPEN"

async def retry_with_backoff(
    func: Callable,
    args: Optional[List] = None,
    kwargs: Optional[Dict] = None,
    max_attempts: int = 3,
    backoff: Optional[BackoffStrategy] = None,
    circuit: Optional[CircuitBreaker] = None,
    retry_on_exceptions: tuple = (Exception,)
) -> Any:
    """
    High-level utility to retry an async function with backoff and circuit breaking.
    
    Args:
        func: The async function to execute.
        args: Positional arguments for func.
        kwargs: Keyword arguments for func.
        max_attempts: Max number of attempts before giving up.
        backoff: Strategy for sleep intervals.
        circuit: CircuitBreaker to track failures.
        retry_on_exceptions: Tuple of exception types that trigger a retry.
    """
    args = args or []
    kwargs = kwargs or {}
    backoff = backoff or BackoffStrategy()
    
    last_exception = None
    
    for attempt in range(max_attempts):
        if circuit and not circuit.can_attempt():
            # If circuit is open, we can't even try.
            # We raise the last seen exception or a generic one.
            error_msg = f"Circuit breaker '{circuit.name}' is OPEN"
            if last_exception:
                raise last_exception
            raise RuntimeError(error_msg)
            
        try:
            result = await func(*args, **kwargs)
            if circuit:
                circuit.record_success()
            return result
            
        except retry_on_exceptions as e:
            last_exception = e
            if circuit:
                circuit.record_failure()
                
            if attempt == max_attempts - 1:
                logger.error(f"[Resilience] Failed after {max_attempts} attempts: {e}")
                raise
            
            sleep_time = backoff.get_sleep_time(attempt)
            logger.warning(
                f"[Resilience] Attempt {attempt + 1} failed. "
                f"Retrying in {sleep_time:.2f}s... (Error: {type(e).__name__})"
            )
            await asyncio.sleep(sleep_time)

    # Should be unreachable due to the raise in loop, but for safety:
    if last_exception:
        raise last_exception
    return None

class TokenBucket:
    """
    Token Bucket algorithm for rate limiting (TPM/RPM).
    Allows for bursts up to 'capacity' and refills at 'refill_rate'.
    """
    def __init__(self, capacity: float, refill_rate: float):
        """
        Args:
            capacity: Maximum number of tokens in the bucket.
            refill_rate: Number of tokens added per second.
        """
        self.capacity = float(capacity)
        self.refill_rate = float(refill_rate)
        self.tokens = float(capacity)
        self.last_refill = time.time()
        self._lock = asyncio.Lock()

    async def consume(self, amount: float) -> bool:
        """
        Attempt to consume tokens. Returns True if successful.
        """
        async with self._lock:
            self._refill()
            if self.tokens >= amount:
                self.tokens -= amount
                return True
            return False

    def _refill(self):
        """Add tokens based on time elapsed since last refill."""
        now = time.time()
        delta = now - self.last_refill
        new_tokens = delta * self.refill_rate
        self.tokens = min(self.capacity, self.tokens + new_tokens)
        self.last_refill = now

    async def wait_for_tokens(self, amount: float, timeout: float = 60.0):
        """
        Wait until enough tokens are available.
        """
        start_wait = time.time()
        while True:
            if await self.consume(amount):
                return True
            
            if time.time() - start_wait > timeout:
                return False
                
            # Estimate wait time
            self._refill()
            wait_time = (amount - self.tokens) / self.refill_rate
            # Sleep at least 0.1s but no more than 5s per loop
            await asyncio.sleep(min(max(0.1, wait_time), 5.0))
