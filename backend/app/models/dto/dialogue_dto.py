"""
对话相关 DTO
"""
from pydantic import BaseModel
from typing import Optional


class CreateSessionRequest(BaseModel):
    """创建会话请求模型"""
    pass  # 暂时不需要额外参数


class ChatRequest(BaseModel):
    """对话请求模型"""
    message: str
    chat_id: str  # 必须提供chat_id，不能为空

