import re
import json
from datetime import datetime
from typing import List, Dict, Any, Optional

from app.models.context_models import TickBody, ReplyBody
from app.models.response_models import ComposedMessage
from app.storage.context_store import context_store
from app.storage.conversation_store import conversation_store
from app.engine.composer import compose
from app.engine.ranking import rank_actions
from app.engine.suppression import filter_suppressed, record_sent

def process_tick(body: TickBody) -> Dict[str, List[Dict[str, Any]]]:
    """
    Evaluates available triggers, retrieves all contextual dependencies,
    composes messages, filters suppressions, and returns ranked actions.
    """
    candidates: List[ComposedMessage] = []
    
    for trg_id in body.available_triggers:
        # 1. Retrieve trigger context
        trg_ctx = context_store.get_context("trigger", trg_id)
        if not trg_ctx:
            continue
        trigger = trg_ctx.get("payload", {})
        
        # Get target identifiers
        merchant_id = trigger.get("merchant_id")
        customer_id = trigger.get("customer_id")
        scope = trigger.get("scope", "merchant")
        
        if not merchant_id:
            continue
            
        # 2. Retrieve merchant context
        m_ctx = context_store.get_context("merchant", merchant_id)
        if not m_ctx:
            continue
        merchant = m_ctx.get("payload", {})
        
        # Get category slug from merchant
        cat_slug = merchant.get("category_slug")
        if not cat_slug:
            continue
            
        # 3. Retrieve category context
        c_ctx = context_store.get_context("category", cat_slug)
        if not c_ctx:
            continue
        category = c_ctx.get("payload", {})
        
        # 4. Retrieve optional customer context
        customer = None
        if scope == "customer" and customer_id:
            cust_ctx = context_store.get_context("customer", customer_id)
            if cust_ctx:
                customer = cust_ctx.get("payload")
                
        # 5. Compose candidate action
        action = compose(category, merchant, trigger, customer)
        
        # 6. Apply safety and suppression filters
        if not filter_suppressed(action):
            candidates.append(action)
            
    # Rank actions by importance/urgency/specificity
    ranked = rank_actions(candidates)
    
    serialized_actions = []
    for action in ranked:
        # Mark as sent in suppression engine
        record_sent(action.suppression_key)
        
        # Update conversation history store
        history = conversation_store.get(action.conversation_id) or []
        history.append({
            "from": action.send_as,
            "body": action.body,
            "ts": datetime.utcnow().isoformat() + "Z"
        })
        conversation_store.save(action.conversation_id, {"history": history})
        
        # Build evaluation schema
        serialized_actions.append({
            "conversation_id": action.conversation_id,
            "merchant_id": action.merchant_id,
            "customer_id": action.customer_id,
            "send_as": action.send_as,
            "trigger_id": action.trigger_id,
            "body": action.body,
            "cta": action.cta,
            "suppression_key": action.suppression_key,
            "rationale": action.rationale
        })
        
    return {"actions": serialized_actions}

def process_reply(body: ReplyBody) -> Dict[str, Any]:
    """
    Applies conversational rules to incoming messages, detecting auto-replies,
    hostile opt-outs, and intent transitions before escalating to fallback composition.
    """
    # 1. Update history with incoming message
    history = conversation_store.get(body.conversation_id) or []
    history.append({
        "from": body.from_role,
        "body": body.message,
        "ts": body.received_at
    })
    conversation_store.save(body.conversation_id, {"history": history})
    
    msg_lower = body.message.lower()
    
    # 2. Check for auto-replies (canned responses)
    auto_reply_keywords = [
        "thank you for contacting",
        "respond shortly",
        "automated message",
        "auto-reply",
        "we will get back",
        "canned response",
        "out of office"
    ]
    if any(kw in msg_lower for kw in auto_reply_keywords):
        return {
            "action": "end",
            "body": "Auto-reply detected. Conversation ended.",
            "rationale": "Mute response due to auto-reply message pattern"
        }
        
    # 3. Check for hostility / opt-out requests
    hostile_keywords = [
        "stop messaging",
        "useless spam",
        "stop",
        "unsubscribe",
        "don't message",
        "do not message",
        "don't text",
        "do not text",
        "spam"
    ]
    if any(kw in msg_lower for kw in hostile_keywords):
        return {
            "action": "end",
            "body": "We apologize for the disturbance. We will stop messaging you immediately.",
            "rationale": "Ended conversation due to user opt-out request"
        }
        
    # 4. Check for intent commitment / transition to action mode
    commitment_keywords = [
        "lets do it",
        "let's do it",
        "whats next",
        "what's next",
        "ok let's",
        "proceed",
        "go ahead",
        "yes please",
        "send it"
    ]
    if any(kw in msg_lower for kw in commitment_keywords):
        # switch to action mode (using action words, no qualifying words)
        return {
            "action": "send",
            "body": "Great! Confirmed. I am sending the draft post here. Let's proceed to the next step.",
            "cta": "none",
            "rationale": "Merchant accepted proposed campaign; proceeding to action"
        }
        
    # 5. Default conversational escalation (checks for LLM, falls back to templates)
    from app.engine.composer import call_llm
    reply_prompt = f"User role: {body.from_role}\nMessage: '{body.message}'\nHistory: {json.dumps(history)}"
    
    llm_reply = call_llm(
        reply_prompt,
        "You are Vera, the assistant. Respond to the user's reply. "
        "Format your response as a strict JSON with: "
        '{"action": "send"/"end"/"wait", "body": "Message body", "cta": "open_ended"/"none", "rationale": "Reasoning"}'
    )
    
    if llm_reply:
        try:
            match = re.search(r'\{[\s\S]*\}', llm_reply)
            if match:
                data = json.loads(match.group())
                return {
                    "action": data.get("action", "send"),
                    "body": data.get("body", ""),
                    "cta": data.get("cta", "open_ended"),
                    "rationale": data.get("rationale", "")
                }
        except Exception:
            pass
            
    # High-quality rule-based fallback
    merchant_ctx = context_store.get_context("merchant", body.merchant_id or "")
    is_dentist = False
    is_hindi = False
    if merchant_ctx:
        payload = merchant_ctx.get("payload", {})
        is_dentist = payload.get("category_slug") == "dentists"
        is_hindi = "hi" in payload.get("identity", {}).get("languages", [])

    if is_dentist:
        if is_hindi:
            body_text = "Aapke clinic profile metrics check kar liye hain. Should we proceed with updating the Google Business Profile?"
        else:
            body_text = "I have updated your clinic's business optimization plan. Should we proceed with the proposed updates?"
    else:
        if is_hindi:
            body_text = "Aapke business data update ho gaye hain. Aage proceed karne ke liye confirm karein."
        else:
            body_text = "I have updated your profile statistics. Let me know if you would like me to draft your new Google post."

    return {
        "action": "send",
        "body": body_text,
        "cta": "open_ended",
        "rationale": "Standard conversation fallback continuation"
    }
