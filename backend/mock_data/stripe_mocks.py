def get_mock_refund(amount: float) -> dict:
    """Returns a mock successful refund response."""
    return {
        "status": "success",
        "transaction_id": "re_mock_12345",
        "amount_refunded": amount,
        "currency": "usd"
    }
