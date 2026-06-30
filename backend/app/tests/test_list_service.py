"""Tests for list position/reordering logic in list_service."""
import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models import List
from app.schemas.list import ListCreate, ListUpdate
from app.services import list_service


async def _lists_for_user(session: AsyncSession, user_id: uuid.UUID) -> list[List]:
    result = await session.execute(
        select(List).where(List.owner_id == user_id).order_by(List.position)
    )
    return list(result.scalars().all())


class TestCreateList:
    async def test_first_list_gets_position_zero(self, session: AsyncSession, user):
        lst = await list_service.create_list(session, ListCreate(name="First"), user.id)
        assert lst.position == 0

    async def test_appends_at_end(self, session: AsyncSession, user):
        l1 = await list_service.create_list(session, ListCreate(name="L1"), user.id)
        l2 = await list_service.create_list(session, ListCreate(name="L2"), user.id)
        l3 = await list_service.create_list(session, ListCreate(name="L3"), user.id)
        assert l1.position == 0
        assert l2.position == 1
        assert l3.position == 2


class TestReorderList:
    async def test_move_forward(self, session: AsyncSession, user):
        l0 = await list_service.create_list(session, ListCreate(name="L0"), user.id)
        l1 = await list_service.create_list(session, ListCreate(name="L1"), user.id)
        l2 = await list_service.create_list(session, ListCreate(name="L2"), user.id)

        lst = await list_service.get_list_for_user(session, l0.id, user.id)
        await list_service.update_list(session, lst, ListUpdate(position=2), user.id)

        lists = await _lists_for_user(session, user.id)
        assert [l.name for l in lists] == ["L1", "L2", "L0"]

    async def test_move_backward(self, session: AsyncSession, user):
        l0 = await list_service.create_list(session, ListCreate(name="L0"), user.id)
        l1 = await list_service.create_list(session, ListCreate(name="L1"), user.id)
        l2 = await list_service.create_list(session, ListCreate(name="L2"), user.id)

        lst = await list_service.get_list_for_user(session, l2.id, user.id)
        await list_service.update_list(session, lst, ListUpdate(position=0), user.id)

        lists = await _lists_for_user(session, user.id)
        assert [l.name for l in lists] == ["L2", "L0", "L1"]


class TestDeleteList:
    async def test_closes_gap(self, session: AsyncSession, user):
        l0 = await list_service.create_list(session, ListCreate(name="L0"), user.id)
        l1 = await list_service.create_list(session, ListCreate(name="L1"), user.id)
        l2 = await list_service.create_list(session, ListCreate(name="L2"), user.id)

        lst = await list_service.get_list_for_user(session, l1.id, user.id)
        await list_service.delete_list(session, lst)

        lists = await _lists_for_user(session, user.id)
        assert [l.name for l in lists] == ["L0", "L2"]
        assert [l.position for l in lists] == [0, 1]
