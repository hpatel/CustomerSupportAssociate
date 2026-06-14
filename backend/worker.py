import asyncio
from queue_manager import QueueManager
from agent.workflow import orchestrator_app
import uuid
import time
import pprint

async def run_worker_loop():
    print("INFO: Starting Agent Worker Loop to process intake queue...")
    while True:
        try:
            # Use to_thread so the blocking redis call doesn't freeze the asyncio event loop
            task = await asyncio.to_thread(QueueManager.pop_ticket_task)
            if task:
                print(f"\n[{time.strftime('%Y-%m-%d %H:%M:%S')}] INFO: Worker popped new ticket from queue:")
                print(f"  Source: {task.get('source')}")
                print(f"  Sender: {task.get('sender')}")
                print(f"  Subject: {task.get('subject')}")
                
                # Create LangGraph initial state
                initial_state = {
                    "ticket_id": str(uuid.uuid4()),
                    "external_ticket_id": str(task.get("ticket_id", "")),
                    "source": task.get("source"),
                    "user_email": task.get("sender", "unknown")[:100],  
                    "user_message": f"Subject: {task.get('subject', '')}\n\n{task.get('body', '')}",
                    "intent": None,
                    "retrieved_context": [],
                    "proposed_action": None,
                    "action_payload": None,
                    "confidence_score": 0.0,
                    "routing_decision": None,
                    "final_response": None
                }
                
                print(f"INFO: Invoking agent pipeline for ticket {initial_state['ticket_id']}...")
                
                # Note: Using orchestrator_app.ainvoke which is async
                final_state = await orchestrator_app.ainvoke(initial_state)
                
                print(f"INFO: Agent finished processing ticket {initial_state['ticket_id']}.")
                print("  Decision:", final_state.get("routing_decision"))
                print("  Intent:", final_state.get("intent"))
                print("  Confidence:", final_state.get("confidence_score"))
                if final_state.get("action_payload"):
                    print("  Action Payload:", final_state.get("action_payload"))
                    
                # If auto-resolved and from Zendesk, update the Zendesk ticket
                if final_state.get("routing_decision") == "auto-resolve" and final_state.get("source") == "zendesk":
                    from tools.integrations import ZendeskIntegration
                    ext_id = final_state.get("external_ticket_id")
                    response_text = final_state.get("final_response", "Agent resolved the ticket automatically.")
                    if ext_id:
                        # You could also to_thread this if it's blocking
                        res = await asyncio.to_thread(ZendeskIntegration.resolve_ticket, ext_id, response_text)
                        print(f"INFO: Zendesk ticket {ext_id} resolution update result: {res}")
            else:
                # No tasks in queue, pop_ticket_task uses brpop with timeout=1, so we just loop
                # Yield control to event loop to allow other tasks (like poll_zendesk) to run
                await asyncio.sleep(0.1)
                
        except Exception as e:
            print(f"ERROR: Worker encountered an error: {e}")
            import traceback
            traceback.print_exc()
            await asyncio.sleep(5)

if __name__ == "__main__":
    asyncio.run(run_worker_loop())
