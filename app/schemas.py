from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


# --- Common ---
class ResponseBase(BaseModel):
    code: int = 0
    msg: str = "OK"


# --- Auth ---
class LoginRequest(BaseModel):
    username: str
    password: str


class RegisterRequest(BaseModel):
    username: str
    password: str


class AuthResponse(ResponseBase):
    data: Optional[dict] = None  # {"user_id": int, "token": str}


# --- Asset ---
class AssetUploadResponse(ResponseBase):
    data: Optional[dict] = None  # {"asset_id": int, "url": str}


# --- Session ---
class SessionCreateRequest(BaseModel):
    title: Optional[str] = "新对话"
    device_info: Optional[str] = None


class SessionItem(BaseModel):
    session_id: int
    title: str
    updated_at: datetime
    status: int

    class Config:
        from_attributes = True


class SessionListResponse(ResponseBase):
    data: Optional[List[SessionItem]] = None


class SessionCreateResponse(ResponseBase):
    data: Optional[dict] = None  # {"session_id": int}


class SessionDetailResponse(ResponseBase):
    data: Optional[dict] = None  # {"session_id", "title", "human_asset_id", "human_image_url", "cloth_asset_id", "cloth_image_url"}


# --- Message ---
class MessageSendRequest(BaseModel):
    session_id: int
    content: str
    asset_ids: Optional[str] = None  # e.g. "5001,5002"
    output_size: Optional[str] = "1536"  # "1024", "1536", "2048"
    feature_mode: Optional[str] = None  # "rating", "share"
    category: Optional[str] = "upper_body"  # "upper_body", "lower_body", "dress"
    model_version: Optional[str] = "1.5"  # "1.0", "1.5"
    style_guidance: Optional[str] = ""  # e.g. "优雅知性风格，偏暖色调"


class MessageItem(BaseModel):
    id: int
    role: str
    content: str
    created_at: datetime

    class Config:
        from_attributes = True


class MessageSendResponse(ResponseBase):
    data: Optional[dict] = None  # {"reply": str, "task_id": Optional[str], "result_url": Optional[str]}


class MessageListResponse(ResponseBase):
    data: Optional[List[MessageItem]] = None


# --- Task ---
class TaskStatusResponse(ResponseBase):
    data: Optional[dict] = None  # {"status": int, "result_url": Optional[str], "percent": float}
