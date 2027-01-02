import uuid
from typing import Any, Literal

from pydantic import BaseModel, Field


class TriageRequest(BaseModel):
    title: str = Field(..., max_length=300)
    description: str = Field(..., max_length=8000)
    environment: str = Field(default="production", max_length=50)
    reporter: str | None = Field(default=None, max_length=100)
    session_id: uuid.UUID = Field(default_factory=uuid.uuid4)
    return_state: bool = False
    return_metadata: bool = False


class ResumeDecision(BaseModel):
    type: Literal["approve", "reject", "edit"]
    message: str | None = None
    edited_action: dict[str, Any] | None = None


class ResumeTriageRequest(BaseModel):
    session_id: uuid.UUID
    decisions: list[ResumeDecision]
    return_state: bool = False
    return_metadata: bool = False
