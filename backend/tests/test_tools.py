from tools.integrations import execute_tool

def test_stripe_guardrail_pass():
    """Verify refunds under the threshold are processed successfully."""
    payload = {"user_email": "test@example.com", "amount": 50.0}
    result = execute_tool("process_refund", payload)
    
    assert result["status"] == "success"
    assert result["amount_refunded"] == 50.0

def test_stripe_guardrail_fail():
    """Verify autonomous bounds protect against large transaction amounts."""
    payload = {"user_email": "test@example.com", "amount": 150.0}
    result = execute_tool("process_refund", payload)
    
    assert result["status"] == "failed"
    assert "exceeds autonomous threshold" in result["reason"]

def test_shopify_lookup():
    """Verify standard informative tools operate without guardrail blocks."""
    payload = {"user_email": "test@example.com"}
    result = execute_tool("check_order_status", payload)
    
    assert result["status"] == "success"
    assert result["order_state"] == "out_for_delivery"

def test_unknown_tool():
    """Verify the integration router rejects undefined tool calls securely."""
    result = execute_tool("delete_database", {})
    assert result["status"] == "failed"
    assert "not recognized" in result["reason"]
