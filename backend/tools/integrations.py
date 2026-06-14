import requests
from config import settings
from mock_data import (
    get_mock_refund,
    get_mock_order_status,
    get_mock_orders,
    get_mock_payments
)

class StripeIntegration:
    """Mock integration for Stripe to handle exact transactional actions securely."""
    
    @staticmethod
    def process_refund(user_email: str, amount: float) -> dict:
        print(f"--- TOOL LOG [Stripe]: Initiating refund of ${amount} for {user_email} ---")
        # In a real environment, this utilizes the stripe-python SDK.
        return get_mock_refund(amount)

class ShopifyIntegration:
    """Mock integration for Shopify to handle logistics and order checks."""
    
    @staticmethod
    def check_order_status(user_email: str) -> dict:
        print(f"--- TOOL LOG [Shopify]: Looking up latest order for {user_email} ---")
        return get_mock_order_status()

class ZendeskIntegration:
    """Integration for actual external Zendesk orders and payments lookup"""
    
    @staticmethod
    def get_orders(user_email: str) -> dict:
        print(f"--- TOOL LOG [Zendesk External]: Looking up orders for {user_email} ---")
        if settings.USE_MOCK_ORDERS:
            return {
                "status": "success",
                "orders": get_mock_orders()
            }
        # If not mocked, simulated real external request:
        try:
            # Example API interaction
            response = requests.get(
                f"{settings.ZENDESK_DOMAIN}/api/v2/users/me/orders.json",
                auth=(f"{settings.ZENDESK_EMAIL}/token", settings.ZENDESK_API_TOKEN),
                params={"email": user_email}
            )
            response.raise_for_status()
            return {"status": "success", "orders": response.json().get("orders", [])}
        except Exception as e:
            return {"status": "failed", "reason": f"External API call failed: {str(e)}"}
            
    @staticmethod
    def get_payments(user_email: str) -> dict:
        print(f"--- TOOL LOG [Zendesk External]: Looking up payments for {user_email} ---")
        if settings.USE_MOCK_PAYMENTS:
            return {
                "status": "success",
                "payments": get_mock_payments()
            }
        
        try:
            response = requests.get(
                f"{settings.ZENDESK_DOMAIN}/api/v2/users/me/payments.json",
                auth=(f"{settings.ZENDESK_EMAIL}/token", settings.ZENDESK_API_TOKEN),
                params={"email": user_email}
            )
            response.raise_for_status()
            return {"status": "success", "payments": response.json().get("payments", [])}
        except Exception as e:
            return {"status": "failed", "reason": f"External API call failed: {str(e)}"}
            
    @staticmethod
    def resolve_ticket(ticket_id: str, final_response: str) -> dict:
        print(f"--- TOOL LOG [Zendesk External]: Marking ticket {ticket_id} as solved ---")
        if not settings.ZENDESK_DOMAIN or not settings.ZENDESK_EMAIL or not settings.ZENDESK_API_TOKEN:
            return {"status": "failed", "reason": "Zendesk API credentials not fully configured."}
            
        try:
            auth = (f"{settings.ZENDESK_EMAIL}/token", settings.ZENDESK_API_TOKEN)
            domain = settings.ZENDESK_DOMAIN.strip("/")
            
            payload = {
                "ticket": {
                    "status": "solved",
                    "comment": {
                        "body": final_response,
                        "public": True
                    }
                }
            }
            response = requests.put(
                f"{domain}/api/v2/tickets/{ticket_id}.json",
                auth=auth,
                json=payload
            )
            response.raise_for_status()
            return {"status": "success"}
        except Exception as e:
            return {"status": "failed", "reason": f"External API call failed: {str(e)}"}

def execute_tool(action_name: str, payload: dict) -> dict:
    """Master tool router."""
    if action_name == "process_refund":
        # Guardrail: Check maximum threshold
        if payload.get("amount", 0) > 100.0:
            return {"status": "failed", "reason": "Amount exceeds autonomous threshold guardrail (>$100). Requires human escalation."}
        return StripeIntegration.process_refund(payload.get("user_email", ""), payload.get("amount", 0.0))
        
    elif action_name == "check_order_status":
        return ShopifyIntegration.check_order_status(payload.get("user_email", ""))
        
    elif action_name == "get_orders":
        return ZendeskIntegration.get_orders(payload.get("user_email", ""))
        
    elif action_name == "get_payments":
        return ZendeskIntegration.get_payments(payload.get("user_email", ""))
        
    return {"status": "failed", "reason": f"Tool '{action_name}' not recognized."}
