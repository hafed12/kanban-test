import uuid
from typing import Optional

from sqlalchemy import and_, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.board import Board
from app.models.board_member import BoardMember
from app.models.list import List
from app.schemas.list import ListCreate, ListUpdate


def _member_join(user_id: uuid.UUID):
    return BoardMember, and_(
        Board.id == BoardMember.board_id,
        BoardMember.user_id == user_id,
    )


def _read_where(user_id: uuid.UUID):
    """Any board access (owner/member/viewer or creator)."""
    return or_(Board.owner_id == user_id, BoardMember.user_id.isnot(None))


def _write_list_where(user_id: uuid.UUID):
    """Create/delete lists: creator or role=owner."""
    return or_(
        Board.owner_id == user_id,
        and_(BoardMember.user_id.isnot(None), BoardMember.role == "owner"),
    )


def _apply_sort_order(lst: List) -> None:
    """Re-order an already-loaded list's tasks according to its sort_order.
    Tasks load in position order by default (relationship order_by); this
    re-sorts the in-memory collection only — no extra query, no DB write.
    """
    if lst.sort_order == "priority":
        lst.tasks.sort(key=lambda t: (-t.priority, t.position))
    elif lst.sort_order == "importance":
        lst.tasks.sort(key=lambda t: (-t.importance, t.position))
    elif lst.sort_order == "combined":
        lst.tasks.sort(key=lambda t: (-(t.priority + t.importance), t.position))
    # "creation" — already in position order


async def get_lists_for_board(
    session: AsyncSession, board_id: uuid.UUID, user_id: uuid.UUID
) -> list[List]:
    bm_cls, bm_cond = _member_join(user_id)
    result = await session.execute(
        select(List)
        .join(Board, List.board_id == Board.id)
        .outerjoin(bm_cls, bm_cond)
        .where(List.board_id == board_id, _read_where(user_id))
        .options(selectinload(List.tasks))
        .order_by(List.position)
    )
    lists = list(result.scalars().all())
    for lst in lists:
        _apply_sort_order(lst)
    return lists


async def get_list_for_reader(
    session: AsyncSession, list_id: uuid.UUID, user_id: uuid.UUID
) -> Optional[List]:
    """Read-access list lookup (all roles)."""
    bm_cls, bm_cond = _member_join(user_id)
    result = await session.execute(
        select(List)
        .join(Board, List.board_id == Board.id)
        .outerjoin(bm_cls, bm_cond)
        .where(List.id == list_id, _read_where(user_id))
        .options(selectinload(List.tasks))
    )
    lst = result.scalar_one_or_none()
    if lst is not None:
        _apply_sort_order(lst)
    return lst


async def get_list_for_writer(
    session: AsyncSession, list_id: uuid.UUID, user_id: uuid.UUID
) -> Optional[List]:
    """Write-access list lookup (creator or role=owner)."""
    bm_cls, bm_cond = _member_join(user_id)
    result = await session.execute(
        select(List)
        .join(Board, List.board_id == Board.id)
        .outerjoin(bm_cls, bm_cond)
        .where(List.id == list_id, _write_list_where(user_id))
        .options(selectinload(List.tasks))
    )
    lst = result.scalar_one_or_none()
    if lst is not None:
        _apply_sort_order(lst)
    return lst


# Keep old name as alias so boards.py router still works
get_list_for_user = get_list_for_writer


async def _fetch_list(session: AsyncSession, list_id: uuid.UUID) -> List:
    result = await session.execute(
        select(List).where(List.id == list_id).options(selectinload(List.tasks))
    )
    lst = result.scalar_one()
    _apply_sort_order(lst)
    return lst


async def create_list(session: AsyncSession, data: ListCreate, board_id: uuid.UUID) -> List:
    result = await session.execute(
        select(List).where(List.board_id == board_id).order_by(List.position.desc()).limit(1)
    )
    last = result.scalar_one_or_none()
    next_position = (last.position + 1) if last else 0

    lst = List(
        name=data.name,
        position=next_position,
        sort_order=data.sort_order,
        board_id=board_id,
    )
    session.add(lst)
    await session.commit()
    return await _fetch_list(session, lst.id)


async def update_list(session: AsyncSession, lst: List, data: ListUpdate) -> List:
    if data.name is not None:
        lst.name = data.name
    if data.sort_order is not None:
        lst.sort_order = data.sort_order

    if data.position is not None and data.position != lst.position:
        old_pos = lst.position
        new_pos = data.position
        board_id = lst.board_id

        if new_pos > old_pos:
            await session.execute(
                update(List)
                .where(List.board_id == board_id, List.position > old_pos, List.position <= new_pos)
                .values(position=List.position - 1)
            )
        else:
            await session.execute(
                update(List)
                .where(List.board_id == board_id, List.position >= new_pos, List.position < old_pos)
                .values(position=List.position + 1)
            )
        lst.position = new_pos

    await session.commit()
    return await _fetch_list(session, lst.id)


async def delete_list(session: AsyncSession, lst: List) -> None:
    board_id = lst.board_id
    old_pos = lst.position
    await session.delete(lst)
    await session.flush()

    await session.execute(
        update(List)
        .where(List.board_id == board_id, List.position > old_pos)
        .values(position=List.position - 1)
    )
    await session.commit()
