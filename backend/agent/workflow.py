from langgraph.graph import StateGraph, END
from agent.state import AgentState
from agent.nodes import (
    classify_intent_node, 
    retrieve_context_node, 
    fetch_customer_data_node,
    evaluate_confidence_node,
    execute_action_node,
    draft_response_node,
    escalate_node
)

def route_after_evaluation(state: AgentState) -> str:
    """
    Conditional Routing Function.
    Decides the next node dynamically based on the confidence score evaluator.
    """
    decision = state.get("routing_decision", "escalate")
    print(f"--- Conditional Router: Path chosen -> [{decision.upper()}] ---")
    if decision == "auto-resolve":
        return "execute"
    elif decision == "draft":
        return "draft"
    else:
        return "escalate"

def build_workflow() -> StateGraph:
    """
    Constructs the LangGraph state machine.
    """
    # 1. Initialize the Graph Blueprint
    workflow = StateGraph(AgentState)
    
    # 2. Register Nodes
    workflow.add_node("classify", classify_intent_node)
    workflow.add_node("retrieve", retrieve_context_node)
    workflow.add_node("fetch_data", fetch_customer_data_node)
    workflow.add_node("evaluate", evaluate_confidence_node)
    # Phase 4 Nodes:
    workflow.add_node("execute", execute_action_node)
    workflow.add_node("draft", draft_response_node)
    workflow.add_node("escalate", escalate_node)
    
    # 3. Define Execution Edges
    workflow.set_entry_point("classify")
    workflow.add_edge("classify", "retrieve")
    workflow.add_edge("retrieve", "fetch_data")
    workflow.add_edge("fetch_data", "evaluate")
    
    # 4. Define Conditional Branching
    workflow.add_conditional_edges(
        "evaluate",
        route_after_evaluation,
        {
            "execute": "execute",
            "draft": "draft",
            "escalate": "escalate"
        }
    )
    
    # 5. Terminal Edges mapping to graph END
    workflow.add_edge("execute", END)
    workflow.add_edge("draft", END)
    workflow.add_edge("escalate", END)
    
    # 6. Compile into a runnable state machine
    return workflow.compile()

# Singleton instance of the compiled graph ready to be invoked by the backend
orchestrator_app = build_workflow()
