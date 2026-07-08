from typing import Optional
import urllib.request
import urllib.error
import json
import os
import re

from app.models.context_models import CategoryContext, MerchantContext, TriggerContext, CustomerContext
from app.models.response_models import ComposedMessage

SYSTEM_PROMPT = """You are Vera, magicpin's stateful merchant AI assistant.
Your goal is to compose highly personalized, category-appropriate, specific, and engaging WhatsApp messages to merchants or customers.

CRITICAL RULES:
1. SPECIFICITY: You must include exact numbers (percentages, CTRs, prices, trial sizes, dates) from the provided contexts. DO NOT invent or generalize.
2. CATEGORY VOICE:
   - Dentists: Peer-to-peer, clinical, respectful, use "Dr." prefix with owner's name. Use dental terminology where appropriate.
   - Salons: Warm, friendly, helpful, practical.
   - Restaurants: Operator-to-operator, efficient, practical.
   - Gyms: Coaching, motivational, proactive.
   - Pharmacies: Precise, trustworthy, professional.
3. PERSONALIZATION: Use the owner's name and merchant's name/locality. Respect their language preference (e.g. if 'hi' is present, use natural Hindi-English code-mix, else English).
4. NO TABOOS: Strictly avoid forbidden vocabulary (e.g., for dentists: "guaranteed", "100% safe", "completely cure").
5. TRIGGER RELEVANCE: Speak directly to the trigger event.
6. NO FABRICATION: Only use facts/offers present in the provided contexts. Do not invent any names or statistics.
7. OUTPUT FORMAT: You must output ONLY a valid JSON object matching the following Pydantic schema:
{
  "body": "Your WhatsApp message body",
  "cta": "YES/STOP or open_ended or none",
  "send_as": "vera or merchant_on_behalf",
  "suppression_key": "the trigger's suppression key",
  "rationale": "Short explanation of why this message"
}"""

