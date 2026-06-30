import uuid
from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel

from app.schemas.task import TaskRead

SortOrder = Literal["creation", "priority", "importance", "combined"]


class ListCreate(BaseModel):
    name: str
    sort_order: SortOrder = "creation"


class ListUpdate(BaseModel):
    name: Optional[str] = None
    position: Optional[int] = None
    sort_order: Optional[SortOrder] = None


class ListRead(BaseModel):
    id: uuid.UUID
    name: str
    position: int
    sort_order: SortOrder
    board_id: uuid.UUID
    created_at: datetime
    tasks: list[TaskRead] = []

    model_config = {"from_attributes": True}
