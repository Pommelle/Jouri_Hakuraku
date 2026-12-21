from enum import Enum
from pydantic import BaseModel,Field
from .evidence import Evidence
class Verdict(str,Enum):
    IMMINENT_STRIKE="IMMINENT_STRIKE"
    COERCIVE_STACKING="COERCIVE_STACKING"
    ROUTINE_FRICTION="ROUTINE_FRICTION"
class DebateMessage(BaseModel):
    team:str
    round:int
    text:str
    evidence_ids:list[str]=Field(default_factory=list)
class Report(BaseModel):
    verdict:Verdict
    confidence:int
    stock_ratio:float
    trigger_count:int
    brake_count:int
    say_do_gap:int
    fatigue:bool
    evidence:list[Evidence]=Field(default_factory=list)
    debate:list[DebateMessage]=Field(default_factory=list)
    watchlist:list[str]=Field(default_factory=list)
    rule_version:str="2026.11"
    markdown:str=""
