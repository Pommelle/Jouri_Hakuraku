from fastapi import APIRouter
from app.schemas.sources import SourceConfigIn,SourceProbeRequest
from app.services.source_service import source_service
router=APIRouter()
@router.post("")
async def save_source(config:SourceConfigIn): return source_service.save(config)
@router.get("")
async def list_sources(): return {"items":source_service.list()}
@router.post("/probe")
async def probe_source(request:SourceProbeRequest): return await source_service.probe(request.config)
