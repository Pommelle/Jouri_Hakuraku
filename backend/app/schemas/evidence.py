from enum import Enum
from pydantic import BaseModel,Field
from .indicator_tree import SignalModality
class AdmiraltyReliability(str,Enum):
    A="A";B="B";C="C";D="D";E="E";F="F"
class Evidence(BaseModel):
    id:str
    indicator_id:str
    title:str
    excerpt:str
    source:str
    reliability:AdmiraltyReliability=AdmiraltyReliability.C
    accuracy:int=Field(default=3,ge=1,le=6)
    modality:SignalModality
    days_active:int=0
    silence_flip:bool=False
    provenance:str="primary"
    captured_at:str
    observation_id:str|None=None
