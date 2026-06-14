import json
import re
from typing import List, Dict
from agent.state import AgentState
from agent.llm_factory import get_llm
from vector_store import vector_index
from config import settings
from tools.integrations import execute_tool

# -------------------------------------------------------------
# NODE 1: ENHANCED INTENT CLASSIFICATION WITH SENTIMENT
# -------------------------------------------------------------
async def classify_intent_node(state: AgentState) -> AgentState:
    """
    Analyzes the raw message and extracts:
    - Core intent (billing, technical, refund, general)
    - Sentiment (positive, neutral, negative, angry)
    - Escalation keywords detection
    - Confidence score for classification
    """
    print(f"--- Graph Node: Classifying Intent for {state.get('ticket_id')} ---")
    
    user_message = state.get('user_message', '')
    
    # Step 1: Check for escalation keywords (immediate override)
    escalation_keywords = settings.get_escalation_keywords()
    detected_keywords = detect_escalation_keywords(user_message, escalation_keywords)
    
    if detected_keywords:
        print(f"ALERT: Escalation keywords detected: {detected_keywords}")
        state["intent"] = "escalation"
        state["sentiment"] = "angry"
        state["escalation_keywords"] = detected_keywords
        state["confidence_score"] = 0.0  # Force escalation
        state["routing_decision"] = "escalate"
        return state
    
    # Step 2: Perform intent and sentiment classification
    llm = get_llm()
    prompt = f"""
    You are an expert customer support classifier.
    Analyze the following user message:
    "{user_message}"
    
    Provide a JSON response with:
    1. "intent": One of [billing, technical, refund, order_status, general]
    2. "sentiment": One of [positive, neutral, negative, angry]
    3. "confidence": Float between 0.0 and 1.0 indicating classification confidence
    4. "reasoning": Brief explanation of your classification
    
    Respond with ONLY valid JSON.
    """
    
    response = await llm.ainvoke(prompt)
    try:
        clean_json = response.content.replace("```json", "").replace("```", "").strip()
        parsed = json.loads(clean_json)
        
        state["intent"] = parsed.get("intent", "general").lower()
        state["sentiment"] = parsed.get("sentiment", "neutral").lower()
        state["classification_confidence"] = float(parsed.get("confidence", 0.5))
        state["classification_reasoning"] = parsed.get("reasoning", "")
        
        print(f"  Intent: {state['intent']}, Sentiment: {state['sentiment']}, Confidence: {state['classification_confidence']}")
        
    except Exception as e:
        print(f"Failed to parse LLM intent: {e}. Falling back to defaults.")
        state["intent"] = "general"
        state["sentiment"] = "neutral"
        state["classification_confidence"] = 0.3
        
    return state


def detect_escalation_keywords(message: str, keywords: List[str]) -> List[str]:
    """
    Detect escalation keywords in message (case-insensitive).
    
    Returns:
        List of detected keywords
    """
    message_lower = message.lower()
    detected = []
    
    for keyword in keywords:
        # Use word boundaries to avoid partial matches
        pattern = r'\b' + re.escape(keyword) + r'\b'
        if re.search(pattern, message_lower):
            detected.append(keyword)
    
    return detected


# -------------------------------------------------------------
# NODE 2: ENHANCED RAG WITH HYBRID SEARCH
# -------------------------------------------------------------
async def retrieve_context_node(state: AgentState) -> AgentState:
    """
    Fetches organization-specific rules using hybrid search:
    - Vector similarity search (semantic)
    - BM25 keyword search (lexical)
    - Combines and filters by relevance > 0.65
    """
    print(f"--- Graph Node: Retrieving Context for Intent: {state.get('intent')} ---")
    
    user_message = state.get('user_message', '')
    intent = state.get('intent', 'general')
    
    # Graceful handling if Pinecone isn't configured
    if not vector_index or not settings.PINECONE_API_KEY or settings.PINECONE_API_KEY == "test":
        print("WARNING: Vector DB bypassed (no keys). Using mock rules.")
        state["retrieved_context"] = get_mock_context_rules(intent)
        return state
    
    try:
        # Perform hybrid search
        contexts = await perform_hybrid_search(user_message, intent)
        
        # Filter by relevance threshold
        filtered_contexts = [
            ctx for ctx in contexts
            if ctx.get('relevance_score', 0) >= settings.VECTOR_RELEVANCE_THRESHOLD
        ]
        
        if not filtered_contexts:
            print(f"WARNING: No contexts above relevance threshold {settings.VECTOR_RELEVANCE_THRESHOLD}")
            filtered_contexts = get_mock_context_rules(intent)
        
        state["retrieved_context"] = [ctx.get('text', '') for ctx in filtered_contexts]
        print(f"  Retrieved {len(filtered_contexts)} relevant contexts")
        
    except Exception as e:
        print(f"Hybrid search failed: {e}")
        state["retrieved_context"] = get_mock_context_rules(intent)
    
    return state


