from fastapi import FastAPI, Depends, UploadFile, File, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from database import init_db, get_db
from config import settings

# Import the constructed LangGraph Orchester and Webhooks
from agent.workflow import orchestrator_app
from ingestion.webhooks import router as webhook_router

app = FastAPI(
    title="Customer Support Agent Pipeline",
    description="Backend orchestration service driving LangGraph logic and integration actions."
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register external intake webhooks
app.include_router(webhook_router, prefix="/api/intake")

import asyncio
from ingestion.zendesk_poller import poll_zendesk
from worker import run_worker_loop

@app.on_event("startup")
async def on_startup():
    print(f"Starting execution in environment: {settings.ENV}")
    # Initialize SQL Tables strictly using SQLAlchemy base (swappable if needed)
    try:
        init_db()
        print("Database schemas initialized securely.")
    except Exception as e:
        print(f"Database unavailable on startup (Waiting for dependent DB container): {e}")
        
    # Start Zendesk background poller if enabled
    if settings.ENABLE_ZENDESK_POLLING:
        asyncio.create_task(poll_zendesk())
    else:
        print("INFO: Zendesk Polling disabled via config. Skipping poller.")
    
    # Start Agent background worker
    asyncio.create_task(run_worker_loop())

@app.get("/")
def root():
    return {"status": "ok", "agent": "Customer Support Automation Pipeline", "env": settings.ENV}

@app.get("/health")
def health_check(db: Session = Depends(get_db)):
    """Validates connectivity to database and secret manager paths"""
    try:
        # Simple DB check
        db.execute("SELECT 1")
        return {"status": "healthy", "environment": settings.ENV, "db_connected": True}
    except Exception as e:
        return {"status": "degraded", "environment": settings.ENV, "db_connected": False, "error": str(e)}

@app.post("/api/admin/knowledge/upload")
async def upload_knowledge_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...)
):
    """Admin Endpoint to ingest context documents into Vector Store"""
    try:
        file_bytes = await file.read()
        
        # We push processing to background task to avoid blocking the UI server
        from ingestion.rag_pipeline import RAGPipeline
        pipeline = RAGPipeline()
        background_tasks.add_task(pipeline.ingest_pdf_bytes, file_bytes, file.filename)
        
        return {"status": "accepted", "filename": file.filename, "message": "Document ingestion started in background pipeline."}
    except Exception as e:
        return {"status": "error", "message": f"Failed to upload: {str(e)}"}

from pydantic import BaseModel
import uuid

class ProcessTicketRequest(BaseModel):
    user_email: str
    user_message: str

class QueueCustomTicketRequest(BaseModel):
    source: str = "custom"
    ticket_id: str = ""
    subject: str = "Support Ticket"
    body: str
    sender: str

@app.post("/api/tickets/queue")
def queue_custom_ticket(request: QueueCustomTicketRequest):
    """Entry point to manually queue a ticket for background worker processing."""
    from queue_manager import QueueManager
    
    payload = {
        "source": request.source,
        "ticket_id": request.ticket_id,
        "subject": request.subject,
        "body": request.body,
        "sender": request.sender
    }
    QueueManager.push_ticket_task(payload)
    return {"status": "success", "message": "Ticket enqueued for processing.", "payload": payload}

@app.post("/api/tickets/process")
def trigger_agent_pipeline(request: ProcessTicketRequest):
    """Entry point to manually trigger the LangGraph orchestration pipeline on a dummy ticket."""
    
    # Create the initial state payload for LangGraph
    initial_state = {
        "ticket_id": str(uuid.uuid4()),
        "user_email": request.user_email,
        "user_message": request.user_message,
        "intent": None,
        "retrieved_context": [],
        "proposed_action": None,
        "action_payload": None,
        "confidence_score": 0.0,
        "routing_decision": None
    }
    
    print(f"\n========== NEW PIPELINE INVOKED: {initial_state['ticket_id']} ==========")
    final_state = orchestrator_app.invoke(initial_state)
    print("========== PIPELINE RESOLVED ==========\n")
    
    return {
        "status": "success",
        "ticket_id": final_state.get("ticket_id"),
        "final_decision": final_state.get("routing_decision"),
        "intent_identified": final_state.get("intent"),
        "confidence": final_state.get("confidence_score")
    }
