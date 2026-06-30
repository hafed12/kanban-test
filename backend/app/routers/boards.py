import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import current_active_user
from app.database import get_async_session
from app.models.user import User
from app.schemas.board import BoardCreate, BoardRead, BoardUpdate
from app.schemas.board_member import BoardMemberRead, InviteMember, UpdateMemberRole
from app.schemas.list import ListCreate, ListRead
from app.services import board_service, list_service
from app.websocket import get_user_from_ws_token, manager

router = APIRouter(prefix="/boards", tags=["boards"])


# ── Board CRUD ─────────────────────────────────────────────────────────────────

@router.get("", response_model=list[BoardRead])
async def get_boards(
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    return await board_service.get_boards_for_user(session, user.id)


@router.post("", response_model=BoardRead, status_code=201)
async def create_board(
    data: BoardCreate,
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    return await board_service.create_board(session, data, user.id)


@router.patch("/{board_id}", response_model=BoardRead)
async def update_board(
    board_id: uuid.UUID,
    data: BoardUpdate,
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    # Settings access: creator or role=owner
    board = await board_service.get_board_for_settings(session, board_id, user.id)
    if board is None:
        raise HTTPException(status_code=404)
    # project_code is immutable — silently ignore if sent
    data.project_code = None
    return await board_service.update_board(session, board, data)


@router.delete("/{board_id}", status_code=204)
async def delete_board(
    board_id: uuid.UUID,
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    board = await board_service.get_board_as_owner(session, board_id, user.id)
    if board is None:
        raise HTTPException(status_code=404)
    await board_service.delete_board(session, board)


# ── Lists under a board ────────────────────────────────────────────────────────

@router.get("/{board_id}/lists", response_model=list[ListRead])
async def get_board_lists(
    board_id: uuid.UUID,
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    board = await board_service.get_board_for_user(session, board_id, user.id)
    if board is None:
        raise HTTPException(status_code=404)
    return await list_service.get_lists_for_board(session, board_id, user.id)


@router.post("/{board_id}/lists", response_model=ListRead, status_code=201)
async def create_list(
    board_id: uuid.UUID,
    data: ListCreate,
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    # Only creator or role=owner can add lists
    board = await board_service.get_board_for_writer(session, board_id, user.id)
    if board is None:
        raise HTTPException(status_code=404)
    result = await list_service.create_list(session, data, board_id)
    await manager.broadcast(board_id, {"type": "refresh"})
    return result


# ── Board members ──────────────────────────────────────────────────────────────

@router.get("/{board_id}/members", response_model=list[BoardMemberRead])
async def get_members(
    board_id: uuid.UUID,
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    board = await board_service.get_board_for_user(session, board_id, user.id)
    if board is None:
        raise HTTPException(status_code=404)
    return await board_service.list_board_members(session, board)


@router.post("/{board_id}/members", response_model=BoardMemberRead, status_code=201)
async def invite_member(
    board_id: uuid.UUID,
    body: InviteMember,
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    board = await board_service.get_board_for_settings(session, board_id, user.id)
    if board is None:
        raise HTTPException(status_code=404)

    member, status = await board_service.add_board_member(session, board, body.email, body.role)
    if status == "user_not_found":
        raise HTTPException(status_code=404, detail="No account found with that email.")
    if status in ("already_owner", "already_member"):
        raise HTTPException(status_code=409, detail="User already has access to this board.")
    return member


@router.patch("/{board_id}/members/{member_user_id}", response_model=BoardMemberRead)
async def update_member_role(
    board_id: uuid.UUID,
    member_user_id: uuid.UUID,
    body: UpdateMemberRole,
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    board = await board_service.get_board_for_settings(session, board_id, user.id)
    if board is None:
        raise HTTPException(status_code=404)
    result = await board_service.update_member_role(session, board, member_user_id, body.role)
    if result is None:
        raise HTTPException(status_code=404)
    return result


@router.delete("/{board_id}/members/{member_user_id}", status_code=204)
async def remove_member(
    board_id: uuid.UUID,
    member_user_id: uuid.UUID,
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    board = await board_service.get_board_for_settings(session, board_id, user.id)
    if board is None:
        raise HTTPException(status_code=404)
    removed = await board_service.remove_board_member(session, board, member_user_id)
    if not removed:
        raise HTTPException(status_code=404)


# ── WebSocket ──────────────────────────────────────────────────────────────────

@router.websocket("/{board_id}/ws")
async def board_websocket(
    board_id: uuid.UUID,
    websocket: WebSocket,
    token: str = Query(...),
    session: AsyncSession = Depends(get_async_session),
):
    user = await get_user_from_ws_token(token, session)
    if user is None:
        await websocket.close(code=1008)
        return

    board = await board_service.get_board_for_user(session, board_id, user.id)
    if board is None:
        await websocket.close(code=1008)
        return

    await manager.connect(board_id, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(board_id, websocket)
