import asyncio
import httpx
from datetime import datetime, timezone
from config import settings
from queue_manager import QueueManager

async def poll_zendesk():
    """Background task to poll Zendesk for new tickets every 30 seconds."""
    print("INFO: Started background Zendesk Poller. Polling every 30 seconds.")
    
    # We track the last time we checked to avoid duplicate ingestion
    last_checked_time = datetime.now(timezone.utc)
    
    while True:
        await asyncio.sleep(30)
        
        try:
            if not settings.ZENDESK_DOMAIN or not settings.ZENDESK_EMAIL or not settings.ZENDESK_API_TOKEN:
                missing = [k for k, v in {"ZENDESK_DOMAIN": settings.ZENDESK_DOMAIN, "ZENDESK_EMAIL": settings.ZENDESK_EMAIL, "ZENDESK_API_TOKEN": settings.ZENDESK_API_TOKEN}.items() if not v]
                print(f"WARNING: Zendesk credentials missing or incomplete ({', '.join(missing)}). Polling skipped.")
                continue

            domain = settings.ZENDESK_DOMAIN.strip("/")
            url = f"{domain}/api/v2/search.json"
            
            # Find tickets created after last_checked_time
            query_time = last_checked_time.strftime("%Y-%m-%dT%H:%M:%SZ")
            query = f"type:ticket created>={query_time}"
            
            auth = (f"{settings.ZENDESK_EMAIL}/token", settings.ZENDESK_API_TOKEN)
            
            # Taking current time to establish the next checkpoint (accounting for delay in request)
            next_check_time = datetime.now(timezone.utc)
            
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    url, 
                    params={"query": query},
                    auth=auth,
                    timeout=10.0
                )
                
                if response.status_code == 200:
                    data = response.json()
                    tickets = data.get("results", [])
                    
                    if tickets:
                        print(f"INFO: Zendesk Poller found {len(tickets)} new tickets.")
                        for ticket in tickets:
                            req_id = ticket.get("requester_id", "unknown_requester_id")
                            subject = ticket.get("subject", "No Subject")
                            body = ticket.get("description", "")
                            ticket_id = str(ticket.get("id", ""))
                            
                            payload = {
                                "source": "zendesk",
                                "ticket_id": ticket_id,
                                "sender": str(req_id), 
                                "subject": subject, 
                                "body": body
                            }
                            QueueManager.push_ticket_task(payload)
                        
                        # Advance the checkpoint past success
                        last_checked_time = next_check_time
                else:
                    print(f"ERROR: Zendesk Poll failed: {response.status_code} - {response.text}")
                    
        except Exception as e:
            print(f"ERROR: Exception in Zendesk Poller: {str(e)}")
