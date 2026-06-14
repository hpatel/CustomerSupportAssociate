"""
Real Stripe API integration for refund processing with strict guardrails.
"""
import stripe
from typing import Dict, Optional
from datetime import datetime, timedelta
from config import settings
from sqlalchemy.orm import Session
from database import get_db
from models import RefundLog
import hashlib


class StripeIntegration:
    """Real Stripe integration with idempotency and guardrails."""

    def __init__(self):
        """Initialize Stripe API client."""
        if not settings.USE_MOCK_STRIPE:
            stripe.api_key = settings.STRIPE_API_KEY
            print("INFO: Initialized real Stripe API client")
        else:
            print("INFO: Using mock Stripe integration")

    @staticmethod
    def generate_idempotency_key(
        client_id: str,
        ticket_id: str,
        order_id: str
    ) -> str:
        """
        Generate strict idempotency key: {client_id}:{ticket_id}:{order_id}:{minute}
        
        Format ensures:
        - Same refund request within same minute = deduplicated
        - Different minutes = allowed (for retry scenarios)
        """
        current_minute = datetime.utcnow().strftime("%Y%m%d%H%M")
        key = f"{client_id}:{ticket_id}:{order_id}:{current_minute}"
        # Hash to keep key length manageable
        return hashlib.sha256(key.encode()).hexdigest()[:64]

    def check_refund_history(
        self,
        user_email: str,
        db: Session
    ) -> Dict[str, float]:
        """
        Check refund history for guardrail validation.
        
        Returns:
            Dict with total_30_days and recent refunds
        """
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        
        # Query refund logs from last 30 days
        from models import User
        user = db.query(User).filter(User.email == user_email).first()
        
        if not user:
            return {"total_30_days": 0.0, "count": 0}
        
        recent_refunds = db.query(RefundLog).filter(
            RefundLog.user_id == user.id,
            RefundLog.created_at >= thirty_days_ago,
            RefundLog.status == "completed"
        ).all()
        
        total_amount = sum(float(r.amount) for r in recent_refunds)
        
        return {
            "total_30_days": total_amount,
            "count": len(recent_refunds),
            "refunds": [
                {
                    "amount": float(r.amount),
                    "order_id": r.order_id,
                    "created_at": r.created_at.isoformat()
                }
                for r in recent_refunds
            ]
        }

    def validate_refund_guardrails(
        self,
        amount: float,
        user_email: str,
        order_date: Optional[str],
        db: Session
    ) -> Dict[str, any]:
        """
        Validate refund against all guardrails.
        
        Returns:
            {"valid": bool, "reason": str}
        """
        # Guardrail 1: Single transaction limit
        if amount > settings.MAX_REFUND_AMOUNT_SINGLE:
            return {
                "valid": False,
                "reason": f"Amount ${amount:.2f} exceeds single transaction limit of ${settings.MAX_REFUND_AMOUNT_SINGLE}"
            }
        
        # Guardrail 2: 30-day rolling limit
        history = self.check_refund_history(user_email, db)
        if history["total_30_days"] + amount > settings.MAX_REFUND_AMOUNT_30_DAYS:
            return {
                "valid": False,
                "reason": f"Refund would exceed 30-day limit. Current: ${history['total_30_days']:.2f}, Requested: ${amount:.2f}, Limit: ${settings.MAX_REFUND_AMOUNT_30_DAYS}"
            }
        
        # Guardrail 3: Refund window (30 days from purchase)
        if order_date:
            try:
                order_datetime = datetime.fromisoformat(order_date.replace('Z', '+00:00'))
                days_since_purchase = (datetime.utcnow() - order_datetime.replace(tzinfo=None)).days
                
                if days_since_purchase > settings.REFUND_WINDOW_DAYS:
                    return {
                        "valid": False,
                        "reason": f"Order is {days_since_purchase} days old, exceeds {settings.REFUND_WINDOW_DAYS}-day refund window"
                    }
            except Exception as e:
                print(f"WARNING: Could not parse order date: {e}")
        
        return {"valid": True, "reason": "All guardrails passed"}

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
        Process a refund with full guardrails and idempotency.
        
        Args:
            user_email: Customer email
            amount: Refund amount in dollars
            order_id: Order identifier
            ticket_id: Support ticket ID
            client_id: Client identifier
            reason: Refund reason
            order_date: ISO format order date for window validation
            
        Returns:
            {"status": "success"/"failed", "refund_id": str, "reason": str}
        """
        print(f"--- TOOL: Processing Stripe refund of ${amount} for {user_email} ---")
        
        # Get database session
        db = next(get_db())
        
        try:
            # Step 1: Validate guardrails
            validation = self.validate_refund_guardrails(amount, user_email, order_date, db)
            if not validation["valid"]:
                return {
                    "status": "failed",
                    "reason": validation["reason"],
                    "requires_escalation": True
                }
            
            # Step 2: Generate idempotency key
            idempotency_key = self.generate_idempotency_key(client_id, ticket_id, order_id)
            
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
            
            # Step 4: Process refund via Stripe API
            if settings.USE_MOCK_STRIPE:
                refund_id = f"re_mock_{idempotency_key[:16]}"
                print(f"MOCK: Stripe refund created: {refund_id}")
            else:
                # Real Stripe API call
                refund = stripe.Refund.create(
                    amount=int(amount * 100),  # Convert to cents
                    payment_intent=order_id,  # Assuming order_id is payment_intent
                    reason="requested_by_customer",
                    metadata={
                        "ticket_id": ticket_id,
                        "user_email": user_email,
                        "reason": reason
                    },
                    idempotency_key=idempotency_key
                )
                refund_id = refund.id
                print(f"SUCCESS: Stripe refund created: {refund_id}")
            
            # Step 5: Log refund to database
            from models import User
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
                provider="stripe",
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
                "idempotency_key": idempotency_key
            }
            
        except stripe.error.StripeError as e:
            print(f"ERROR: Stripe API error: {e}")
            return {
                "status": "failed",
                "reason": f"Stripe API error: {str(e)}",
                "requires_escalation": True
            }
        except Exception as e:
            print(f"ERROR: Refund processing failed: {e}")
            return {
                "status": "failed",
                "reason": f"Internal error: {str(e)}",
                "requires_escalation": True
            }
        finally:
            db.close()


# Singleton instance
stripe_integration = StripeIntegration()
