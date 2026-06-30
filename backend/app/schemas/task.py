import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class TaskCreate(BaseModel):
    name: str
    description: Optional[str] = None
    story_points: Optional[int] = None
    estimated_hours: Optional[float] = Field(default=None, ge=0)
    priority: int = Field(default=3, ge=1, le=5)  # 1=low .. 5=high
    importance: int = Field(default=3, ge=1, le=5)  # 1=low .. 5=high
    submission_date: Optional[datetime] = None
    assigned_to_id: Optional[uuid.UUID] = None
    review_by_id: Optional[uuid.UUID] = None
    # owned_by is set automatically to the creating user


class TaskUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    story_points: Optional[int] = None
    estimated_hours: Optional[float] = Field(default=None, ge=0)
    priority: Optional[int] = Field(default=None, ge=1, le=5)
    importance: Optional[int] = Field(default=None, ge=1, le=5)
    position: Optional[int] = None
    list_id: Optional[uuid.UUID] = None
    submission_date: Optional[datetime] = None
    assigned_to_id: Optional[uuid.UUID] = None
    review_by_id: Optional[uuid.UUID] = None
    owned_by_id: Optional[uuid.UUID] = None


class TaskRead(BaseModel):
    id: uuid.UUID
    task_number: Optional[str] = None
    name: str
    description: Optional[str] = None
    story_points: Optional[int] = None
    estimated_hours: Optional[float] = None
    priority: int
    importance: int
    position: int
    submission_date: Optional[datetime] = None
    assigned_to_id: Optional[uuid.UUID] = None
    review_by_id: Optional[uuid.UUID] = None
    owned_by_id: Optional[uuid.UUID] = None
    list_id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