async def perform_hybrid_search(query: str, intent: str, top_k: int = 5) -> List[Dict]:
    """
    Perform hybrid search combining vector similarity and BM25.
    
    Returns:
        List of context documents with relevance scores
    """
    # TODO: Implement actual hybrid search when Pinecone is configured
    # For now, return mock results
    
    # Vector search would use embeddings
    # BM25 search would use keyword matching
    # Combine scores using weighted average or RRF (Reciprocal Rank Fusion)
    
    return [
        {
            "text": "Refunds up to $100 can be processed automatically for duplicate charges.",
            "relevance_score": 0.92,
            "source": "refund_policy"
        },
        {
            "text": "Order status inquiries can be auto-resolved if tracking information exists.",
            "relevance_score": 0.85,
            "source": "shipping_policy"
        },
        {
            "text": "Technical issues should be escalated to Tier 2 support.",
            "relevance_score": 0.78,
            "source": "support_guidelines"
        }
    ]


def get_mock_context_rules(intent: str) -> List[str]:
    """Get mock context rules based on intent."""
    rules = {
        "refund": [
            "Refunds up to $100 for duplicate charges can be auto-resolved.",
            "Refunds must be within 30 days of purchase.",
            "Refund window: 30 days from purchase date."
        ],
        "order_status": [
            "Order status inquiries can be auto-resolved if tracking info exists.",
            "Provide tracking number and carrier information automatically."
        ],
        "technical": [
            "Always escalate technical issues to Tier 2 support.",
            "Technical issues require human intervention."
        ],
        "billing": [
            "Billing inquiries can be auto-resolved with payment history.",
            "Provide payment history and invoice details."
        ]
    }
    return rules.get(intent, [
        "General inquiries should be handled with empathy.",
        "Escalate if unable to resolve with available information."
    ])


# -------------------------------------------------------------
# NODE 2.5: FETCH CUSTOMER DATA
# -------------------------------------------------------------
async def fetch_customer_data_node(state: AgentState) -> AgentState:
    """
    Fetches customer contextual data based on intent.
    Uses parallel async calls for efficiency.
    """
    print("--- Graph Node: Fetching Customer Data ---")
    user_email = state.get("user_email", "")
    intent = state.get("intent", "general")
    
    import asyncio
    
    # Intent-based tool selection
    tasks = []
    if intent in ["refund", "billing", "order_status"]:
        tasks.append(asyncio.to_thread(execute_tool, "get_orders", {"user_email": user_email}))
        tasks.append(asyncio.to_thread(execute_tool, "get_payments", {"user_email": user_email}))
    elif intent == "order_status":
        tasks.append(asyncio.to_thread(execute_tool, "get_orders", {"user_email": user_email}))
    else:
        # For general inquiries, fetch basic info
        tasks.append(asyncio.to_thread(execute_tool, "get_orders", {"user_email": user_email}))
    
    # Execute in parallel
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    # Handle results
    orders_res = results[0] if len(results) > 0 and not isinstance(results[0], Exception) else {}
    payments_res = results[1] if len(results) > 1 and not isinstance(results[1], Exception) else {}
    
    state["customer_data"] = {
        "orders": orders_res,
        "payments": payments_res
    }
    return state


