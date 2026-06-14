from abc import ABC, abstractmethod
from typing import List, Optional
from uuid import UUID
from sqlalchemy.orm import Session
import models

# Abstract Base Repository - Ensures swappability constraint
class TicketRepository(ABC):
    @abstractmethod
    def get_ticket(self, ticket_id: UUID) -> Optional[models.Ticket]:
        pass
        
    @abstractmethod
    def create_ticket(self, ticket_data: dict) -> models.Ticket:
        pass

# PostgreSQL implementation of the repository
class PostgresTicketRepository(TicketRepository):
    def __init__(self, db_session: Session):
        self.db = db_session
        
    def get_ticket(self, ticket_id: UUID) -> Optional[models.Ticket]:
        return self.db.query(models.Ticket).filter(models.Ticket.id == ticket_id).first()
        
    def create_ticket(self, ticket_data: dict) -> models.Ticket:
        db_ticket = models.Ticket(**ticket_data)
        self.db.add(db_ticket)
        self.db.commit()
        self.db.refresh(db_ticket)
        return db_ticket
