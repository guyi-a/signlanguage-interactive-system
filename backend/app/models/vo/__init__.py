"""
VO (Value Object) - 响应值对象
"""
from .detection_vo import DetectionResponse, HealthResponse
from .translation_vo import RecognitionResponse
from .dialogue_vo import ChatResponse, SessionResponse, ChatListResponse, ChatListItem, ChatMessagesResponse

__all__ = [
    "DetectionResponse",
    "HealthResponse",
    "RecognitionResponse",
    "ChatResponse",
    "SessionResponse",
    "ChatListResponse",
    "ChatListItem",
    "ChatMessagesResponse",
]

