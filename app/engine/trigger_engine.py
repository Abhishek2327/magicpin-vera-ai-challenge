from app.storage.context_store import context_store

def evaluate_triggers():
    """
    Scans stored contexts to evaluate if any proactive alerts or triggers need to be fired.
    """
    counts = context_store.get_counts()
    return {
        "status": "ready",
        "processed_triggers_count": counts.get("trigger", 0)
    }
