"""
DTO (Data Transfer Object) - 请求数据传输对象
"""
from .detection_dto import ImageRequest as DetectionImageRequest
from .translation_dto import VectorRequest
from .dialogue_dto import ChatRequest, CreateSessionRequest

__all__ = [
    "DetectionImageRequest",
    "VectorRequest",
    "ChatRequest",
    "CreateSessionRequest",
]

