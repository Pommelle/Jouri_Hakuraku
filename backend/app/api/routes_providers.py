from fastapi import APIRouter
from app.schemas.providers import ProviderConfigIn,ProviderProbeRequest
from app.services.model_gateway import model_gateway
router=APIRouter()
@router.post("")
async def save_provider(config:ProviderConfigIn):
    if config.api_key is not None and not config.api_key.get_secret_value():
        existing=model_gateway.providers.get(config.provider_id)
        if existing:
            config=config.model_copy(update={"api_key":existing.api_key,"api_key_ref":existing.api_key_ref})
    model_gateway.save(config); return {"status":"saved","provider_id":config.provider_id}
@router.get("")
async def list_providers(): return {"items":model_gateway.statuses()}
@router.post("/test")
async def test_provider(request:ProviderProbeRequest): return await model_gateway.probe(request.config)
