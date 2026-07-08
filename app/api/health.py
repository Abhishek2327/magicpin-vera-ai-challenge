from fastapi import APIRouter
import time
from app.storage.context_store import context_store

router = APIRouter()

START_TIME = time.time()


@router.get("/healthz")
async def healthz():
    return {
        "status": "ok",
        "uptime_seconds": int(time.time() - START_TIME),
        "contexts_loaded": context_store.get_counts()
    }