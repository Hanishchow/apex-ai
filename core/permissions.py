import uuid
import asyncio
from datetime import datetime
from typing import Dict, Optional
from enum import Enum

class ActionType(str, Enum):
    REBUILD            = "REBUILD"
    RETRAIN            = "RETRAIN"
    INTERNET_ACCESS    = "INTERNET_ACCESS"
    ARCHITECTURE_CHANGE = "ARCHITECTURE_CHANGE"
    PARAMETER_UPDATE   = "PARAMETER_UPDATE"
    MEMORY_WIPE        = "MEMORY_WIPE"
    NEW_DOMAIN         = "NEW_DOMAIN"

class PermissionStatus(str, Enum):
    PENDING  = "PENDING"
    APPROVED = "APPROVED"
    DENIED   = "DENIED"
    EXPIRED  = "EXPIRED"

class PendingPermission:
    def __init__(self, request_id: str, action_type: ActionType, description: str, details: dict, timeout: int = 300):
        self.request_id  = request_id
        self.action_type = action_type
        self.description = description
        self.details     = details
        self.timeout     = timeout
        self.created_at  = datetime.utcnow()
        self._event      = asyncio.Event()
        self.status      = PermissionStatus.PENDING
        self.resolved_by: Optional[str] = None
        self.resolved_at: Optional[datetime] = None

    async def wait_for_decision(self) -> PermissionStatus:
        try:
            await asyncio.wait_for(self._event.wait(), timeout=self.timeout)
        except asyncio.TimeoutError:
            self.status = PermissionStatus.EXPIRED
        return self.status

    def resolve(self, approved: bool, resolved_by: str = "user"):
        self.status      = PermissionStatus.APPROVED if approved else PermissionStatus.DENIED
        self.resolved_by = resolved_by
        self.resolved_at = datetime.utcnow()
        self._event.set()

class PermissionManager:
    def __init__(self):
        self._pending: Dict[str, PendingPermission] = {}

    async def request_permission(self, action_type: ActionType, description: str, details: dict, ws_manager=None, timeout: int = 300) -> PermissionStatus:
        request_id = str(uuid.uuid4())
        perm = PendingPermission(request_id, action_type, description, details, timeout)
        self._pending[request_id] = perm

        if ws_manager:
            await ws_manager.broadcast_permission_request({
                "request_id":  request_id,
                "action_type": action_type.value,
                "description": description,
                "details":     details,
                "created_at":  perm.created_at.isoformat(),
                "timeout":     timeout,
                "status":      "PENDING"
            })
            await ws_manager.broadcast_log("SYS", f"Permission requested: [{action_type.value}] {description}")

        status = await perm.wait_for_decision()
        self._pending.pop(request_id, None)
        return status

    def resolve_permission(self, request_id: str, approved: bool, resolved_by: str = "user") -> bool:
        perm = self._pending.get(request_id)
        if perm:
            perm.resolve(approved, resolved_by)
            return True
        return False

    def get_pending(self) -> list:
        return [{"request_id":  p.request_id, "action_type": p.action_type.value, "description": p.description, "details": p.details, "created_at": p.created_at.isoformat(), "timeout": p.timeout, "status": p.status.value} for p in self._pending.values()]

permission_manager = PermissionManager()
