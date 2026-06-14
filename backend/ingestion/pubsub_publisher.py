"""
GCP Pub/Sub publisher for webhook events.
"""
import json
from typing import Dict, Optional
from google.cloud import pubsub_v1
from config import settings


class PubSubPublisher:
    """Publishes validated webhook events to GCP Pub/Sub topics."""

    def __init__(self):
        """Initialize Pub/Sub publisher client."""
        if settings.USE_MOCK_PUBSUB:
            self.publisher = None
            print("INFO: Using mock Pub/Sub publisher")
        else:
            self.publisher = pubsub_v1.PublisherClient()
            self.project_id = settings.GCP_PUBSUB_PROJECT_ID
            print(f"INFO: Initialized Pub/Sub publisher for project: {self.project_id}")

    def get_topic_path(self, client_id: str) -> str:
        """
        Get the full topic path for a client.
        
        Args:
            client_id: Client identifier
            
        Returns:
            Full topic path: projects/{project}/topics/ticket-events-{client_id}
        """
        topic_name = f"{settings.GCP_PUBSUB_TOPIC_PREFIX}-{client_id}"
        return self.publisher.topic_path(self.project_id, topic_name)

    def publish_event(
        self,
        client_id: str,
        event_type: str,
        payload: Dict,
        attributes: Optional[Dict[str, str]] = None
    ) -> str:
        """
        Publish an event to the client-specific Pub/Sub topic.
        
        Args:
            client_id: Client identifier
            event_type: Type of event (e.g., 'ticket.created', 'ticket.updated')
            payload: Event payload data
            attributes: Optional message attributes for filtering
            
        Returns:
            Message ID from Pub/Sub (or 'mock' if using mock publisher)
        """
        if settings.USE_MOCK_PUBSUB:
            print(f"MOCK: Publishing to topic ticket-events-{client_id}")
            print(f"  Event Type: {event_type}")
            print(f"  Payload: {json.dumps(payload, indent=2)}")
            return "mock-message-id"

        try:
            topic_path = self.get_topic_path(client_id)
            
            # Prepare message data
            message_data = json.dumps({
                "event_type": event_type,
                "payload": payload,
                "timestamp": payload.get("created_at") or payload.get("timestamp")
            }).encode("utf-8")
            
            # Prepare attributes
            message_attributes = attributes or {}
            message_attributes.update({
                "event_type": event_type,
                "client_id": client_id,
                "source": payload.get("source", "unknown")
            })
            
            # Publish message
            future = self.publisher.publish(
                topic_path,
                message_data,
                **message_attributes
            )
            
            message_id = future.result(timeout=5.0)
            print(f"INFO: Published message {message_id} to {topic_path}")
            return message_id
            
        except Exception as e:
            print(f"ERROR: Failed to publish to Pub/Sub: {e}")
            raise

    def publish_ticket_event(
        self,
        client_id: str,
        ticket_data: Dict
    ) -> str:
        """
        Convenience method to publish ticket events.
        
        Args:
            client_id: Client identifier
            ticket_data: Ticket payload from webhook
            
        Returns:
            Message ID
        """
        # Determine event type based on ticket status
        status = ticket_data.get("status", "new")
        if status == "new" or not ticket_data.get("id"):
            event_type = "ticket.created"
        else:
            event_type = "ticket.updated"
        
        return self.publish_event(
            client_id=client_id,
            event_type=event_type,
            payload=ticket_data,
            attributes={
                "ticket_id": str(ticket_data.get("id", "")),
                "priority": ticket_data.get("priority", "normal")
            }
        )


# Singleton instance
pubsub_publisher = PubSubPublisher()
