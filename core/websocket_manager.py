import json
from typing import Dict
from fastapi import WebSocket
from datetime import datetime

class WebSocketManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}

    async def connect(self, websocket: WebSocket, client_id: str):
        await websocket.accept()
        self.active_connections[client_id] = websocket

    def disconnect(self, client_id: str):
        self.active_connections.pop(client_id, None)

    async def send_to_client(self, client_id: str, data: dict):
        ws = self.active_connections.get(client_id)
        if ws:
            try:
                await ws.send_text(json.dumps(data))
            except Exception:
                self.disconnect(client_id)

    async def broadcast(self, data: dict):
        dead = []
        for cid, ws in self.active_connections.items():
            try:
                await ws.send_text(json.dumps(data))
            except Exception:
                dead.append(cid)
        for cid in dead:
            self.disconnect(cid)

    async def broadcast_log(self, tag: str, message: str, delta: str = None):
        await self.broadcast({
            "type": "log",
            "tag": tag,
            "message": message,
            "delta": delta,
            "timestamp": datetime.utcnow().isoformat()
        })

    async def broadcast_metrics(self, metrics: dict):
        await self.broadcast({
            "type": "metrics",
            "data": metrics,
            "timestamp": datetime.utcnow().isoformat()
        })

    async def broadcast_permission_request(self, request: dict):
        await self.broadcast({
            "type": "permission_request",
            "data": request,
            "timestamp": datetime.utcnow().isoformat()
        })

    async def broadcast_rebuild_event(self, event: dict):
        await self.broadcast({
            "type": "rebuild_event",
            "data": event,
            "timestamp": datetime.utcnow().isoformat()
        })

ws_manager = WebSocketManager()
