from app.models.response_models import ComposedMessage

# Thread-safe in-memory cache for suppression keys
_suppressed_keys = set()

def filter_suppressed(message: ComposedMessage) -> bool:
    """
    Checks if a message's suppression key has already been processed.
    Returns True if the message should be suppressed.
    """
    if not message.suppression_key:
        return False
    return message.suppression_key in _suppressed_keys

def record_sent(suppression_key: str) -> None:
    """
    Records a suppression key to mark it as sent.
    """
    if suppression_key:
        _suppressed_keys.add(suppression_key)

def clear_suppressions() -> None:
    """
    Clears all active suppression keys.
    """
    _suppressed_keys.clear()
