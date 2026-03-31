from __future__ import annotations

from fastapi import WebSocket

from app.schemas.trading import DashboardSnapshot


class DashboardHub:
    def __init__(self) -> None:
        self.connections: set[WebSocket] = set()

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self.connections.add(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        self.connections.discard(websocket)

    async def broadcast(self, snapshot: DashboardSnapshot) -> None:
        dead_connections: list[WebSocket] = []
        payload = snapshot.model_dump(mode="json")
        for websocket in self.connections:
            try:
                await websocket.send_json(payload)
            except Exception:
                dead_connections.append(websocket)
        for websocket in dead_connections:
            self.disconnect(websocket)

