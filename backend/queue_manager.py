import json
import redis
from config import settings

# Initialize strict redis connection
redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)

class QueueManager:
    """Manages appending and popping tasks from the Redis Queue"""
    
    TICKET_QUEUE_NAME = "intake:tickets"
    
    @staticmethod
    def push_email_task(sender: str, subject: str, body: str):
        task_payload = {
            "source": "email",
            "sender": sender,
            "subject": subject,
            "body": body
        }
        redis_client.lpush(QueueManager.TICKET_QUEUE_NAME, json.dumps(task_payload))
        print(f"INFO: Enqueued email intake task for {sender}")
        
    @staticmethod
    def push_ticket_task(payload: dict):
        redis_client.lpush(QueueManager.TICKET_QUEUE_NAME, json.dumps(payload))
        print(f"INFO: Enqueued generic intake task from {payload.get('source')}")
        
    @staticmethod
    def pop_ticket_task():
        # Block for 1 second waiting for tasks
        result = redis_client.brpop(QueueManager.TICKET_QUEUE_NAME, timeout=1)
        if result:
            queue_name, payload_str = result
            return json.loads(payload_str)
        return None
