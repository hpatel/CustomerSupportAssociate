"""
PayPal Orders API integration for refund processing.
"""
import paypalrestsdk
from typing import Dict, Optional
from datetime import datetime
from config import settings
from tools.stripe_integration import StripeIntegration
from database import get_db
from models import RefundLog, User


class PayPalIntegration:
    """PayPal integration for refund processing."""

    def __init__(self):
        """Initialize PayPal SDK."""
        if not settings.USE_MOCK_PAYPAL:
            paypalrestsdk.configure({
                "mode": settings.PAYPAL_MODE,  # sandbox or live
                "client_id": settings.PAYPAL_CLIENT_ID,
                "client_secret": settings.PAYPAL_CLIENT_SECRET
            })
            print(f"INFO: Initialized PayPal API client (mode: {settings.PAYPAL_MODE})")
        else:
            print("INFO: Using mock PayPal integration")

    def process_refund(
        self,
        user_email: str,
        amount: float,
        order_id: str,
        ticket_id: str,
        client_id: str = "default",
        reason: str = "Customer request",
        order_date: Optional[str] = None
    ) -> Dict:
        """
        Process a PayPal refund with guardrails.
        
        Args:
            user_email: Customer email
            amount: Refund amount in dollars
            order_id: PayPal capture/order ID
            ticket_id: Support ticket ID
            client_id: Client identifier
            reason: Refund reason
            order_date: ISO format order date
            
        Returns:
            {"status": "success"/"failed", "refund_id": str}
        """
        print(f"--- TOOL: Processing PayPal refund of ${amount} for {user_email} ---")
        
        db = next(get_db())
        
        try:
            # Step 1: Validate guardrails (reuse Stripe's validation logic)
            validation = StripeIntegration().validate_refund_guardrails(
                amount, user_email, order_date, db
            )
            if not validation["valid"]:
                return {
                    "status": "failed",
                    "reason": validation["reason"],
                    "requires_escalation": True
                }
            
            # Step 2: Generate idempotency key
            idempotency_key = StripeIntegration.generate_idempotency_key(
                client_id, ticket_id, order_id
            )
            
            # Step 3: Check if refund already exists
            existing_refund = db.query(RefundLog).filter(
                RefundLog.idempotency_key == idempotency_key
            ).first()
            
            if existing_refund:
                print(f"INFO: Refund already processed (idempotent): {existing_refund.refund_id}")
                return {
                    "status": "success",
                    "refund_id": existing_refund.refund_id,
                    "amount": float(existing_refund.amount),
                    "idempotent": True
                }
            
            # Step 4: Process refund via PayPal API
            if settings.USE_MOCK_PAYPAL:
                refund_id = f"paypal_mock_{idempotency_key[:16]}"
                print(f"MOCK: PayPal refund created: {refund_id}")
            else:
                # Real PayPal API call
                capture = paypalrestsdk.Capture.find(order_id)
                refund = capture.refund({
                    "amount": {
                        "total": str(amount),
                        "currency": "USD"
                    },
                    "description": reason
                })
                
                if refund.success():
                    refund_id = refund.id
                    print(f"SUCCESS: PayPal refund created: {refund_id}")
                else:
                    error_msg = refund.error.get('message', 'Unknown error')
                    return {
                        "status": "failed",
                        "reason": f"PayPal API error: {error_msg}",
                        "requires_escalation": True
                    }
            
            # Step 5: Log refund to database
            user = db.query(User).filter(User.email == user_email).first()
            if not user:
                user = User(email=user_email)
                db.add(user)
                db.commit()
                db.refresh(user)
            
            refund_log = RefundLog(
                ticket_id=ticket_id,
                user_id=user.id,
                refund_id=refund_id,
                order_id=order_id,
                amount=amount,
                provider="paypal",
                idempotency_key=idempotency_key,
                status="completed",
                reason=reason
            )
            db.add(refund_log)
            db.commit()
            
            return {
                "status": "success",
                "refund_id": refund_id,
                "amount": amount,
                "currency": "USD",
                "provider": "paypal"
            }
            
        except Exception as e:
            print(f"ERROR: PayPal refund processing failed: {e}")
            return {
                "status": "failed",
                "reason": f"PayPal error: {str(e)}",
                "requires_escalation": True
            }
        finally:
            db.close()


# Singleton instance
paypal_integration = PayPalIntegration()
