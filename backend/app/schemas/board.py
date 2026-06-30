import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class BoardCreate(BaseModel):
    name: str
    description: Optional[str] = None
    project_code: Optional[str] = None


class BoardUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    project_code: Optional[str] = None  # owner-only; enforced in router


class BoardRead(BaseModel):
    id: uuid.UUID
    name: str
    description: Optional[str] = None
    project_code: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}
