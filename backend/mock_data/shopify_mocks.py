def get_mock_order_status() -> dict:
    """Returns a mock order status response."""
    return {
        "status": "success",
        "order_state": "out_for_delivery",
        "tracking_number": "1Z9999999999999999",
        "carrier": "UPS"
    }
