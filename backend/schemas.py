from datetime import datetime
from typing import Optional
from pydantic import BaseModel

class UserCreate(BaseModel):
    name: str
    phone: str
    password: str
    ward: str
    role: str = "resident"

class UserOut(BaseModel):
    id: int
    name: str
    phone: str
    role: str
    ward: str
    model_config = {"from_attributes": True}

class ComplaintCreate(BaseModel):
    ward: str
    lat: float
    lng: float
    description: str

class ComplaintOut(ComplaintCreate):
    id: int
    status: str
    created_at: datetime
    assigned_worker: Optional[int] = None
    model_config = {"from_attributes": True}