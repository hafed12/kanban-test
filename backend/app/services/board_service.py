import uuid
from typing import Optional

from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.board import Board
from app.models.board_member import BoardMember
from app.models.user import User
from app.schemas.board import BoardCreate, BoardUpdate
from app.schemas.board_member import BoardMemberRead, MemberRole


# ── Access helpers ─────────────────────────────────────────────────────────────

def _member_join(user_id: uuid.UUID):
    return BoardMember, and_(
        Board.id == BoardMember.board_id,
        BoardMember.user_id == user_id,
    )


async def get_boards_for_user(session: AsyncSession, user_id: uuid.UUID) -> list[Board]:
    bm_cls, bm_cond = _member_join(user_id)
    result = await session.execute(
        select(Board)
        .outerjoin(bm_cls, bm_cond)
        .where(or_(Board.owner_id == user_id, BoardMember.user_id.isnot(None)))
        .order_by(Board.created_at)
    )
    return list(result.scalars().all())


async def get_board_for_user(
    session: AsyncSession, board_id: uuid.UUID, user_id: uuid.UUID
) -> Optional[Board]:
    """Read access: any role (owner/member/viewer) or creator."""
    bm_cls, bm_cond = _member_join(user_id)
    result = await session.execute(
        select(Board)
        .outerjoin(bm_cls, bm_cond)
        .where(Board.id == board_id, or_(Board.owner_id == user_id, BoardMember.user_id.isnot(None)))
    )
    return result.scalar_one_or_none()


async def get_board_for_writer(
    session: AsyncSession, board_id: uuid.UUID, user_id: uuid.UUID
) -> Optional[Board]:
    """Write access for lists: creator or role=owner."""
    bm_cls, bm_cond = _member_join(user_id)
    result = await session.execute(
        select(Board)
        .outerjoin(bm_cls, bm_cond)
        .where(
            Board.id == board_id,
            or_(
                Board.owner_id == user_id,
                and_(BoardMember.user_id.isnot(None), BoardMember.role == "owner"),
            ),
        )
    )
    return result.scalar_one_or_none()


async def get_board_as_owner(
    session: AsyncSession, board_id: uuid.UUID, user_id: uuid.UUID
) -> Optional[Board]:
    """Settings access: creator only (for delete and board-level settings)."""
    result = await session.execute(
        select(Board).where(Board.id == board_id, Board.owner_id == user_id)
    )
    return result.scalar_one_or_none()


async def get_board_for_settings(
    session: AsyncSession, board_id: uuid.UUID, user_id: uuid.UUID
) -> Optional[Board]:
    """Settings access: creator OR role=owner."""
    bm_cls, bm_cond = _member_join(user_id)
    result = await session.execute(
        select(Board)
        .outerjoin(bm_cls, bm_cond)
        .where(
            Board.id == board_id,
            or_(
                Board.owner_id == user_id,
                and_(BoardMember.user_id.isnot(None), BoardMember.role == "owner"),
            ),
        )
    )
    return result.scalar_one_or_none()


# ── Board CRUD ─────────────────────────────────────────────────────────────────

async def create_board(
    session: AsyncSession, data: BoardCreate, user_id: uuid.UUID
) -> Board:
    board = Board(
        name=data.name,
        description=data.description,
        project_code=data.project_code,
        owner_id=user_id,
    )
    session.add(board)
    await session.commit()
    await session.refresh(board)
    return board


async def update_board(session: AsyncSession, board: Board, data: BoardUpdate) -> Board:
    if data.name is not None:
        board.name = data.name
    if data.description is not None:
        board.description = data.description
    if data.project_code is not None:
        board.project_code = data.project_code
    await session.commit()
    await session.refresh(board)
    return board


async def delete_board(session: AsyncSession, board: Board) -> None:
    await session.delete(board)
    await session.commit()


# ── Member management ──────────────────────────────────────────────────────────

async def list_board_members(
    session: AsyncSession, board: Board
) -> list[BoardMemberRead]:
    owner_row = await session.execute(select(User).where(User.id == board.owner_id))
    creator = owner_row.scalar_one()

    members_result = await session.execute(
        select(User, BoardMember.role, BoardMember.joined_at)
        .join(BoardMember, User.id == BoardMember.user_id)
        .where(BoardMember.board_id == board.id)
    )
    rows = members_result.all()

    out: list[BoardMemberRead] = [
        BoardMemberRead(
            user_id=creator.id,
            email=creator.email,
            role="owner",
            is_creator=True,
            joined_at=board.created_at,
        )
    ]
    for row in rows:
        out.append(
            BoardMemberRead(
                user_id=row.User.id,
                email=row.User.email,
                role=row.role,
                is_creator=False,
                joined_at=row.joined_at,
            )
        )
    return out


async def add_board_member(
    session: AsyncSession, board: Board, email: str, role: MemberRole = "member"
) -> tuple[Optional[BoardMemberRead], str]:
    user_row = await session.execute(select(User).where(User.email == email))
    user = user_row.scalar_one_or_none()
    if user is None:
        return None, "user_not_found"
    if user.id == board.owner_id:
        return None, "already_owner"
    existing = await session.get(BoardMember, (board.id, user.id))
    if existing:
        return None, "already_member"

    member = BoardMember(board_id=board.id, user_id=user.id, role=role)
    session.add(member)
    await session.commit()
    await session.refresh(member)

    return (
        BoardMemberRead(
            user_id=user.id,
            email=user.email,
            role=role,
            is_creator=False,
            joined_at=member.joined_at,
        ),
        "ok",
    )


async def update_member_role(
    session: AsyncSession, board: Board, member_user_id: uuid.UUID, role: MemberRole
) -> Optional[BoardMemberRead]:
    if member_user_id == board.owner_id:
        return None  # creator role is immutable

    member = await session.get(BoardMember, (board.id, member_user_id))
    if member is None:
        return None

    user_row = await session.execute(select(User).where(User.id == member_user_id))
    user = user_row.scalar_one_or_none()
    if user is None:
        return None

    member.role = role
    await session.commit()
    await session.refresh(member)

    return BoardMemberRead(
        user_id=user.id,
        email=user.email,
        role=role,
        is_creator=False,
        joined_at=member.joined_at,
    )


async def remove_board_member(
    session: AsyncSession, board: Board, member_user_id: uuid.UUID
) -> bool:
    if member_user_id == board.owner_id:
        return False  # can't remove creator
    member = await session.get(BoardMember, (board.id, member_user_id))
    if member is None:
        return False
    await session.delete(member)
    await session.commit()
    return True
