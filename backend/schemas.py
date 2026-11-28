"""JSON shapes: what the browser may send, and what the API sends back."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

Preference = Literal["daily", "weekly", "monthly"]


class RecordCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=100)
    email: EmailStr


class PreferenceUpdate(BaseModel):
    preference: Preference


class RecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    preference: str | None
    created_at: datetime
