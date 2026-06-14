"""
Enhanced webhook endpoints with validation, deduplication, and Pub/Sub publishing.
"""
from fastapi import APIRouter, Request, HTTPException
from queue_manager import QueueManager
from ingestion.webhook_validators import (
    validate_zendesk_webhook,
    validate_salesforce_webhook,
    WebhookDeduplicator
)
from ingestion.pubsub_publisher import pubsub_publisher
from models import WebhookLog, Base
from database import get_db
from sqlalchemy.orm import Session
import time
import json

router = APIRouter()


@router.post("/webhooks/zendesk/{client_id}")
async def zendesk_webhook_intake(client_id: str, request: Request):
    """
    Enhanced Zendesk webhook endpoint with:
    - HMAC-SHA256 signature validation
    - Redis-based deduplication (24-hour TTL)
    - GCP Pub/Sub event publishing
    - < 500ms response time SLA
    
    URL: https://api.supportiq.ai/webhooks/zendesk/{client_id}
    """
    start_time = time.time()
    
    try:
        # Step 1: Validate webhook signature
        payload = await validate_zendesk_webhook(request, client_id)
        
        # Step 2: Generate unique webhook ID
        webhook_id = WebhookDeduplicator.generate_webhook_id(payload, "zendesk")
        
        # Step 3: Check for duplicates
        if WebhookDeduplicator.is_duplicate(webhook_id):
            return {
                "status": "success",
                "message": "Duplicate webhook ignored",
                "webhook_id": webhook_id
            }
        
        # Step 4: Extract enhanced fields
        ticket_data = extract_zendesk_fields(payload)
        ticket_data["client_id"] = client_id
        ticket_data["source"] = "zendesk"
        
        # Step 5: Log webhook to database (async, non-blocking)
        payload_hash = WebhookDeduplicator.compute_payload_hash(payload)
        # Note: In production, use background task for DB write
        
        # Step 6: Publish to Pub/Sub
        try:
            message_id = pubsub_publisher.publish_ticket_event(client_id, ticket_data)
            print(f"INFO: Published Zendesk webhook to Pub/Sub: {message_id}")
        except Exception as e:
            print(f"WARNING: Pub/Sub publish failed, falling back to queue: {e}")
        
        # Step 7: Queue for processing (backward compatibility)
        QueueManager.push_ticket_task(ticket_data)
        
        # Calculate response time
        elapsed_ms = (time.time() - start_time) * 1000
        
        return {
            "status": "success",
            "message": "Zendesk webhook processed successfully",
            "webhook_id": webhook_id,
            "client_id": client_id,
            "response_time_ms": round(elapsed_ms, 2)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"ERROR: Zendesk webhook processing failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/webhooks/salesforce/{client_id}")
