from typing import Dict, Any


class ContextStore:
    def __init__(self):
        self.contexts = {
            "category": {},
            "merchant": {},
            "customer": {},
            "trigger": {}
        }

    def save_context(
        self,
        scope: str,
        context_id: str,
        version: int,
        payload: Dict[str, Any]
    ):
        existing = self.contexts[scope].get(context_id)

        if existing and existing["version"] >= version:
            return False, existing["version"]

        self.contexts[scope][context_id] = {
            "version": version,
            "payload": payload
        }

        return True, version

    def get_context(self, scope: str, context_id: str):
        return self.contexts[scope].get(context_id)

    def get_counts(self):
        return {
            "category": len(self.contexts["category"]),
            "merchant": len(self.contexts["merchant"]),
            "customer": len(self.contexts["customer"]),
            "trigger": len(self.contexts["trigger"])
        }


context_store = ContextStore()