# -------------------------------------------------------------
# NODE 3: ENHANCED CONFIDENCE EVALUATOR WITH STRICT THRESHOLDS
# -------------------------------------------------------------
async def evaluate_confidence_node(state: AgentState) -> AgentState:
    """
    Enhanced gatekeeper with strict thresholds:
    - 85% confidence required for auto-action
    - Policy compliance checking
    - Refund guardrails validation
    """
    print("--- Graph Node: Evaluating Confidence ---")
    
    # Check if already escalated due to keywords
    if state.get("routing_decision") == "escalate":
        print("  Already marked for escalation (keywords detected)")
        return state
    
    llm = get_llm()
    user_message = state.get('user_message', '')
    intent = state.get('intent', 'general')
    sentiment = state.get('sentiment', 'neutral')
    retrieved_context = state.get('retrieved_context', [])
    customer_data = state.get('customer_data', {})
    
    prompt = f"""
    Evaluate if we can resolve this ticket autonomously based on strict policy compliance.
    
    User Message: "{user_message}"
    Intent: {intent}
    Sentiment: {sentiment}
    Retrieved Policy Rules: {json.dumps(retrieved_context)}
    Customer Data: {json.dumps(customer_data)}
    
    Strict Requirements:
    - Confidence must be >= {settings.MIN_CONFIDENCE_THRESHOLD} (85%) for auto-resolution
    - All required data must be available
    - Action must be explicitly permitted by policy rules
    - Refunds: Max ${settings.MAX_REFUND_AMOUNT_SINGLE} per transaction, ${settings.MAX_REFUND_AMOUNT_30_DAYS} per 30 days
    - Refunds: Must be within {settings.REFUND_WINDOW_DAYS} days of purchase
    
    Return JSON with:
    1. "confidence_score": <float 0.0 to 1.0>
    2. "routing_decision": "auto-resolve" (if >= 0.85), "draft" (0.5-0.84), or "escalate" (< 0.5)
    3. "reasoning": "detailed explanation"
    4. "missing_data": list of any missing required information
    """
    
    response = await llm.ainvoke(prompt)
    try:
        clean_json = response.content.replace("```json", "").replace("```", "").strip()
        parsed = json.loads(clean_json)
        
        confidence = float(parsed.get("confidence_score", 0.0))
        state["confidence_score"] = confidence
        state["confidence_reasoning"] = parsed.get("reasoning", "")
        state["missing_data"] = parsed.get("missing_data", [])
        
        # Apply strict threshold
        if confidence >= settings.MIN_CONFIDENCE_THRESHOLD:
            state["routing_decision"] = "auto-resolve"
        elif confidence >= 0.5:
            state["routing_decision"] = "draft"
        else:
            state["routing_decision"] = "escalate"
        
        print(f"  Confidence: {confidence:.2f}, Decision: {state['routing_decision']}")
        
    except Exception as e:
        print(f"Confidence evaluation failed: {e}. Defaulting to escalate.")
        state["confidence_score"] = 0.0
        state["routing_decision"] = "escalate"
    
    return state


# -------------------------------------------------------------
# NODE 4: EXECUTE ACTION (AUTO-RESOLVE)
# -------------------------------------------------------------
async def execute_action_node(state: AgentState) -> AgentState:
    """Triggered ONLY if confidence >= 85% and policy explicitly allows."""
    print("--- Graph Node: Executing Autonomous Action ---")
    
    action_name = ""
    payload: dict = {"user_email": state.get("user_email", "unknown@test.com")}
    intent = state.get("intent")
    
    if intent == "refund":
        action_name = "process_refund"
        amount = 25.00
        # Try to find duplicate charge in payments
        cust_data = state.get("customer_data", {})
        payments_data = cust_data.get("payments", {}).get("payments", [])
        for p in payments_data:
            if p.get("charges", 1) > 1:
                amount = float(p.get("amount", amount))
                break
        payload["amount"] = amount
        payload["order_id"] = "ORD-" + state.get("ticket_id", "unknown")[:8]
    elif intent == "billing":
        action_name = "get_payments"
    else:
        action_name = "get_orders"
    
    state["proposed_action"] = action_name
    state["action_payload"] = payload
    
    import asyncio
    tool_result = await asyncio.to_thread(execute_tool, action_name, payload)
    print(f"Tool Execution Result: {tool_result}")
    
    if tool_result.get("status") == "failed":
        print(f"Guardrail tripped: {tool_result.get('reason')}. Escalating.")
        state["routing_decision"] = "escalate"
        state["escalation_reason"] = tool_result.get('reason', 'Tool execution failed')
    else:
        # Generate final response
        state["final_response"] = await generate_response(state, tool_result)
    
    return state


