from fastapi import APIRouter
from app.models.context_models import TickBody
from app.engine.decision_engine import process_tick

router = APIRouter()


@router.post("/tick")
async def tick(body: TickBody):
    return process_tick(body)