from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_read_root():
    """Ensure the root API is reachable."""
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_health_check_endpoint():
    """Ensure the healthcheck endpoint handles DB connectivity logic."""
    response = client.get("/health")
    assert response.status_code == 200
    # Note: Depending on if postgres container is spun up in the test environment,
    # it might be "healthy" or "degraded". Both are valid responses.
    data = response.json()
    assert "environment" in data
    assert data["status"] in ["healthy", "degraded"]

def test_trigger_pipeline():
    """Verify that a dummy ticket can traverse the complete LangGraph pipeline End-to-End."""
    payload = {
        "user_email": "customer@example.com",
        "user_message": "Hello, I would like a refund for my last order."
    }
    response = client.post("/api/tickets/process", json=payload)
    
    assert response.status_code == 200
    data = response.json()
    
    # State should successfully conclude with all tracked keys mapped.
    assert data["status"] == "success"
    assert "ticket_id" in data
    assert "intent_identified" in data
    assert "final_decision" in data
