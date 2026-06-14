"""
Shopify and WooCommerce integrations for order lookup with Redis caching.
"""
import re
import json
import redis
import httpx
from typing import Dict, List, Optional
from config import settings

# Initialize Redis for caching
redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)


class OrderCache:
    """Redis-based order caching with 5-minute TTL."""

    @staticmethod
    def get_cache_key(client_id: str, order_id: str) -> str:
        """Generate cache key for order data."""
        return f"order:{client_id}:{order_id}"

    @staticmethod
    def get_cached_order(client_id: str, order_id: str) -> Optional[Dict]:
        """Retrieve cached order data."""
        key = OrderCache.get_cache_key(client_id, order_id)
        cached = redis_client.get(key)
        
        if cached:
            print(f"INFO: Order cache hit for {order_id}")
            return json.loads(cached)
        return None

    @staticmethod
    def cache_order(client_id: str, order_id: str, order_data: Dict):
        """Cache order data with TTL."""
        key = OrderCache.get_cache_key(client_id, order_id)
        redis_client.setex(
            key,
            settings.REDIS_ORDER_CACHE_TTL_SECONDS,
            json.dumps(order_data)
        )
        print(f"INFO: Cached order {order_id} for {settings.REDIS_ORDER_CACHE_TTL_SECONDS}s")


class OrderNumberExtractor:
    """Extract order numbers from email text using regex patterns."""

    # Common order number patterns
    PATTERNS = [
        r'#(\d{6,10})',  # #123456
        r'order[:\s#]+(\d{6,10})',  # Order: 123456, Order #123456
        r'ORD[-_]?(\w{6,12})',  # ORD-ABC123, ORD_ABC123
        r'order\s+number[:\s]+(\w{6,12})',  # Order number: ABC123
    ]

    @staticmethod
    def extract_order_numbers(text: str) -> List[str]:
        """
        Extract potential order numbers from text.
        
        Returns:
            List of extracted order numbers
        """
        order_numbers = []
        text_lower = text.lower()
        
        for pattern in OrderNumberExtractor.PATTERNS:
            matches = re.findall(pattern, text_lower, re.IGNORECASE)
            order_numbers.extend(matches)
        
        # Remove duplicates while preserving order
        seen = set()
        unique_orders = []
        for order_num in order_numbers:
            if order_num not in seen:
                seen.add(order_num)
                unique_orders.append(order_num)
        
        return unique_orders


class ShopifyIntegration:
    """Shopify Admin API integration for order lookup."""

    def __init__(self):
        """Initialize Shopify API client."""
        self.api_key = settings.SHOPIFY_API_KEY
        self.api_secret = settings.SHOPIFY_API_SECRET
        self.shop_domain = settings.SHOPIFY_SHOP_DOMAIN
        self.base_url = f"https://{self.shop_domain}/admin/api/2024-01"

    async def get_order_by_email(
        self,
        user_email: str,
        client_id: str = "default"
    ) -> Dict:
        """
        Lookup orders by customer email.
        
        Args:
            user_email: Customer email address
            client_id: Client identifier for caching
            
        Returns:
            {"status": "success"/"failed", "orders": [...]}
        """
        print(f"--- TOOL: Looking up Shopify orders for {user_email} ---")
        
        if settings.USE_MOCK_ORDERS:
            from mock_data import get_mock_orders
            return {"status": "success", "orders": get_mock_orders()}
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/orders.json",
                    params={"email": user_email, "status": "any"},
                    auth=(self.api_key, self.api_secret),
                    timeout=10.0
                )
                response.raise_for_status()
                
                orders = response.json().get("orders", [])
                
                # Cache each order
                for order in orders:
                    order_id = str(order.get("id", ""))
                    if order_id:
                        OrderCache.cache_order(client_id, order_id, order)
                
                return {"status": "success", "orders": orders}
                
        except Exception as e:
            print(f"ERROR: Shopify API call failed: {e}")
            return {
                "status": "failed",
                "reason": f"Shopify API error: {str(e)}"
            }

    async def get_order_by_id(
        self,
        order_id: str,
        client_id: str = "default"
    ) -> Optional[Dict]:
        """
        Get specific order by ID with caching.
        
        Args:
            order_id: Order identifier
            client_id: Client identifier
            
        Returns:
            Order data or None
        """
        # Check cache first
        cached = OrderCache.get_cached_order(client_id, order_id)
        if cached:
            return cached
        
        if settings.USE_MOCK_ORDERS:
            from mock_data import get_mock_orders
            orders = get_mock_orders()
            return orders[0] if orders else None
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/orders/{order_id}.json",
                    auth=(self.api_key, self.api_secret),
                    timeout=10.0
                )
                response.raise_for_status()
                
                order = response.json().get("order", {})
                
                # Cache the order
                if order:
                    OrderCache.cache_order(client_id, order_id, order)
                
                return order
                
        except Exception as e:
            print(f"ERROR: Shopify order lookup failed: {e}")
            return None


class WooCommerceIntegration:
    """WooCommerce REST API integration for order lookup."""

    def __init__(self):
        """Initialize WooCommerce API client."""
        self.base_url = settings.WOOCOMMERCE_URL
        self.consumer_key = settings.WOOCOMMERCE_CONSUMER_KEY
        self.consumer_secret = settings.WOOCOMMERCE_CONSUMER_SECRET

    async def get_order_by_email(
        self,
        user_email: str,
        client_id: str = "default"
    ) -> Dict:
        """
        Lookup orders by customer email.
        
        Args:
            user_email: Customer email
            client_id: Client identifier
            
        Returns:
            {"status": "success"/"failed", "orders": [...]}
        """
        print(f"--- TOOL: Looking up WooCommerce orders for {user_email} ---")
        
        if settings.USE_MOCK_ORDERS:
            from mock_data import get_mock_orders
            return {"status": "success", "orders": get_mock_orders()}
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/wp-json/wc/v3/orders",
                    params={"customer": user_email},
                    auth=(self.consumer_key, self.consumer_secret),
                    timeout=10.0
                )
                response.raise_for_status()
                
                orders = response.json()
                
                # Cache each order
                for order in orders:
                    order_id = str(order.get("id", ""))
                    if order_id:
                        OrderCache.cache_order(client_id, order_id, order)
                
                return {"status": "success", "orders": orders}
                
        except Exception as e:
            print(f"ERROR: WooCommerce API call failed: {e}")
            return {
                "status": "failed",
                "reason": f"WooCommerce API error: {str(e)}"
            }


# Singleton instances
shopify_integration = ShopifyIntegration()
woocommerce_integration = WooCommerceIntegration()
