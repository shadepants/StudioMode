"""
Kiro Adapter for Studio Mode Gateway
====================================
Implements the Kiro-specific translation layer for "The Hive Gateway".
Allows external Kiro instances to delegate tasks to Hive agents.
"""

import logging
from typing import Any, Dict, Optional
from pydantic import BaseModel

# Handle imports for both relative and absolute contexts
try:
    from .base_adapter import BaseGatewayAdapter
    from ..services.task_manager import TaskCreateRequest
except (ImportError, ValueError):
    from integrations.base_adapter import BaseGatewayAdapter
    from services.task_manager import TaskCreateRequest

logger = logging.getLogger(__name__)

class KiroTaskPayload(BaseModel):
    """
    Expected schema for incoming Kiro tasks.
    Based on .kiro/subagents/ core interfaces.
    """
    task_id: str
    description: str
    context: Dict[str, str] = {}
    priority: str = "normal"
    metadata: Dict[str, Any] = {}

class KiroAdapter(BaseGatewayAdapter):
    """
    Concrete adapter for Kiro integration.
    Maps Kiro's 'Subagent' protocol to Hive's 'Task' model.
    """
    
    def __init__(self, memory_client: Optional[Any] = None):
        super().__init__(adapter_name="kiro-direct", memory_client=memory_client)

    async def translate_incoming(self, external_payload: Any) -> TaskCreateRequest:
        """
        Translates a Kiro task into a Hive TaskCreateRequest.
        """
        # 1. Parse the payload (accept dict or Pydantic model)
        if isinstance(external_payload, dict):
            payload = KiroTaskPayload(**external_payload)
        else:
            payload = external_payload

        # 2. Determine Hive Assignee
        # Mapping Kiro's intent to Hive roles. 
        # Default: engineer-1 for implementation tasks.
        assignee = "engineer-1"
        if "research" in payload.description.lower():
            assignee = "scout-1"
        elif "review" in payload.description.lower() or "critique" in payload.description.lower():
            assignee = "critic-1"

        # 3. Construct Hive Request
        # We store the original Kiro ID in metadata for callbacks.
        metadata = payload.metadata.copy()
        metadata["kiro_task_id"] = payload.task_id
        metadata["kiro_context"] = payload.context
        
        hive_req = TaskCreateRequest(
            text=payload.description,
            assignee=assignee,
            priority=payload.priority,
            metadata=metadata
        )
        
        logger.info(f"[KiroAdapter] Translated Kiro task {payload.task_id} -> Hive {assignee}")
        return hive_req

    async def format_outgoing(self, hive_result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Translates Hive result back to Kiro subagent response format.
        """
        # Kiro typically expects a status, output, and metadata.
        status = hive_result.get("status", "unknown")
        metadata = hive_result.get("metadata", {})
        if isinstance(metadata, str):
            import json
            try: metadata = json.loads(metadata)
            except: metadata = {}

        kiro_response = {
            "kiro_task_id": metadata.get("kiro_task_id"),
            "status": "success" if status == "completed" else "failed",
            "result_summary": hive_result.get("text", ""),
            "files_generated": metadata.get("files_generated", []),
            "hive_task_id": hive_result.get("id"),
            "execution_metadata": {
                "duration": metadata.get("duration"),
                "agent": hive_result.get("claimed_by"),
                "iterations": metadata.get("iterations")
            }
        }
        
        return kiro_response

    async def on_task_completed(self, task_id: str, result: Dict[str, Any]):
        """
        Implementation of the callback hook.
        In 'Direct Connect' mode, this could trigger a webhook or 
        simply log the readiness for Kiro to poll.
        """
        formatted = await self.format_outgoing(result)
        logger.info(f"[KiroAdapter] Task {task_id} ready for Kiro pickup.")
        # Future: If Kiro provides a callback URL in metadata, POST it here.
        callback_url = result.get("metadata", {}).get("callback_url")
        if callback_url:
            import httpx
            async with httpx.AsyncClient() as client:
                await client.post(callback_url, json=formatted)
                logger.info(f"[KiroAdapter] Callback sent to {callback_url}")
