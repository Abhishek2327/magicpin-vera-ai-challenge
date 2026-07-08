from pydantic import BaseModel
from typing import Any, List, Optional

class ContextInputModel(BaseModel):
    scope: str
    context_id: str
    version: int
    payload: dict
    delivered_at: str

class TickBody(BaseModel):
    now: str
    available_triggers: List[str] = []

class ReplyBody(BaseModel):
    conversation_id: str
    merchant_id: Optional[str] = None
    customer_id: Optional[str] = None
    from_role: str
    message: str
    received_at: str
    turn_number: int

class CategoryContext(BaseModel):
    pass

class MerchantContext(BaseModel):
    pass

class TriggerContext(BaseModel):
    pass

class CustomerContext(BaseModel):
    pass
