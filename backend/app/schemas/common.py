from datetime import datetime, timezone
from pydantic import BaseModel, Field

def utc_now()->datetime:
    return datetime.now(timezone.utc)

class ApiError(BaseModel):
    code:str
    message:str
    retryable:bool=False
    stage:str|None=None

class EventEnvelope(BaseModel):
    event_id:str
    thread_id:str
    event:str
    stage:str
    created_at:datetime=Field(default_factory=utc_now)
    data:dict
