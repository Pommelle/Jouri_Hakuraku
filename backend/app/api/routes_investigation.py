from uuid import uuid4
from fastapi import APIRouter,BackgroundTasks,HTTPException
from pydantic import BaseModel,Field
from app.workflow.graph import runtime
from app.services.persistence import checkpoint_store
router=APIRouter()
class StartRequest(BaseModel):
    hypothesis:str=Field(min_length=5)
    window_days:int=Field(default=30,ge=1,le=365)
    source_ids:list[str]=[]
    regenerate:bool=False
    worker_provider_id:str|None=None
    master_provider_id:str|None=None
@router.post("/start")
async def start(req:StartRequest,background:BackgroundTasks):
    tid=str(uuid4()); runtime.states[tid]={"thread_id":tid,"stage":"starting","hypothesis":req.hypothesis,"window_days":req.window_days,"source_ids":req.source_ids,"evidence":[],"debate":[],"errors":[]}; await runtime.persist(tid); background.add_task(runtime.start,tid,req.hypothesis,req.window_days,req.regenerate); return {"thread_id":tid,"status":"planner_running"}
@router.get("/{thread_id}/state")
async def state(thread_id:str):
    if thread_id not in runtime.states:
        recovered=await checkpoint_store.get_state(thread_id)
        if recovered: runtime.states[thread_id]=recovered
    if thread_id not in runtime.states: raise HTTPException(404,"investigation not found")
    return runtime.states[thread_id]

@router.post("/{thread_id}/retry")
async def retry(thread_id:str,background:BackgroundTasks):
    if thread_id not in runtime.states:
        recovered=await checkpoint_store.get_state(thread_id)
        if recovered: runtime.states[thread_id]=recovered
    state=runtime.states.get(thread_id)
    if not state: raise HTTPException(404,"investigation not found")
    if state.get("stage") == "report":
        raise HTTPException(409,"investigation is already complete")
    if state.get("stage") == "hitl":
        return {"thread_id":thread_id,"status":"awaiting_tree_approval"}
    if state.get("tree") and state.get("stage") in {"collector","debate","failed"}:
        background.add_task(runtime.approve,thread_id,state["tree"])
    else:
        background.add_task(runtime.start,thread_id,state["hypothesis"],state["window_days"])
    return {"thread_id":thread_id,"status":"retry_started"}
