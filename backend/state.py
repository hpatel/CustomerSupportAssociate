from typing import TypedDict, Optional, List, Dict, Any

class AgentState(TypedDict):
    """
    The state schema for the LangGraph orchestrator.
    This dict is passed between nodes and updated sequentially.
    """
    ticket_id: str
    user_email: str
    user_message: str
    
    # Populated by Classification Node
    intent: Optional[str] # e.g., 'billing', 'technical', 'refund', 'general'
    
    # Populated by RAG Node
    retrieved_context: List[str]
    
    # Populated by Action Generation Node (Phase 4)
    proposed_action: Optional[str]
    action_payload: Optional[Dict[str, Any]]
    
    # Populated by data fetching
    customer_data: Optional[Dict[str, Any]]
    
    # Populated by Confidence Evaluator 
    confidence_score: float
    routing_decision: Optional[str] # 'auto-resolve', 'draft', 'escalate'
    
    # Added for integrations
    external_ticket_id: Optional[str]
    source: Optional[str]
    final_response: Optional[str]
