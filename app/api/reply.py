from fastapi import APIRouter
from app.models.context_models import ReplyBody
from app.engine.decision_engine import process_reply

router = APIRouter()

@router.post("/reply")
async def reply(body: ReplyBody):
    return process_reply(body)
