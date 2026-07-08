from fastapi import APIRouter
from datetime import datetime
from app.models.context_models import ContextInputModel
from app.storage.context_store import context_store

router = APIRouter()


@router.post("/context")
async def push_context(body: ContextInputModel):
    success, current_version = context_store.save_context(
        scope=body.scope,
        context_id=body.context_id,
        version=body.version,
        payload=body.payload
    )

    if not success:
        return {
            "accepted": False,
            "reason": "stale_version",
            "current_version": current_version
        }

    return {
        "accepted": True,
        "ack_id": f"ack_{body.context_id}_v{body.version}",
        "stored_at": datetime.utcnow().isoformat() + "Z"
    }