from typing import List
import re
from app.models.response_models import ComposedMessage

def rank_actions(messages: List[ComposedMessage]) -> List[ComposedMessage]:
    """
    Ranks composed messages by calculating a relevance/engagement score for each.
    Prioritizes specific claims, numeric offers, call-to-actions, and matches preferences.
    """
    def score_message(msg: ComposedMessage) -> float:
        score = 0.0
        
        # Specificity: Reward numbers, percentages, currency symbols
        numbers = len(re.findall(r'\d+', msg.body))
        score += min(10.0, numbers * 2.0)
        
        if "₹" in msg.body or "Rs" in msg.body or "%" in msg.body:
            score += 5.0
            
        # Call-To-Action preference
        if msg.cta and msg.cta.lower() != "none":
            score += 3.0
            
        # Target audience specificity
        if msg.send_as == "merchant_on_behalf":
            score += 2.0
            
        # Penalty for empty body
        if not msg.body.strip():
            score -= 100.0
            
        return score

    return sorted(messages, key=score_message, reverse=True)
