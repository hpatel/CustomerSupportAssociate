"""
AfterShip API integration for shipment tracking.
"""
import httpx
from typing import Dict, Optional, List
from config import settings


class AfterShipIntegration:
    """AfterShip API for tracking shipments across carriers."""

    def __init__(self):
        """Initialize AfterShip API client."""
        self.api_key = settings.AFTERSHIP_API_KEY
        self.base_url = "https://api.aftership.com/v4"
        self.headers = {
            "aftership-api-key": self.api_key,
            "Content-Type": "application/json"
        }

    async def get_tracking(
        self,
        tracking_number: str,
        carrier_slug: Optional[str] = None
    ) -> Dict:
        """
        Get tracking information for a shipment.
        
        Args:
            tracking_number: Tracking number
            carrier_slug: Optional carrier slug (e.g., 'ups', 'fedex', 'usps')
            
        Returns:
            {
                "status": "success"/"failed",
                "tracking_number": str,
                "carrier": str,
                "status_description": str,
                "last_event": str,
                "tracking_url": str,
                "estimated_delivery": str
            }
        """
        print(f"--- TOOL: Looking up tracking for {tracking_number} ---")
        
        try:
            # Build tracking ID
            if carrier_slug:
                tracking_id = f"{carrier_slug}/{tracking_number}"
            else:
                tracking_id = tracking_number
            
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/trackings/{tracking_id}",
                    headers=self.headers,
                    timeout=10.0
                )
                response.raise_for_status()
                
                data = response.json().get("data", {}).get("tracking", {})
                
                # Map AfterShip status to human-readable
                status_map = {
                    "Pending": "Label created, awaiting pickup",
                    "InfoReceived": "Shipping information received",
                    "InTransit": "Package in transit",
                    "OutForDelivery": "Out for delivery",
                    "AttemptFail": "Delivery attempt failed",
                    "Delivered": "Delivered",
                    "Exception": "Delivery exception",
                    "Expired": "Tracking expired"
                }
                
                tag = data.get("tag", "Unknown")
                status_description = status_map.get(tag, tag)
                
                # Get last checkpoint
                checkpoints = data.get("checkpoints", [])
                last_event = ""
                if checkpoints:
                    last_checkpoint = checkpoints[-1]
                    last_event = f"{last_checkpoint.get('message', '')} - {last_checkpoint.get('location', '')}"
                
                return {
                    "status": "success",
                    "tracking_number": data.get("tracking_number", tracking_number),
                    "carrier": data.get("slug", carrier_slug or "unknown"),
                    "carrier_name": data.get("title", ""),
                    "status_tag": tag,
                    "status_description": status_description,
                    "last_event": last_event,
                    "tracking_url": data.get("tracking_url", ""),
                    "estimated_delivery": data.get("expected_delivery", ""),
                    "checkpoints": checkpoints
                }
                
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                return {
                    "status": "failed",
                    "reason": "Tracking number not found"
                }
            print(f"ERROR: AfterShip API error: {e}")
            return {
                "status": "failed",
                "reason": f"AfterShip API error: {str(e)}"
            }
        except Exception as e:
            print(f"ERROR: Tracking lookup failed: {e}")
            return {
                "status": "failed",
                "reason": f"Tracking error: {str(e)}"
            }

    async def create_tracking(
        self,
        tracking_number: str,
        carrier_slug: str,
        order_id: Optional[str] = None,
        customer_email: Optional[str] = None
    ) -> Dict:
        """
        Add a new tracking to AfterShip for monitoring.
        
        Args:
            tracking_number: Tracking number
            carrier_slug: Carrier slug (e.g., 'ups', 'fedex')
            order_id: Optional order ID for reference
            customer_email: Optional customer email for notifications
            
        Returns:
            {"status": "success"/"failed", "tracking_id": str}
        """
        print(f"--- TOOL: Creating AfterShip tracking for {tracking_number} ---")
        
        try:
            payload = {
                "tracking": {
                    "tracking_number": tracking_number,
                    "slug": carrier_slug
                }
            }
            
            if order_id:
                payload["tracking"]["order_id"] = order_id
            
            if customer_email:
                payload["tracking"]["emails"] = [customer_email]
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/trackings",
                    headers=self.headers,
                    json=payload,
                    timeout=10.0
                )
                response.raise_for_status()
                
                data = response.json().get("data", {}).get("tracking", {})
                
                return {
                    "status": "success",
                    "tracking_id": data.get("id", ""),
                    "tracking_number": tracking_number,
                    "carrier": carrier_slug
                }
                
        except Exception as e:
            print(f"ERROR: Failed to create tracking: {e}")
            return {
                "status": "failed",
                "reason": f"AfterShip error: {str(e)}"
            }

    def map_carrier_from_name(self, carrier_name: str) -> str:
        """
        Map common carrier names to AfterShip slugs.
        
        Args:
            carrier_name: Carrier name (e.g., "UPS", "FedEx")
            
        Returns:
            AfterShip carrier slug
        """
        carrier_map = {
            "ups": "ups",
            "fedex": "fedex",
            "usps": "usps",
            "dhl": "dhl",
            "amazon": "amazon",
            "ontrac": "ontrac",
            "lasership": "lasership"
        }
        
        carrier_lower = carrier_name.lower()
        for key, slug in carrier_map.items():
            if key in carrier_lower:
                return slug
        
        return "unknown"


# Singleton instance
aftership_integration = AfterShipIntegration()
