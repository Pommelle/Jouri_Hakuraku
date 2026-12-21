from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes_investigation import router as investigation_router
from app.api.routes_hitl import router as hitl_router
from app.api.routes_stream import router as stream_router
from app.api.routes_providers import router as providers_router
from app.api.routes_sources import router as sources_router
from app.config.settings import settings
from app.services.persistence import checkpoint_store,event_bus
from app.services.model_gateway import model_gateway

app=FastAPI(title="Jouri Hakuraku OSINT Engine",version="0.2.0")
app.add_middleware(CORSMiddleware,allow_origins=settings.cors_origins,allow_origin_regex=r"^https?://.*",allow_credentials=True,allow_methods=["*"],allow_headers=["*"])
app.include_router(providers_router,prefix="/api/providers",tags=["providers"])
app.include_router(sources_router,prefix="/api/sources",tags=["sources"])
app.include_router(investigation_router,prefix="/api/investigations",tags=["investigations"])
app.include_router(hitl_router,prefix="/api/investigations",tags=["hitl"])
app.include_router(stream_router,prefix="/api/investigations",tags=["stream"])

@app.on_event("startup")
async def startup():
    await checkpoint_store.connect()
    await event_bus.connect()
    model_gateway.configure_defaults(settings.model_endpoint,settings.model_api_key,settings.worker_model_name,settings.master_model_name,settings.model_timeout_seconds)

@app.get("/health")
@app.get("/api/health")
async def health():
    return {"status":"ok","service":"jouri-backend","version":"0.2.0","providers":model_gateway.statuses(),"persistence":"degraded" if checkpoint_store.degraded else "ready","event_bus":"degraded" if event_bus.degraded else "ready"}
