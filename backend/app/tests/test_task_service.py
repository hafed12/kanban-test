"""Tests for position/reordering and transfer logic in task_service."""
import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import List, Task
from app.schemas.task import TaskCreate, TaskUpdate
from app.services import task_service


async def _make_task(session: AsyncSession, list_id: uuid.UUID, name: str, position: int) -> Task:
    t = Task(name=name, position=position, list_id=list_id)
    session.add(t)
    await session.commit()
    await session.refresh(t)
    return t


async def _tasks_in_list(session: AsyncSession, list_id: uuid.UUID) -> list[Task]:
    from sqlalchemy import select
    result = await session.execute(
        select(Task).where(Task.list_id == list_id).order_by(Task.position)
    )
    return list(result.scalars().all())


class TestCreateTask:
    async def test_appends_to_end(self, session: AsyncSession, lst: List, user):
        t1 = await task_service.create_task(session, lst.id, TaskCreate(name="A"), user.id)
        t2 = await task_service.create_task(session, lst.id, TaskCreate(name="B"), user.id)
        assert t1.position == 0
        assert t2.position == 1

    async def test_returns_none_for_wrong_owner(self, session: AsyncSession, lst: List):
        result = await task_service.create_task(session, lst.id, TaskCreate(name="X"), uuid.uuid4())
        assert result is None


class TestReorderTask:
    async def test_move_forward(self, session: AsyncSession, lst: List, user):
        t0 = await _make_task(session, lst.id, "T0", 0)
        t1 = await _make_task(session, lst.id, "T1", 1)
        t2 = await _make_task(session, lst.id, "T2", 2)

        task = await task_service.get_task_for_user(session, t0.id, user.id)
        await task_service.update_task(session, task, TaskUpdate(position=2), user.id)

        tasks = await _tasks_in_list(session, lst.id)
        names = [t.name for t in tasks]
        assert names == ["T1", "T2", "T0"]

    async def test_move_backward(self, session: AsyncSession, lst: List, user):
        t0 = await _make_task(session, lst.id, "T0", 0)
        t1 = await _make_task(session, lst.id, "T1", 1)
        t2 = await _make_task(session, lst.id, "T2", 2)

        task = await task_service.get_task_for_user(session, t2.id, user.id)
        await task_service.update_task(session, task, TaskUpdate(position=0), user.id)

        tasks = await _tasks_in_list(session, lst.id)
        names = [t.name for t in tasks]
        assert names == ["T2", "T0", "T1"]

    async def test_no_gaps_after_reorder(self, session: AsyncSession, lst: List, user):
        for i in range(4):
            await _make_task(session, lst.id, f"T{i}", i)

        tasks = await _tasks_in_list(session, lst.id)
        task = await task_service.get_task_for_user(session, tasks[1].id, user.id)
        await task_service.update_task(session, task, TaskUpdate(position=3), user.id)

        updated = await _tasks_in_list(session, lst.id)
        positions = [t.position for t in updated]
        assert positions == list(range(len(positions)))


class TestTransferTask:
    async def test_transfer_to_other_list(self, session: AsyncSession, lst: List, user):
        lst2 = List(name="List 2", position=1, owner_id=user.id)
        session.add(lst2)
        await session.commit()
        await session.refresh(lst2)

        t = await _make_task(session, lst.id, "Move me", 0)
        task = await task_service.get_task_for_user(session, t.id, user.id)
        await task_service.update_task(session, task, TaskUpdate(list_id=lst2.id), user.id)

        src_tasks = await _tasks_in_list(session, lst.id)
        dst_tasks = await _tasks_in_list(session, lst2.id)
        assert not any(t2.id == t.id for t2 in src_tasks)
        assert any(t2.id == t.id for t2 in dst_tasks)

    async def test_transfer_with_position(self, session: AsyncSession, lst: List, user):
        lst2 = List(name="List 3", position=2, owner_id=user.id)
        session.add(lst2)
        await session.commit()
        await session.refresh(lst2)

        await _make_task(session, lst2.id, "D0", 0)
        await _make_task(session, lst2.id, "D1", 1)
        t = await _make_task(session, lst.id, "Mover", 0)

        task = await task_service.get_task_for_user(session, t.id, user.id)
        await task_service.update_task(session, task, TaskUpdate(list_id=lst2.id, position=1), user.id)

        dst_tasks = await _tasks_in_list(session, lst2.id)
        assert dst_tasks[1].name == "Mover"
        positions = [t2.position for t2 in dst_tasks]
        assert positions == list(range(len(positions)))

    async def test_source_list_positions_compact_after_transfer(self, session: AsyncSession, lst: List, user):
        lst2 = List(name="List 4", position=3, owner_id=user.id)
        session.add(lst2)
        await session.commit()
        await session.refresh(lst2)

        t0 = await _make_task(session, lst.id, "S0", 0)
        t1 = await _make_task(session, lst.id, "S1", 1)
        t2 = await _make_task(session, lst.id, "S2", 2)

        task = await task_service.get_task_for_user(session, t1.id, user.id)
        await task_service.update_task(session, task, TaskUpdate(list_id=lst2.id), user.id)

        src_tasks = await _tasks_in_list(session, lst.id)
        positions = [t2.position for t2 in src_tasks]
        assert positions == list(range(len(positions)))


class TestDeleteTask:
    async def test_closes_gap(self, session: AsyncSession, lst: List, user):
        t0 = await _make_task(session, lst.id, "T0", 0)
        t1 = await _make_task(session, lst.id, "T1", 1)
        t2 = await _make_task(session, lst.id, "T2", 2)

        task = await task_service.get_task_for_user(session, t1.id, user.id)
        await task_service.delete_task(session, task)

        tasks = await _tasks_in_list(session, lst.id)
        assert [t.name for t in tasks] == ["T0", "T2"]
        assert [t.position for t in tasks] == [0, 1]
