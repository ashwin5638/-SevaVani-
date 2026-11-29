from pydantic import BaseModel, EmailStr, Field
from typing import Literal, Optional
import uuid


class OTPSendRequest(BaseModel):
    phone: str = Field(..., pattern=r'^\+?[1-9]\d{9,14}$')


class OTPVerifyRequest(BaseModel):
    phone: str = Field(..., pattern=r'^\+?[1-9]\d{9,14}$')
    otp: str = Field(..., pattern=r'^\d{6}$')


class EmailPasswordLoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1)


class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    phone: Optional[str] = Field(default=None, pattern=r'^\+?[1-9]\d{9,14}$')
    role: Literal["ASHA", "ANGANWADI", "ANM", "SUPERVISOR"] = "ASHA"
    language: Literal["en", "hi", "te", "mr", "ta"] = "en"


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    worker: "WorkerResponse"


class RefreshRequest(BaseModel):
    refresh_token: str


class WorkerResponse(BaseModel):
    id: uuid.UUID
    phone: Optional[str] = None
    email: Optional[str] = None
    name: str
    role: str
    language: str

    class Config:
        from_attributes = True
