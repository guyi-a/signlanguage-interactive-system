"""
对话相关 VO
"""
from pydantic import BaseModel
from typing import Optional


class DialogueResponse(BaseModel):
    """对话响应"""
    status: str
    message: Optional[str] = None
    recognized_text: Optional[str] = None
    ai_reply: Optional[str] = None
    confidence: float = 0.0
    user_id: str

