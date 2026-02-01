"""
Resource Governor
=================
Tracks and enforces resource usage limits (Tokens, API Calls, etc.) to prevent
runaway costs or infinite loops in autonomous agents.
"""

import time
import logging
import os
from dataclasses import dataclass, field
from typing import Dict, Optional

try:
    from .resilience import TokenBucket
except ImportError:
    from resilience import TokenBucket

logger = logging.getLogger(__name__)

@dataclass
class ResourceUsage:
    tokens_input: int = 0
    tokens_output: int = 0
    api_calls: int = 0
    file_writes: int = 0
    start_time: float = field(default_factory=time.time)

class ResourceGovernor:
    """
    Central authority for resource tracking and limiting.
    Implements Token-Aware Orchestration (Phase 8).
    """
    
    # Default Limits
    MAX_TOKENS_TOTAL = int(os.getenv("GOVERNOR_MAX_TOKENS", "100000"))
    MAX_API_CALLS = int(os.getenv("GOVERNOR_MAX_API_CALLS", "1000"))
    MAX_FILE_WRITES = int(os.getenv("GOVERNOR_MAX_FILE_WRITES", "50"))
    
    # Token-Aware Quota (Phase 8)
    # Default: 40,000 TPM (Tokens Per Minute) refill rate = 40000 / 60
    TPM_LIMIT = int(os.getenv("GOVERNOR_TPM_LIMIT", "40000"))
    
    def __init__(self):
        self._usage: Dict[str, ResourceUsage] = {}
        # Shared token bucket for LLM provider quota protection
        self.llm_bucket = TokenBucket(
            capacity=self.TPM_LIMIT, 
            refill_rate=self.TPM_LIMIT / 60.0
        )
        
    async def check_limit(self, agent_id: str, resource_type: str, amount: int = 1) -> bool:
        """
        Check if an operation would exceed limits.
        """
        usage = self._get_or_create_usage(agent_id)
        
        # 1. Check Token-Aware Bucket (TPM)
        if resource_type == "tokens":
            if not await self.llm_bucket.consume(amount):
                logger.warning(f"[Governor] TPM Limit Hit. Postponing request for {agent_id}.")
                return False

        # 2. Check Static Lifetime Limits
        if resource_type == "tokens":
            current = usage.tokens_input + usage.tokens_output
            limit = self.MAX_TOKENS_TOTAL
        elif resource_type == "api_calls":
            current = usage.api_calls
            limit = self.MAX_API_CALLS
        elif resource_type == "file_writes":
            current = usage.file_writes
            limit = self.MAX_FILE_WRITES
        else:
            return True # Unknown resource type, allow
            
        if current + amount > limit:
            logger.warning(
                f"Resource limit exceeded for {agent_id}",
                extra={
                    "resource": resource_type,
                    "current": current,
                    "attempted": amount,
                    "limit": limit
                }
            )
            return False
        return True

    def consume(self, agent_id: str, resource_type: str, amount: int = 1):
        """Record resource consumption."""
        usage = self._get_or_create_usage(agent_id)
        
        if resource_type == "tokens_input":
            usage.tokens_input += amount
        elif resource_type == "tokens_output":
            usage.tokens_output += amount
        elif resource_type == "tokens": # Generic token count
            usage.tokens_input += amount # Attribute to input by default if unspecified
        elif resource_type == "api_calls":
            usage.api_calls += amount
        elif resource_type == "file_writes":
            usage.file_writes += amount
            
        logger.debug(f"Agent {agent_id} consumed {amount} {resource_type}")

    def get_usage_report(self, agent_id: str) -> Dict:
        """Get current usage stats for an agent."""
        usage = self._get_or_create_usage(agent_id)
        return {
            "tokens_total": usage.tokens_input + usage.tokens_output,
            "api_calls": usage.api_calls,
            "file_writes": usage.file_writes,
            "uptime": time.time() - usage.start_time
        }

    def _get_or_create_usage(self, agent_id: str) -> ResourceUsage:
        if agent_id not in self._usage:
            self._usage[agent_id] = ResourceUsage()
        return self._usage[agent_id]

# Singleton instance
governor = ResourceGovernor()
