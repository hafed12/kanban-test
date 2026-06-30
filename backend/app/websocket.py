import uuid
from collections import defaultdict
from typing import Optional

from fastapi import WebSocket
from jose import JWTError, jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.user import User


class ConnectionManager:
    def __init__(self) -> None:
        self.active: dict[uuid.UUID, set[WebSocket]] = defaultdict(set)

    async def connect(self, board_id: uuid.UUID, ws: WebSocket) -> None:
        await ws.accept()
        self.active[board_id].add(ws)

    def disconnect(self, board_id: uuid.UUID, ws: WebSocket) -> None:
        self.active[board_id].discard(ws)

    async def broadcast(self, board_id: uuid.UUID, msg: dict) -> None:
        stale: set[WebSocket] = set()
        for ws in list(self.active[board_id]):
            try:
                await ws.send_json(msg)
            except Exception:
                stale.add(ws)
        for ws in stale:
            self.active[board_id].discard(ws)


manager = ConnectionManager()


async def get_user_from_ws_token(token: str, session: AsyncSession) -> Optional[User]:
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=["HS256"],
            audience="fastapi-users:auth",
        )
        user_id = uuid.UUID(payload["sub"])
    except (JWTError, KeyError, ValueError):
        return None

    result = await session.execute(
        select(User).where(User.id == user_id, User.is_active == True)
    )
    return result.scalar_one_or_none()
