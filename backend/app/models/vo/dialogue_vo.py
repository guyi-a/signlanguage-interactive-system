"""
对话相关 VO
"""
from pydantic import BaseModel
from typing import Optional


class SessionResponse(BaseModel):
    """会话创建响应"""
    status: str
    chat_id: str
    message: Optional[str] = None


class ChatResponse(BaseModel):
    """对话响应"""
    status: str
    ai_reply: Optional[str] = None
    chat_id: Optional[str] = None
    message: Optional[str] = None


class ChatListItem(BaseModel):
    """对话列表项"""
    chat_id: str
    preview: str
    message_count: int


class ChatListResponse(BaseModel):
    """对话列表响应"""
    status: str
    chats: list[ChatListItem]
    message: Optional[str] = None


class ChatMessagesResponse(BaseModel):
    """对话消息响应"""
    status: str
    chat_id: str
    messages: list[dict]
    message: Optional[str] = None

