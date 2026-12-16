from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class EvidenceCustodyCreate(BaseModel):
    to_user_id: int
    action: Literal["ACQUIRED", "TRANSFERRED", "RETURNED"]
    notes: str | None = None


class EvidenceCustodyResponse(BaseModel):
    id: int
    evidence_id: int
    from_user_id: int | None
    to_user_id: int
    action: str
    notes: str | None
    created_by: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)