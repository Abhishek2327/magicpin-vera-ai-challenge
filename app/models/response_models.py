from pydantic import BaseModel
from typing import List, Optional

class ComposedMessage(BaseModel):
    conversation_id: str
    merchant_id: str
    customer_id: Optional[str] = None
    send_as: str
    trigger_id: str
    body: str
    cta: str
    suppression_key: str
    rationale: str

class ActionResponse(BaseModel):
    actions: List[ComposedMessage]
