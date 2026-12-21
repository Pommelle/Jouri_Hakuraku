from fastapi import APIRouter, BackgroundTasks, HTTPException
from app.schemas.indicator_tree import IndicatorTree
from app.services.persistence import checkpoint_store
from app.workflow.graph import runtime

router = APIRouter()


@router.post("/{thread_id}/approve-tree")
async def approve_tree(
    thread_id: str, tree: IndicatorTree, background: BackgroundTasks
):
    if thread_id not in runtime.states:
        recovered = await checkpoint_store.get_state(thread_id)
        if recovered:
            runtime.states[thread_id] = recovered
    if thread_id not in runtime.states:
        raise HTTPException(404, "investigation not found")
    if runtime.states[thread_id].get("stage") != "hitl":
        raise HTTPException(409, "investigation is not awaiting tree approval")

    ids = [i.id for i in tree.indicators]
    if len(ids) != len(set(ids)):
        raise HTTPException(422, "indicator IDs must be unique")

    selected = [i for i in tree.indicators if i.selected]
    if not any(i.modality.value == "HARD_STOCK_SHOW" for i in selected):
        raise HTTPException(422, "at least one stock indicator must remain selected")
    if not any(i.modality.value == "HARD_CONSUMABLE_TRIGGER" for i in selected):
        raise HTTPException(422, "at least one trigger indicator must remain selected")

    tree_dump = tree.model_dump()
    runtime.states[thread_id]["stage"] = "collector"
    runtime.states[thread_id]["tree"] = tree_dump
    await runtime.persist(thread_id)
    background.add_task(runtime.approve, thread_id, tree_dump)
    return {"thread_id": thread_id, "status": "collector_running"}
