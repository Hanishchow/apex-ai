import asyncio
import uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional

from config import config
from database import init_db
from core.websocket_manager import ws_manager
from core.ai_engine import ai_engine
from core.self_improvement import self_improvement_engine
from core.metrics import metrics_engine
from core.permissions import permission_manager
from core.internet import internet

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    await self_improvement_engine.start(ai_engine, ws_manager)
    await ws_manager.broadcast_log("SYS", "APEX-7 ONLINE. BUILD 2026.02.20. AUTONOMOUS MODE ACTIVE. NVIDIA API CONNECTED. SELF-IMPROVEMENT ENGINE RUNNING. AWAITING INPUT.")
    yield
    await self_improvement_engine.stop()

app = FastAPI(title="APEX-7", version="2026.02.20", lifespan=lifespan)

app.add_middleware(CORSMiddleware, allow_origins=[config.FRONTEND_URL, "http://localhost:5173", "http://localhost:3000"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

class ChatRequest(BaseModel):
    message:      str
    use_internet: bool = True

class PermissionResponse(BaseModel):
    request_id:  str
    approved:    bool
    resolved_by: Optional[str] = "user"

class DomainRequest(BaseModel):
    domain: str

class RebuildRequest(BaseModel):
    reason: Optional[str] = "Manual operator-triggered rebuild"

@app.get("/")
async def root():
    return {"system": "APEX-7", "build": "2026.02.20", "status": "AUTONOMOUS MODE ACTIVE", "metrics": metrics_engine.get_current()}

@app.get("/api/health")
async def health():
    return {"status": "ALIVE", "system": "APEX-7"}

@app.get("/api/metrics")
async def get_metrics():
    return metrics_engine.get_current()

@app.get("/api/metrics/history")
async def get_history(limit: int = 200):
    return {"history": metrics_engine.get_history(limit)}

@app.get("/api/architecture")
async def get_architecture():
    return {"layers": ai_engine.get_architecture()}

@app.get("/api/permissions/pending")
async def get_pending_permissions():
    return {"pending": permission_manager.get_pending()}

@app.post("/api/permissions/resolve")
async def resolve_permission(body: PermissionResponse):
    resolved = permission_manager.resolve_permission(body.request_id, body.approved, body.resolved_by)
    if not resolved:
        raise HTTPException(status_code=404, detail="Permission not found")
    await ws_manager.broadcast_log("SYS", f"Permission {body.request_id[:8]}... {'APPROVED' if body.approved else 'DENIED'}")
    return {"success": True, "status": "APPROVED" if body.approved else "DENIED"}

@app.post("/api/chat")
async def chat(body: ChatRequest):
    result = await ai_engine.chat(body.message, ws_manager=ws_manager, use_internet=body.use_internet)
    return result

@app.post("/api/rebuild")
async def manual_rebuild(body: RebuildRequest):
    asyncio.create_task(ai_engine.initiate_rebuild(body.reason, ws_manager))
    return {"success": True, "message": "Rebuild initiated"}

@app.post("/api/domains/allow")
async def allow_domain(body: DomainRequest):
    internet.add_allowed_domain(body.domain)
    await ws_manager.broadcast_log("SYS", f"Domain allowed: {body.domain}")
    return {"success": True, "domain": body.domain}

@app.post("/api/domains/block")
async def block_domain(body: DomainRequest):
    internet.add_blocked_domain(body.domain)
    await ws_manager.broadcast_log("SYS", f"Domain blocked: {body.domain}")
    return {"success": True, "domain": body.domain}

@app.get("/api/autonomous-log")
async def get_autonomous_log():
    return {"log": self_improvement_engine.get_autonomous_log()}

@app.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    await ws_manager.connect(websocket, client_id)
    try:
        await ws_manager.send_to_client(client_id, {"type": "init", "metrics": metrics_engine.get_current(), "history": metrics_engine.get_history(100), "layers": ai_engine.get_architecture(), "pending": permission_manager.get_pending()})
        while True:
            data = await websocket.receive_json()
            if data.get("type") == "permission_response":
                permission_manager.resolve_permission(data["request_id"], data["approved"], "user-ws")
            elif data.get("type") == "chat":
                asyncio.create_task(ai_engine.chat(data["message"], ws_manager=ws_manager, use_internet=data.get("use_internet", True)))
    except WebSocketDisconnect:
        ws_manager.disconnect(client_id)

================================================================================
SECTION 3: FILE CONTENTS - FRONTEND
================================================================================
