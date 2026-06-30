import uuid
from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, EmailStr

MemberRole = Literal["owner", "member", "viewer"]


class InviteMember(BaseModel):
    email: EmailStr
    role: MemberRole = "member"


class UpdateMemberRole(BaseModel):
    role: MemberRole


class BoardMemberRead(BaseModel):
    user_id: uuid.UUID
    email: str
    role: MemberRole
    is_creator: bool  # True only for the original board creator
    joined_at: Optional[datetime] = None
