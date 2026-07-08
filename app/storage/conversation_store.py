from typing import Dict, Any


class ConversationStore:
    def __init__(self):
        self.conversations: Dict[str, Any] = {}

    def save(self, conversation_id: str, data: Dict[str, Any]):
        self.conversations[conversation_id] = data

    def get(self, conversation_id: str):
        return self.conversations.get(conversation_id)

    def all(self):
        return self.conversations


conversation_store = ConversationStore()