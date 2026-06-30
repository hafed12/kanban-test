import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import current_active_user
from app.database import get_async_session
from app.models.user import User
from app.schemas.list import ListRead, ListUpdate
from app.services import list_service
from app.websocket import manager

router = APIRouter(prefix="/lists", tags=["lists"])


@router.patch("/{list_id}", response_model=ListRead)
async def update_list(
    list_id: uuid.UUID,
    data: ListUpdate,
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    lst = await list_service.get_list_for_user(session, list_id, user.id)
    if lst is None:
        raise HTTPException(status_code=404)
    board_id = lst.board_id
    result = await list_service.update_list(session, lst, data)
    await manager.broadcast(board_id, {"type": "refresh"})
    return result


@router.delete("/{list_id}", status_code=204)
async def delete_list(
    list_id: uuid.UUID,
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    lst = await list_service.get_list_for_user(session, list_id, user.id)
    if lst is None:
        raise HTTPException(status_code=404)
    board_id = lst.board_id
    await list_service.delete_list(session, lst)
    await manager.broadcast(board_id, {"type": "refresh"})
