from typing import TypedDict, Optional, List, Dict, Any


class AgentState(TypedDict):
    """
    Enhanced state schema for the LangGraph orchestrator.
    This dict is passed between nodes and updated sequentially.
    """
    # Core ticket info
    ticket_id: str
    user_email: str
    user_message: str
    
    # Classification results (Node 1)
    intent: Optional[str]  # 'billing', 'technical', 'refund', 'order_status', 'general', 'escalation'
    sentiment: Optional[str]  # 'positive', 'neutral', 'negative', 'angry'
    classification_confidence: Optional[float]
    classification_reasoning: Optional[str]
    
    # Escalation keyword detection
    escalation_keywords: Optional[List[str]]
    
    # RAG retrieval (Node 2)
    retrieved_context: List[str]
    
    # Customer data fetching (Node 2.5)
    customer_data: Optional[Dict[str, Any]]
    
    # Confidence evaluation (Node 3)
    confidence_score: float
    confidence_reasoning: Optional[str]
    missing_data: Optional[List[str]]
    routing_decision: Optional[str]  # 'auto-resolve', 'draft', 'escalate'
    
    # Action execution (Node 4)
    proposed_action: Optional[str]
    action_payload: Optional[Dict[str, Any]]
    
    # Response generation (Node 5)
    drafted_response: Optional[str]
    final_response: Optional[str]
    
    # Escalation (Node 6)
    escalation_reason: Optional[str]
    escalation_summary: Optional[Dict[str, Any]]
    
    # Integration metadata
    external_ticket_id: Optional[str]
    source: Optional[str]  # 'email', 'zendesk', 'salesforce'
    client_id: Optional[str]
