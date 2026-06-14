from agent.workflow import route_after_evaluation

def test_routing_auto_resolve():
    """Validates the state machine translates confidence to direct tool execution."""
    mock_state = {"routing_decision": "auto-resolve"}
    next_node = route_after_evaluation(mock_state)
    assert next_node == "execute"

def test_routing_draft():
    """Validates mid-confidence routes to human-in-the-loop."""
    mock_state = {"routing_decision": "draft"}
    next_node = route_after_evaluation(mock_state)
    assert next_node == "draft"

def test_routing_escalate():
    """Validates low-confidence routes to Tier 2 out-of-bounds."""
    mock_state = {"routing_decision": "escalate"}
    next_node = route_after_evaluation(mock_state)
    assert next_node == "escalate"

def test_routing_fallback_secure():
    """Validates that a corrupted state defaults securely to escalate."""
    mock_state = {}  # Missing decision key entirely
    next_node = route_after_evaluation(mock_state)
    assert next_node == "escalate"
