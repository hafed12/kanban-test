import uuid
from typing import Optional

from sqlalchemy import and_, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.board import Board
from app.models.board_member import BoardMember
from app.models.list import List
from app.models.task import Task
from app.schemas.task import TaskCreate, TaskUpdate


def _member_join(user_id: uuid.UUID):
    return BoardMember, and_(
        Board.id == BoardMember.board_id,
        BoardMember.user_id == user_id,
    )


def _read_where(user_id: uuid.UUID):
    return or_(Board.owner_id == user_id, BoardMember.user_id.isnot(None))


def _write_task_where(user_id: uuid.UUID):
    """Create/edit/delete tasks: creator, role=owner, or role=member."""
    return or_(
        Board.owner_id == user_id,
        and_(
            BoardMember.user_id.isnot(None),
            BoardMember.role.in_(["owner", "member"]),
        ),
    )


async def get_task_for_user(
    session: AsyncSession, task_id: uuid.UUID, user_id: uuid.UUID
) -> Optional[Task]:
    """Read access (all roles)."""
    bm_cls, bm_cond = _member_join(user_id)
    result = await session.execute(
        select(Task)
        .join(List, Task.list_id == List.id)
        .join(Board, List.board_id == Board.id)
        .outerjoin(bm_cls, bm_cond)
        .where(Task.id == task_id, _read_where(user_id))
    )
    return result.scalar_one_or_none()


async def get_task_for_writer(
    session: AsyncSession, task_id: uuid.UUID, user_id: uuid.UUID
) -> Optional[Task]:
    """Write access (owner/member roles or creator)."""
    bm_cls, bm_cond = _member_join(user_id)
    result = await session.execute(
        select(Task)
        .join(List, Task.list_id == List.id)
        .join(Board, List.board_id == Board.id)
        .outerjoin(bm_cls, bm_cond)
        .where(Task.id == task_id, _write_task_where(user_id))
    )
    return result.scalar_one_or_none()


async def _get_accessible_list_for_task_write(
    session: AsyncSession, list_id: uuid.UUID, user_id: uuid.UUID
) -> Optional[List]:
    bm_cls, bm_cond = _member_join(user_id)
    result = await session.execute(
        select(List)
        .join(Board, List.board_id == Board.id)
        .outerjoin(bm_cls, bm_cond)
        .where(List.id == list_id, _write_task_where(user_id))
    )
    return result.scalar_one_or_none()


async def get_task_board_id(session: AsyncSession, task: Task) -> Optional[uuid.UUID]:
    lst = await session.get(List, task.list_id)
    return lst.board_id if lst else None


async def _next_task_number(session: AsyncSession, list_id: uuid.UUID) -> tuple[str, Board]:
    """Atomically increment board.task_counter and return the formatted task number."""
    lst = await session.get(List, list_id)
    board = await session.get(Board, lst.board_id)

    board.task_counter += 1
    await session.flush()  # write counter before we read it back

    prefix = board.project_code.strip() if board.project_code else "TASK"
    task_number = f"{prefix}-{board.task_counter:03d}"
    return task_number, board


async def create_task(
    session: AsyncSession, list_id: uuid.UUID, data: TaskCreate, user_id: uuid.UUID
) -> Optional[Task]:
    lst = await _get_accessible_list_for_task_write(session, list_id, user_id)
    if lst is None:
        return None

    result = await session.execute(
        select(Task).where(Task.list_id == list_id).order_by(Task.position.desc()).limit(1)
    )
    last = result.scalar_one_or_none()
    next_position = (last.position + 1) if last else 0

    task_number, _ = await _next_task_number(session, list_id)

    task = Task(
        task_number=task_number,
        name=data.name,
        description=data.description,
        story_points=data.story_points,
        estimated_hours=data.estimated_hours,
        priority=data.priority,
        importance=data.importance,
        submission_date=data.submission_date,
        assigned_to_id=data.assigned_to_id,
        review_by_id=data.review_by_id,
        owned_by_id=user_id,
        position=next_position,
        list_id=list_id,
    )
    session.add(task)
    await session.commit()
    await session.refresh(task)
    return task


async def update_task(
    session: AsyncSession, task: Task, data: TaskUpdate, user_id: uuid.UUID
) -> Task:
    if data.name is not None:
        task.name = data.name
    if data.description is not None:
        task.description = data.description
    if data.story_points is not None:
        task.story_points = data.story_points
    if data.estimated_hours is not None:
        task.estimated_hours = data.estimated_hours
    if data.priority is not None:
        task.priority = data.priority
    if data.importance is not None:
        task.importance = data.importance
    if data.submission_date is not None:
        task.submission_date = data.submission_date
    if data.assigned_to_id is not None:
        task.assigned_to_id = data.assigned_to_id
    if data.review_by_id is not None:
        task.review_by_id = data.review_by_id
    if data.owned_by_id is not None:
        task.owned_by_id = data.owned_by_id

    transfer = data.list_id is not None and data.list_id != task.list_id
    reorder = data.position is not None

    if transfer:
        target_list = await _get_accessible_list_for_task_write(session, data.list_id, user_id)
        if target_list is None:
            await session.commit()
            await session.refresh(task)
            return task

        old_list_id = task.list_id
        old_pos = task.position

        await session.execute(
            update(Task)
            .where(Task.list_id == old_list_id, Task.position > old_pos)
            .values(position=Task.position - 1)
        )

        if reorder:
            new_pos = data.position
        else:
            result = await session.execute(
                select(Task).where(Task.list_id == data.list_id).order_by(Task.position.desc()).limit(1)
            )
            last = result.scalar_one_or_none()
            new_pos = (last.position + 1) if last else 0

        await session.execute(
            update(Task)
            .where(Task.list_id == data.list_id, Task.position >= new_pos)
            .values(position=Task.position + 1)
        )

        task.list_id = data.list_id
        task.position = new_pos

    elif reorder and data.position != task.position:
        old_pos = task.position
        new_pos = data.position
        list_id = task.list_id

        if new_pos > old_pos:
            await session.execute(
                update(Task)
                .where(Task.list_id == list_id, Task.position > old_pos, Task.position <= new_pos)
                .values(position=Task.position - 1)
            )
        else:
            await session.execute(
                update(Task)
                .where(Task.list_id == list_id, Task.position >= new_pos, Task.position < old_pos)
                .values(position=Task.position + 1)
            )
        task.position = new_pos

    await session.commit()
    await session.refresh(task)
    return task


async def delete_task(session: AsyncSession, task: Task) -> None:
    list_id = task.list_id
    old_pos = task.position
    await session.delete(task)
    await session.flush()

    await session.execute(
        update(Task)
        .where(Task.list_id == list_id, Task.position > old_pos)
        .values(position=Task.position - 1)
    )
    await session.commit()


async def search_tasks_for_user(
    session: AsyncSession, user_id: uuid.UUID, query: str
) -> list[Task]:
    bm_cls, bm_cond = _member_join(user_id)
    result = await session.execute(
        select(Task)
        .join(List, Task.list_id == List.id)
        .join(Board, List.board_id == Board.id)
        .outerjoin(bm_cls, bm_cond)
        .where(_read_where(user_id), Task.name.ilike(f"%{query}%"))
        .order_by(Task.list_id, Task.priority, Task.position)
    )
    return list(result.scalars().all())