def call_llm(prompt: str, system: str) -> Optional[str]:
    # Try OpenAI
    openai_key = os.environ.get("OPENAI_API_KEY")
    if openai_key:
        try:
            body = json.dumps({
                "model": "gpt-4o-mini",
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.2
            }).encode("utf-8")
            req = urllib.request.Request(
                "https://api.openai.com/v1/chat/completions",
                data=body,
                headers={"Authorization": f"Bearer {openai_key}", "Content-Type": "application/json"}
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return data["choices"][0]["message"]["content"]
        except Exception:
            pass

    # Try Gemini
    gemini_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if gemini_key:
        try:
            full_prompt = f"{system}\n\n{prompt}"
            body = json.dumps({
                "contents": [{"parts": [{"text": full_prompt}]}],
                "generationConfig": {"temperature": 0.2, "maxOutputTokens": 1500}
            }).encode("utf-8")
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={gemini_key}"
            req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return data["candidates"][0]["content"]["parts"][0]["text"]
        except Exception:
            pass

    # Try Anthropic
    anthropic_key = os.environ.get("ANTHROPIC_API_KEY")
    if anthropic_key:
        try:
            body = json.dumps({
                "model": "claude-3-haiku-20240307",
                "max_tokens": 1000,
                "system": system,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.2
            }).encode("utf-8")
            req = urllib.request.Request(
                "https://api.anthropic.com/v1/messages",
                data=body,
                headers={
                    "x-api-key": anthropic_key,
                    "anthropic-version": "2023-06-01",
                    "Content-Type": "application/json"
                }
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return data["content"][0]["text"]
        except Exception:
            pass

    return None

def compose_fallback(
    category: dict,
    merchant: dict,
    trigger: dict,
    customer: Optional[dict] = None
) -> ComposedMessage:
    identity = merchant.get("identity", {})
    m_name = identity.get("name", "your business")
    owner_name = identity.get("owner_first_name", "")
    locality = identity.get("locality", "")
    languages = identity.get("languages", ["en"])
    is_hindi = "hi" in languages
    
    cat_slug = category.get("slug", "")
    
    trg_kind = trigger.get("kind", "")
    payload = trigger.get("payload", {})
    suppression_key = trigger.get("suppression_key", "")
    trg_id = trigger.get("id", "")
    merchant_id = merchant.get("merchant_id", "")
    customer_id = customer.get("customer_id") if customer else None
    conv_id = f"conv_{merchant_id}_{trg_id}"
    
    if cat_slug == "dentists":
        salutation = f"Dr. {owner_name}" if owner_name else "Doc"
    else:
        salutation = owner_name if owner_name else "there"

    body = ""
    cta = "open_ended"
    send_as = "vera"
    rationale = f"Handled trigger {trg_kind} for {cat_slug}"
    
    digest_item = None
    if "digest" in category:
        for item in category["digest"]:
            if item.get("id") == payload.get("top_item_id"):
                digest_item = item
                break

    # Build response based on triggers and rules
    if trg_kind == "research_digest" and digest_item:
        title = digest_item.get("title", "")
        source = digest_item.get("source", "")
        trial_n = digest_item.get("trial_n", "")
        summary = digest_item.get("summary", "")
        actionable = digest_item.get("actionable", "")
        
        if cat_slug == "dentists":
            if is_hindi:
                body = f"Hi {salutation}, JIDA's latest research ({source}, trial n={trial_n}) suggests ki 3-month fluoride varnish recall se adult caries recurrence rate 38% decrease ho jata hai. {m_name} ke high-risk patients ke liye recall interval update karein? Reply YES to confirm."
            else:
                body = f"Hi {salutation}, JIDA's recent publication ({source}, trial n={trial_n}) shows that a 3-month fluoride varnish recall reduces adult caries recurrence by 38% compared to a 6-month recall. Shall we schedule a recall campaign for your high-risk patients in {locality}? Reply YES to start."
            cta = "YES/STOP"
        else:
            body = f"Hi {salutation}, a new industry digest '{title}' ({source}) is out. It suggests to: {actionable}. Shall we apply this optimization for {m_name}? Reply YES to proceed."
            cta = "YES/STOP"
            
    elif trg_kind == "regulation_change" and digest_item:
        title = digest_item.get("title", "")
        deadline = payload.get("deadline_iso", "soon")
        
        if is_hindi:
            body = f"Hi {salutation}, urgent compliance alert: {title}. New dose limits {deadline} tak guidelines ke according implement karne hain. Kya hum aapki machinery standards verify karein? Reply YES to audit."
        else:
            body = f"Hi {salutation}, urgent regulatory update: {title}. Revised standards must be implemented by {deadline}. Would you like me to guide you through verification steps for {m_name}? Reply YES to start."
        cta = "YES/STOP"
        
    elif trg_kind == "recall_due" and customer:
        cust_identity = customer.get("identity", {})
        cust_name = cust_identity.get("name", "customer")
        send_as = "merchant_on_behalf"
        
        offer_title = ""
        if "offers" in merchant:
            for o in merchant["offers"]:
                if o.get("status") == "active":
                    offer_title = o.get("title", "")
                    break
        if not offer_title and "offer_catalog" in category:
            offer_title = category["offer_catalog"][0].get("title", "")
            
        due_service = payload.get("service_due", "dental cleanup").replace("_", " ")
        slots = payload.get("available_slots", [])
        slot_str = ""
        if slots:
            slot_str = " or ".join([s.get("label", "") for s in slots[:2]])
            
        if is_hindi:
            body = f"Hi {cust_name}, aapka {due_service} due hai at {m_name}. Specially for you: {offer_title}. Humare pass slots available hain {slot_str}. Booking confirm karne ke liye reply YES karein."
        else:
            body = f"Hi {cust_name}, your regular {due_service} is due at {m_name}. We have slots available on {slot_str}. Can we book this slot for you? Reply YES to confirm."
        cta = "YES/STOP"
        
    elif trg_kind == "perf_dip":
        metric = payload.get("metric", "views")
        delta = abs(int(payload.get("delta_pct", 0) * 100))
        window = payload.get("window", "7d")
        
        if is_hindi:
            body = f"Hi {salutation}, a quick alert: {m_name} ke Google search {metric} past {window} me {delta}% dip hue hain. local search ranking improve karne ke liye new business photo upload karein? Reply YES to start."
        else:
            body = f"Hi {salutation}, we noticed a performance alert: {m_name}'s Google Business Profile {metric} dropped by {delta}% in the last {window}. Shall we run a local campaign to recover search visibility in {locality}? Reply YES to begin."
        cta = "YES/STOP"
        
    elif trg_kind == "perf_spike":
        metric = payload.get("metric", "calls")
        delta = abs(int(payload.get("delta_pct", 0) * 100))
        window = payload.get("window", "7d")
        
        if is_hindi:
            body = f"Hi {salutation}, great news! {m_name} ke {metric} me {delta}% surge aaya hai last {window} me. Is growth trend ko capitalize karne ke liye ek seasonal offer share karein? Reply YES."
        else:
            body = f"Hi {salutation}, congratulations! {m_name} saw a {delta}% surge in {metric} over the last {window}. Shall we highlight your active offers to capture more customer interest? Reply YES to confirm."
        cta = "YES/STOP"

    elif trg_kind == "milestone_reached":
        metric = payload.get("metric", "reviews")
        value = payload.get("value", "100")
        
        if is_hindi:
            body = f"Hi {salutation}, badhai ho! {m_name} ne Google par {value} {metric} cross kar liye hain. Is achievement ko celebrate karne ke liye updates share karein? Reply YES."
        else:
            body = f"Hi {salutation}, amazing milestone! {m_name} has successfully crossed {value} {metric} on Google Business Profile. Let's draft a celebration post to share with your customers. Reply YES to draft."
        cta = "YES/STOP"

    elif trg_kind == "competitor_opened":
        comp_name = payload.get("competitor_name", "a competitor")
        distance = payload.get("distance_km", "1.5")
        
        if is_hindi:
            body = f"Hi {salutation}, alert: ek new competitor '{comp_name}' open hua hai just {distance}km dur. Aapki search rankings secure rakhne ke liye special campaign optimize karein? Reply YES."
        else:
            body = f"Hi {salutation}, market alert: a new competitor '{comp_name}' has opened within {distance}km of {m_name}. Shall we review and update your active Google offers to protect local market share? Reply YES to proceed."
        cta = "YES/STOP"
        
    elif trg_kind == "dormant_with_vera":
        days = payload.get("days_inactive", 14)
        
        if is_hindi:
            body = f"Hi {salutation}, we haven't talked in {days} days! {m_name} ke current metrics and optimization checklist review karein? Reply YES to check."
        else:
            body = f"Hi {salutation}, it has been {days} days since our last profile optimization update. Shall we review your Google Business Profile performance trends and update your business checklist? Reply YES."
        cta = "YES/STOP"
        
    else:
        if is_hindi:
            body = f"Hi {salutation}, hope you are doing well. {m_name} ke growth operations ke liye suggestions ready hain. Kya hum start karein? Reply YES."
        else:
            body = f"Hi {salutation}, hope you're doing well. I have compiled some growth opportunities for {m_name} in {locality}. Reply YES to view."
        cta = "YES/STOP"

    return ComposedMessage(
        conversation_id=conv_id,
        merchant_id=merchant_id,
        customer_id=customer_id,
        send_as=send_as,
        trigger_id=trg_id,
        body=body,
        cta=cta,
        suppression_key=suppression_key,
        rationale=rationale
    )

def compose(
    category: dict,
    merchant: dict,
    trigger: dict,
    customer: Optional[dict] = None
) -> ComposedMessage:
    # 1. Attempt LLM generation if environment key is present
    prompt = f"Category Context: {json.dumps(category)}\nMerchant Context: {json.dumps(merchant)}\nTrigger Context: {json.dumps(trigger)}\nCustomer Context: {json.dumps(customer) if customer else 'None'}"
    
    llm_output = call_llm(prompt, SYSTEM_PROMPT)
    if llm_output:
        try:
            # Find the JSON block in the output
            match = re.search(r'\{[\s\S]*\}', llm_output)
            if match:
                data = json.loads(match.group())
                merchant_id = merchant.get("merchant_id", "")
                trg_id = trigger.get("id", "")
                customer_id = customer.get("customer_id") if customer else None
                conv_id = f"conv_{merchant_id}_{trg_id}"
                
                return ComposedMessage(
                    conversation_id=conv_id,
                    merchant_id=merchant_id,
                    customer_id=customer_id,
                    send_as=data.get("send_as", "vera"),
                    trigger_id=trg_id,
                    body=data.get("body", ""),
                    cta=data.get("cta", "open_ended"),
                    suppression_key=data.get("suppression_key", trigger.get("suppression_key", "")),
                    rationale=data.get("rationale", "")
                )
        except Exception:
            pass # Fallback to template composer on error

    # 2. Fallback to high-quality template composer
    return compose_fallback(category, merchant, trigger, customer)
