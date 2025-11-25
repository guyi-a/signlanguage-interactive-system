"""
VO (Value Object) - 响应值对象
"""
from .detection_vo import DetectionResponse, HealthResponse
from .translation_vo import RecognitionResponse, TranslationResponse
from .dialogue_vo import DialogueResponse
from .learning_vo import TemplateResponse, CompareResponse

__all__ = [
    "DetectionResponse",
    "HealthResponse",
    "RecognitionResponse",
    "TranslationResponse",
    "DialogueResponse",
    "TemplateResponse",
    "CompareResponse",
]

