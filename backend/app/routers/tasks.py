import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import current_active_user
from app.database import get_async_session
from app.models.user import User
from app.schemas.task import TaskCreate, TaskRead, TaskUpdate
from app.services import task_service
from app.websocket import manager

router = APIRouter(tags=["tasks"])


@router.post("/lists/{list_id}/tasks", response_model=TaskRead, status_code=201)
async def create_task(
    list_id: uuid.UUID,
    data: TaskCreate,
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    task = await task_service.create_task(session, list_id, data, user.id)
    if task is None:
        raise HTTPException(status_code=404)
    board_id = await task_service.get_task_board_id(session, task)
    if board_id:
        await manager.broadcast(board_id, {"type": "refresh"})
    return task


@router.patch("/tasks/{task_id}", response_model=TaskRead)
async def update_task(
    task_id: uuid.UUID,
    data: TaskUpdate,
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    task = await task_service.get_task_for_writer(session, task_id, user.id)
    if task is None:
        raise HTTPException(status_code=404)
    board_id = await task_service.get_task_board_id(session, task)
    result = await task_service.update_task(session, task, data, user.id)
    if board_id:
        await manager.broadcast(board_id, {"type": "refresh"})
    return result


@router.delete("/tasks/{task_id}", status_code=204)
async def delete_task(
    task_id: uuid.UUID,
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    task = await task_service.get_task_for_writer(session, task_id, user.id)
    if task is None:
        raise HTTPException(status_code=404)
    board_id = await task_service.get_task_board_id(session, task)
    await task_service.delete_task(session, task)
    if board_id:
        await manager.broadcast(board_id, {"type": "refresh"})


@router.get("/tasks", response_model=list[TaskRead])
async def search_tasks(
    search: Optional[str] = Query(default=None),
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    if not search:
        return []
    return await task_service.search_tasks_for_user(session, user.id, search)
