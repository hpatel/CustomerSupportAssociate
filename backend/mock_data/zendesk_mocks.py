def get_mock_orders() -> list:
    """Returns a mock list of customer orders."""
    return [
        {"order_id": "1001", "status": "delivered", "price": 59.99, "days_ago": 10},
        {"order_id": "1002", "status": "shipped", "tracking": "TRK123456"},
        {"order_id": "1003", "status": "delivered", "price": 89.99, "days_ago": 45},
        {"order_id": "1004", "status": "processing"},
        {"order_id": "1005", "status": "delivered", "price": 120.00, "days_ago": 5},
        {"order_id": "1006", "status": "delivered", "price": 99.99, "days_ago": 5},
        {"order_id": "1007", "status": "delivered", "price": 101.00, "days_ago": 5}
    ]

def get_mock_payments() -> list:
    """Returns a mock list of customer payments."""
    return [
        {"order_id": "1001", "charges": 2, "amount": 59.99},
        {"order_id": "1002", "charges": 1, "amount": 39.99},
        {"order_id": "1003", "charges": 1, "amount": 89.99},
        {"order_id": "1005", "charges": 1, "amount": 120.00},
        {"order_id": "1006", "charges": 1, "amount": 99.99},
        {"order_id": "1007", "charges": 1, "amount": 101.00}
    ]
