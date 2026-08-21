from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from typing import Dict, List
import json
from datetime import datetime

router = APIRouter(tags=["Realtime"])

class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, List[dict]] = {}

    async def connect(self, doc_id: str, websocket: WebSocket, user_info: dict):
        if doc_id not in self.active_connections:
            self.active_connections[doc_id] = []
        self.active_connections[doc_id] = [c for c in self.active_connections[doc_id] if c['user']['id'] != user_info['id']]
        self.active_connections[doc_id].append({"ws": websocket, "user": user_info})
        await self.broadcast_presence(doc_id)

    def disconnect(self, doc_id: str, websocket: WebSocket):
        if doc_id in self.active_connections:
            self.active_connections[doc_id] = [c for c in self.active_connections[doc_id] if c['ws'] != websocket]
            if not self.active_connections[doc_id]:
                del self.active_connections[doc_id]

    async def broadcast_presence(self, doc_id: str):
        if doc_id in self.active_connections:
            users = [c['user'] for c in self.active_connections[doc_id]]
            payload = json.dumps({"type": "presence_update", "users": users, "timestamp": datetime.utcnow().isoformat()})
            for conn in self.active_connections[doc_id]:
                try:
                    await conn['ws'].send_text(payload)
                except Exception:
                    pass

    async def broadcast_event(self, doc_id: str, sender_user_id: str, event_data: dict):
        if doc_id in self.active_connections:
            payload = json.dumps(event_data)
            for conn in self.active_connections[doc_id]:
                if conn['user']['id'] != sender_user_id:
                    try:
                        await conn['ws'].send_text(payload)
                    except Exception:
                        pass

manager = ConnectionManager()

@router.websocket("/ws/presence/{doc_id}")
async def websocket_presence(websocket: WebSocket, doc_id: str):
    await websocket.accept()
    current_user_data = None
    try:
        init_msg = await websocket.receive_text()
        data = json.loads(init_msg)
        current_user_data = data.get("user", {"id": "anonymous", "name": "Guest", "avatar": ""})
        
        await manager.connect(doc_id, websocket, current_user_data)

        while True:
            msg_text = await websocket.receive_text()
            event = json.loads(msg_text)
            if event.get("type") == "typing":
                await manager.broadcast_event(doc_id, current_user_data['id'], {
                    "type": "user_typing",
                    "user": current_user_data
                })
            elif event.get("type") == "content_synced":
                await manager.broadcast_event(doc_id, current_user_data['id'], {
                    "type": "doc_updated",
                    "user": current_user_data
                })
    except WebSocketDisconnect:
        if current_user_data:
            manager.disconnect(doc_id, websocket)
            await manager.broadcast_presence(doc_id)
    except Exception:
        if current_user_data:
            manager.disconnect(doc_id, websocket)
            await manager.broadcast_presence(doc_id)