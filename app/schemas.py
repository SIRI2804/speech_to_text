from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class TranscriptionIn(BaseModel):
    title: Optional[str] = "Untitled"
    text: str


class TranscriptionUpdate(BaseModel):
    title: Optional[str] = None
    text: Optional[str] = None


class TranscriptionOut(BaseModel):
    id: int
    title: str
    text: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True