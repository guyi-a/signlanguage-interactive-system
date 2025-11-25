"""
DTO (Data Transfer Object) - 请求数据传输对象
"""
from .detection_dto import ImageRequest as DetectionImageRequest
from .translation_dto import ImageRequest as TranslationImageRequest, SequenceRequest
from .dialogue_dto import DialogueRequest
from .learning_dto import CompareRequest

__all__ = [
    "DetectionImageRequest",
    "TranslationImageRequest",
    "SequenceRequest",
    "DialogueRequest",
    "CompareRequest",
]