# -------------------------------------------------------------
# NODE 5: ENHANCED DRAFT RESPONSE WITH EMPATHY
# -------------------------------------------------------------
async def draft_response_node(state: AgentState) -> AgentState:
    """
    Drafts an empathetic response with constraints:
    - 150-250 words
    - Empathetic tone matching sentiment
    - Clear next steps
    """
    print("--- Graph Node: Drafting Response for Human Review ---")
    
    llm = get_llm()
    user_message = state.get('user_message', '')
    intent = state.get('intent', 'general')
    sentiment = state.get('sentiment', 'neutral')
    customer_data = state.get('customer_data', {})
    
    prompt = f"""
    Draft an empathetic customer support response.
    
    User Message: "{user_message}"
    Intent: {intent}
    Sentiment: {sentiment}
    Customer Data: {json.dumps(customer_data)}
    
    Requirements:
    - Word count: {settings.REPLY_MIN_WORDS}-{settings.REPLY_MAX_WORDS} words
    - Tone: Empathetic and professional, matching customer sentiment
    - Include: Acknowledgment, explanation, next steps
    - If negative/angry sentiment: Extra empathy and apology
    
    Provide ONLY the response text (no JSON, no metadata).
    """
    
    response = await llm.ainvoke(prompt)
    drafted_reply = response.content.strip()
    
    # Validate word count
    word_count = len(drafted_reply.split())
    if word_count < settings.REPLY_MIN_WORDS or word_count > settings.REPLY_MAX_WORDS:
        print(f"WARNING: Draft response word count ({word_count}) outside constraints")
    
    state["drafted_response"] = drafted_reply
    state["proposed_action"] = "draft_for_review"
    print(f"  Drafted response: {word_count} words")
    
    return state


# -------------------------------------------------------------
# NODE 6: ESCALATE WITH STRUCTURED SUMMARY
# -------------------------------------------------------------
async def escalate_node(state: AgentState) -> AgentState:
    """
    Escalates with comprehensive context summary.
    """
    print("--- Graph Node: Escalating to Human Support ---")
    
    escalation_summary = {
        "escalation_reason": state.get("escalation_reason") or "Low confidence or policy violation",
        "detected_keywords": state.get("escalation_keywords", []),
        "customer_context": {
            "email": state.get("user_email"),
            "sentiment": state.get("sentiment"),
            "intent": state.get("intent")
        },
        "issue_summary": state.get("user_message", "")[:500],
        "confidence_score": state.get("confidence_score", 0.0),
        "missing_data": state.get("missing_data", []),
        "customer_data": state.get("customer_data", {}),
        "retrieved_context": state.get("retrieved_context", [])
    }
    
    state["escalation_summary"] = escalation_summary
    state["proposed_action"] = "escalate_to_human"
    
    print(f"  Escalation Reason: {escalation_summary['escalation_reason']}")
    
    return state


async def generate_response(state: AgentState, tool_result: Dict) -> str:
    """Generate final response after successful action execution."""
    llm = get_llm()
    
    prompt = f"""
    Generate a brief, professional response confirming the action taken.
    
    User Message: "{state.get('user_message', '')}"
    Action Taken: {state.get('proposed_action')}
    Result: {json.dumps(tool_result)}
    
    Requirements:
    - Confirm what was done
    - Provide relevant details (refund amount, tracking number, etc.)
    - Professional and concise
    - 50-100 words
    
    Provide ONLY the response text.
    """
    
    response = await llm.ainvoke(prompt)
    return response.content.strip()