async def salesforce_webhook_intake(client_id: str, request: Request):
    """
    Enhanced Salesforce webhook endpoint with:
    - Certificate-based signature validation
    - Platform Event/CDC JSON support
    - Redis-based deduplication
    - GCP Pub/Sub event publishing
    - < 500ms response time SLA
    
    URL: https://api.supportiq.ai/webhooks/salesforce/{client_id}
    """
    start_time = time.time()
    
    try:
        # Step 1: Validate webhook certificate
        payload = await validate_salesforce_webhook(request, client_id)
        
        # Step 2: Generate unique webhook ID
        webhook_id = WebhookDeduplicator.generate_webhook_id(payload, "salesforce")
        
        # Step 3: Check for duplicates
        if WebhookDeduplicator.is_duplicate(webhook_id):
            return {
                "status": "success",
                "message": "Duplicate webhook ignored",
                "webhook_id": webhook_id
            }
        
        # Step 4: Extract Salesforce Case fields
        ticket_data = extract_salesforce_fields(payload)
        ticket_data["client_id"] = client_id
        ticket_data["source"] = "salesforce"
        
        # Step 5: Publish to Pub/Sub
        try:
            message_id = pubsub_publisher.publish_ticket_event(client_id, ticket_data)
            print(f"INFO: Published Salesforce webhook to Pub/Sub: {message_id}")
        except Exception as e:
            print(f"WARNING: Pub/Sub publish failed, falling back to queue: {e}")
        
        # Step 6: Queue for processing
        QueueManager.push_ticket_task(ticket_data)
        
        # Calculate response time
        elapsed_ms = (time.time() - start_time) * 1000
        
        return {
            "status": "success",
            "message": "Salesforce webhook processed successfully",
            "webhook_id": webhook_id,
            "client_id": client_id,
            "response_time_ms": round(elapsed_ms, 2)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"ERROR: Salesforce webhook processing failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


def extract_zendesk_fields(payload: dict) -> dict:
    """
    Extract enhanced fields from Zendesk webhook payload.
    
    Fields extracted:
    - ticket_id, ticket_status, subject, description
    - requester_email, requester_name
    - created_at, updated_at
    - tags, priority
    """
    # Handle both direct ticket object and nested detail
    ticket = payload.get("detail", payload)
    
    # Extract requester info
    requester = ticket.get("requester", {})
    if isinstance(requester, dict):
        requester_email = requester.get("email", "")
        requester_name = requester.get("name", "")
    else:
        requester_email = ticket.get("requester_email", "")
        requester_name = ticket.get("requester_name", "")
    
    return {
        "ticket_id": str(ticket.get("id", "")),
        "external_ticket_id": str(ticket.get("id", "")),
        "status": ticket.get("status", "new"),
        "subject": ticket.get("subject", "No Subject"),
        "body": ticket.get("description", ""),
        "sender": requester_email or requester_name or "unknown",
        "requester_email": requester_email,
        "requester_name": requester_name,
        "created_at": ticket.get("created_at", ""),
        "updated_at": ticket.get("updated_at", ""),
        "tags": ticket.get("tags", []),
        "priority": ticket.get("priority", "normal")
    }


def extract_salesforce_fields(payload: dict) -> dict:
    """
    Extract fields from Salesforce Platform Event/CDC payload.
    
    Fields extracted:
    - Case ID, Status, Subject, Description
    - Contact Email, Contact Name
    - CreatedDate, LastModifiedDate
    - Priority
    """
    return {
        "ticket_id": payload.get("Id", ""),
        "external_ticket_id": payload.get("Id", ""),
        "status": payload.get("Status", "New"),
        "subject": payload.get("Subject", "New Case"),
        "body": payload.get("Description", ""),
        "sender": payload.get("ContactEmail", "unknown@salesforce.com"),
        "requester_email": payload.get("ContactEmail", ""),
        "requester_name": payload.get("ContactName", ""),
        "created_at": payload.get("CreatedDate", ""),
        "updated_at": payload.get("LastModifiedDate", ""),
        "priority": payload.get("Priority", "Medium").lower()
    }


# Legacy endpoint for backward compatibility
@router.post("/zendesk/webhook")
async def zendesk_intake_legacy(request: Request):
    """
    Legacy Zendesk webhook endpoint (no validation).
    Redirects to default client.
    """
    try:
        payload = await request.json()
        
        # Determine payload style
        if "detail" in payload:
            detail = payload["detail"]
            sender = detail.get("requester_id", "unknown_requester_id")
            subject = detail.get("subject", "No Subject")
            body = detail.get("description", "")
            ticket_id = detail.get("id", "")
        else:
            requester = payload.get("requester", {})
            sender = requester.get("email") or requester.get("name") or "unknown_requester"
            subject = payload.get("subject", "No Subject")
            body = payload.get("description", "")
            ticket_id = payload.get("ticket_id", "")
            
        ticket_payload = {
            "source": "zendesk",
            "ticket_id": str(ticket_id),
            "sender": sender,
            "subject": subject,
            "body": body
        }
        
        QueueManager.push_ticket_task(ticket_payload)
        
        return {
            "status": "success",
            "message": "Zendesk ticket enqueued successfully (legacy endpoint)",
            "source": sender
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}


@router.post("/salesforce/webhook")
async def salesforce_intake_legacy(request: Request):
    """
    Legacy Salesforce webhook endpoint (no validation).
    """
    try:
        payload = await request.json()
        
        sender = payload.get("ContactEmail", "unknown@salesforce.com")
        subject = payload.get("Subject", "New Case")
        body = payload.get("Description", "")
        
        QueueManager.push_email_task(sender=sender, subject=subject, body=body)
        
        return {
            "status": "success",
            "message": "Salesforce Case enqueued successfully (legacy endpoint)"
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}
