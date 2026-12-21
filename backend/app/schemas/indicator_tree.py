from enum import Enum
from pydantic import BaseModel, Field
class SignalModality(str,Enum):
    HARD_STOCK_SHOW="HARD_STOCK_SHOW"
    HARD_CONSUMABLE_TRIGGER="HARD_CONSUMABLE_TRIGGER"
    PEACE_HARD_BRAKE="PEACE_HARD_BRAKE"
    NARRATIVE_SOFT="NARRATIVE_SOFT"
class Indicator(BaseModel):
    id:str
    title:str
    description:str=""
    dimension:str
    modality:SignalModality
    selected:bool=True
    days_active:int=0
    source_ids:list[str]=Field(default_factory=list)
class IndicatorTree(BaseModel):
    hypothesis:str
    window_days:int=Field(default=30,ge=1,le=365)
    indicators:list[Indicator]
