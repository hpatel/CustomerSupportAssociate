"""
Webhook validation utilities for Zendesk (HMAC) and Salesforce (Certificate).
"""
import hmac
import hashlib
import json
from typing import Optional, Dict
from cryptography import x509
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding
from fastapi import Request, HTTPException
import redis
from config import settings

# Initialize Redis client for deduplication
redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)


class ZendeskWebhookValidator:
    """Validates Zendesk webhook signatures using HMAC-SHA256."""

    @staticmethod
    def validate_signature(
        payload: bytes,
        signature: str,
        client_id: str
    ) -> bool:
        """
        Validate HMAC-SHA256 signature from Zendesk webhook.
        
        Args:
            payload: Raw request body bytes
            signature: Signature from X-Zendesk-Webhook-Signature header
            client_id: Client identifier to lookup secret
            
        Returns:
            True if signature is valid, False otherwise
        """
        # Get client-specific secret
        secrets_map = settings.get_zendesk_webhook_secrets()
        secret = secrets_map.get(client_id)
        
        if not secret:
            print(f"WARNING: No webhook secret found for client_id: {client_id}")
            return False
        
        # Compute HMAC-SHA256
        expected_signature = hmac.new(
            secret.encode('utf-8'),
            payload,
            hashlib.sha256
        ).hexdigest()
        
        # Constant-time comparison to prevent timing attacks
        return hmac.compare_digest(expected_signature, signature)


class SalesforceWebhookValidator:
    """Validates Salesforce webhook requests using certificate verification."""

    @staticmethod
    def load_certificate(cert_path: str) -> x509.Certificate:
        """Load Salesforce public certificate from file."""
        try:
            with open(cert_path, 'rb') as cert_file:
                cert_data = cert_file.read()
                return x509.load_pem_x509_certificate(cert_data, default_backend())
        except Exception as e:
            print(f"ERROR: Failed to load certificate from {cert_path}: {e}")
            raise

    @staticmethod
    def validate_certificate(
        payload: bytes,
        signature: str,
        client_id: str
    ) -> bool:
        """
        Validate Salesforce webhook using certificate-based signature.
        
        Args:
            payload: Raw request body bytes
            signature: Base64-encoded signature from header
            client_id: Client identifier to lookup certificate
            
        Returns:
            True if signature is valid, False otherwise
        """
        try:
            # Get client-specific certificate path
            cert_path = f"{settings.SALESFORCE_CERT_DIR}/{client_id}.pem"
            certificate = SalesforceWebhookValidator.load_certificate(cert_path)
            
            # Decode signature from base64
            import base64
            signature_bytes = base64.b64decode(signature)
            
            # Verify signature using certificate's public key
            public_key = certificate.public_key()
            public_key.verify(
                signature_bytes,
                payload,
                padding.PKCS1v15(),
                hashes.SHA256()
            )
            return True
        except Exception as e:
            print(f"ERROR: Certificate validation failed for client {client_id}: {e}")
            return False


class WebhookDeduplicator:
    """Redis-based webhook deduplication with configurable TTL."""

    @staticmethod
    def generate_webhook_id(payload: Dict, source: str) -> str:
        """
        Generate unique webhook ID from payload.
        
        For Zendesk: Use ticket_id + timestamp
        For Salesforce: Use Case ID + LastModifiedDate
        """
        if source == "zendesk":
            ticket_id = payload.get("ticket_id") or payload.get("id", "unknown")
            timestamp = payload.get("created_at", "")
            return f"zendesk:{ticket_id}:{timestamp}"
        elif source == "salesforce":
            case_id = payload.get("Id", "unknown")
            modified = payload.get("LastModifiedDate", "")
            return f"salesforce:{case_id}:{modified}"
        else:
            # Fallback: hash entire payload
            payload_str = json.dumps(payload, sort_keys=True)
            payload_hash = hashlib.sha256(payload_str.encode()).hexdigest()
            return f"{source}:{payload_hash}"

    @staticmethod
    def is_duplicate(webhook_id: str) -> bool:
        """
        Check if webhook has been processed recently.
        
        Args:
            webhook_id: Unique webhook identifier
            
        Returns:
            True if duplicate, False if new
        """
        key = f"webhook:dedup:{webhook_id}"
        exists = redis_client.exists(key)
        
        if exists:
            print(f"INFO: Duplicate webhook detected: {webhook_id}")
            return True
        
        # Mark as processed with TTL
        redis_client.setex(
            key,
            settings.REDIS_DEDUP_TTL_SECONDS,
            "1"
        )
        return False

    @staticmethod
    def compute_payload_hash(payload: Dict) -> str:
        """Compute SHA-256 hash of payload for audit logging."""
        payload_str = json.dumps(payload, sort_keys=True)
        return hashlib.sha256(payload_str.encode()).hexdigest()


async def validate_zendesk_webhook(
    request: Request,
    client_id: str
) -> Dict:
    """
    Validate and parse Zendesk webhook request.
    
    Args:
        request: FastAPI Request object
        client_id: Client identifier from URL path
        
    Returns:
        Parsed webhook payload
        
    Raises:
        HTTPException: If validation fails
    """
    # Get signature from header
    signature = request.headers.get("X-Zendesk-Webhook-Signature")
    if not signature:
        raise HTTPException(
            status_code=401,
            detail="Missing X-Zendesk-Webhook-Signature header"
        )
    
    # Read raw body
    body = await request.body()
    
    # Validate signature
    if not ZendeskWebhookValidator.validate_signature(body, signature, client_id):
        raise HTTPException(
            status_code=401,
            detail="Invalid webhook signature"
        )
    
    # Parse JSON payload
    try:
        payload = json.loads(body.decode('utf-8'))
    except json.JSONDecodeError:
        raise HTTPException(
            status_code=400,
            detail="Invalid JSON payload"
        )
    
    return payload


async def validate_salesforce_webhook(
    request: Request,
    client_id: str
) -> Dict:
    """
    Validate and parse Salesforce webhook request.
    
    Args:
        request: FastAPI Request object
        client_id: Client identifier from URL path
        
    Returns:
        Parsed webhook payload
        
    Raises:
        HTTPException: If validation fails
    """
    # Get signature from header
    signature = request.headers.get("X-Salesforce-Signature")
    if not signature:
        raise HTTPException(
            status_code=401,
            detail="Missing X-Salesforce-Signature header"
        )
    
    # Read raw body
    body = await request.body()
    
    # Validate certificate signature
    if not SalesforceWebhookValidator.validate_certificate(body, signature, client_id):
        raise HTTPException(
            status_code=401,
            detail="Invalid certificate signature"
        )
    
    # Parse JSON payload (Platform Events/CDC) or XML (Outbound Messages)
    content_type = request.headers.get("Content-Type", "")
    
    try:
        if "json" in content_type.lower():
            payload = json.loads(body.decode('utf-8'))
        else:
            # For SOAP XML, we'd need XML parsing (skipped per requirements)
            raise HTTPException(
                status_code=400,
                detail="SOAP XML format not supported (use Platform Events/CDC)"
            )
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise HTTPException(
            status_code=400,
            detail="Invalid payload format"
        )
    
    return payload
