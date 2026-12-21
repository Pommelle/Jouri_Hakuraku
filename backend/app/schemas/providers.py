from typing import Literal
from pydantic import BaseModel, Field, SecretStr

ModelRole=Literal["worker","master"]
class ProviderConfigIn(BaseModel):
    provider_id:str=Field(min_length=1,max_length=80)
    endpoint:str=Field(min_length=8)
    model_name:str=Field(min_length=1)
    role:ModelRole="worker"
    api_key:SecretStr|None=None
    api_key_ref:str|None=None
    timeout_seconds:int=Field(default=60,ge=5,le=300)
    enabled:bool=True
class ProviderStatus(BaseModel):
    provider_id:str
    endpoint:str
    model_name:str
    role:ModelRole
    enabled:bool
    configured:bool
    last_probe:str|None=None
    probe_status:str="unknown"
    error:str|None=None
class ProviderProbeRequest(BaseModel):
    config:ProviderConfigIn
class ProviderProbeResult(BaseModel):
    ok:bool
    provider_id:str
    role:ModelRole
    model_name:str
    latency_ms:int|None=None
    message:str
