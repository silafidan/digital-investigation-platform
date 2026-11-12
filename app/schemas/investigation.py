
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict


class InvestigationCreate(BaseModel): #kullanıcın yeni kayıt oluştururken göndereceği alan
    title: str
    description: str | None = None


class InvestigationResponse(BaseModel): #API'nin kayıt oluşturduktan sonra döndüreceği alanalr 
    id: int
    title: str
    description: str | None
    status: str
    created_by: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class InvestigationUpdate(BaseModel):
    status: Literal["pending", "in_progress", "completed"]