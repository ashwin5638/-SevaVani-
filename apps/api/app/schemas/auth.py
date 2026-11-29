from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
import uuid


class OTPSendRequest(BaseModel):
    phone: str = Field(..., pattern=r'^\+?[1-9]\d{9,14}$')


class OTPVerifyRequest(BaseModel):
    phone: str = Field(..., pattern=r'^\+?[1-9]\d{9,14}$')
    otp: str = Field(..., pattern=r'^\d{6}$')


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    worker: "WorkerResponse"


class RefreshRequest(BaseModel):
    refresh_token: str


class WorkerResponse(BaseModel):
    id: uuid.UUID
    phone: str
    name: str
    role: str
    language: str

    class Config:
        from_attributes = True