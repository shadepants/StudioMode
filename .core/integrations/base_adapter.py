"""
Base Gateway Adapter for Studio Mode
====================================
Defines the abstract interface for all external integrations (Kiro, MCP, Webhooks).
Provides the "Translation Layer" between external schemas and the internal Hive Task model.
"""

import abc
import logging
from typing import Any, Dict, Optional
from pydantic import BaseModel

# Handle imports for both relative and absolute contexts
try:
    from ..services.task_manager import TaskCreateRequest
    from ..lib.memory_client import AsyncMemoryClient
except (ImportError, ValueError):
    from services.task_manager import TaskCreateRequest
    from lib.memory_client import AsyncMemoryClient

logger = logging.getLogger(__name__)

class GatewayResponse(BaseModel):
    """Standardized response from the gateway to the external client."""
    success: bool
    task_id: Optional[str] = None
    message: str
    native_data: Dict[str, Any] = {}

class BaseGatewayAdapter(abc.ABC):
    """
    Abstract Base Class for Hive Gateway Adapters.
    
    Subclasses must implement methods to translate incoming requests
    and format outgoing results.
    """
    
    def __init__(self, adapter_name: str, memory_client: Optional[AsyncMemoryClient] = None):
        self.name = adapter_name
        self.client = memory_client or AsyncMemoryClient()
        logger.info(f"[Gateway] Initialized adapter: {self.name}")

    @abc.abstractmethod
    async def translate_incoming(self, external_payload: Any) -> TaskCreateRequest:
        """
        Translates an external request (e.g., Kiro JSON, MCP Tool Call)
        into a standard Hive TaskCreateRequest.
        """
        pass

    @abc.abstractmethod
    async def format_outgoing(self, hive_result: Dict[str, Any]) -> Any:
        """
        Translates the internal Hive Task result into the 
        native format expected by the external system.
        """
        pass

    async def handle_request(self, external_payload: Any) -> GatewayResponse:
        """
        High-level orchestration for an incoming request.
        1. Translate
        2. Create Task in Hive
        3. Return receipt to client
        """
        try:
            # 1. Translate external schema to Hive schema
            task_req = await self.translate_incoming(external_payload)
            
            # 2. Inject adapter metadata for tracking
            if "metadata" not in task_req.metadata:
                task_req.metadata["gateway_adapter"] = self.name
            
            # 3. Create task via Memory Client
            task_id = await self.client.create_task(
                text=task_req.text,
                assignee=task_req.assignee,
                priority=task_req.priority,
                metadata=task_req.metadata
            )
            
            if task_id:
                return GatewayResponse(
                    success=True,
                    task_id=task_id,
                    message=f"Task accepted by Hive via {self.name}",
                    native_data={"adapter": self.name}
                )
            else:
                return GatewayResponse(
                    success=False,
                    message="Failed to create task in Hive memory server"
                )

        except Exception as e:
            logger.error(f"[Gateway] Adapter {self.name} error: {e}")
            return GatewayResponse(
                success=False,
                message=f"Integration Error: {str(e)}"
            )

    async def on_task_completed(self, task_id: str, result: Dict[str, Any]):
        """
        Optional hook for push-based updates (e.g. Webhooks).
        Called by the Gateway Service when an agent finishes a task.
        """
        formatted_result = await self.format_outgoing(result)
        logger.info(f"[Gateway] Task {task_id} completed. Notifying {self.name}...")
        # Implementation depends on the specific protocol (e.g., POST to webhook_url)
        pass
