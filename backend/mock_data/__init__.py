"""
Mock Data Registry

Centralized management for all mock data used across various service integrations.
Organized by service domain to ensure scalability and maintainability.
"""

from .stripe_mocks import get_mock_refund
from .shopify_mocks import get_mock_order_status
from .zendesk_mocks import get_mock_orders, get_mock_payments

__all__ = [
    "get_mock_refund",
    "get_mock_order_status",
    "get_mock_orders",
    "get_mock_payments",
]
