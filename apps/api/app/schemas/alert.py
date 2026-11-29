from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
import uuid


class AlertResponse(BaseModel):
    id: uuid.UUID
    beneficiary_id: uuid.UUID
    visit_id: Optional[uuid.UUID] = None
    severity: str
    rule_id: str
    rule_version: str
    message_key: str
    referral_advised: bool
    acknowledged_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


class AlertAcknowledgeRequest(BaseModel):
    pass