from __future__ import annotations

from fastapi import APIRouter, Depends, Request, WebSocket, WebSocketDisconnect

from app.auth.deps import authorize_websocket, require_admin


router = APIRouter(prefix="/api/dashboard", tags=["dashboard"], dependencies=[Depends(require_admin)])


@router.get("/overview")
async def overview(request: Request):
    container = request.app.state.container
    return await container.state_store.snapshot()


@router.get("/trades")
async def trades(request: Request):
    container = request.app.state.container
    snapshot = await container.state_store.snapshot()
    return snapshot.trades


@router.get("/orderbook")
async def orderbook(request: Request):
    container = request.app.state.container
    snapshot = await container.state_store.snapshot()
    return snapshot.orderbook


@router.websocket("/stream")
async def dashboard_stream(websocket: WebSocket):
    user = await authorize_websocket(websocket)
    if user is None:
        return
    container = websocket.scope["app"].state.container
    await container.dashboard_hub.connect(websocket)
    try:
        snapshot = await container.state_store.snapshot()
        await websocket.send_json(snapshot.model_dump(mode="json"))
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        container.dashboard_hub.disconnect(websocket)
    except Exception:
        container.dashboard_hub.disconnect(websocket)
