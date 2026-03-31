from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from app.auth.deps import require_admin
from app.schemas.auth import LoginRequest


router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login")
async def login(request: Request, payload: LoginRequest):
    container = request.app.state.container
    response = container.auth_service.login(payload.email, payload.password)
    if response is None:
        from fastapi import HTTPException, status

        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    return response


@router.get("/me")
async def me(user=Depends(require_admin)):
    return user
