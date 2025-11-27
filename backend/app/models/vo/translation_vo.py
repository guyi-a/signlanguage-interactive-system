"""
翻译相关 VO
"""
from pydantic import BaseModel
from typing import Optional, List


class RecognitionResponse(BaseModel):
    """识别响应"""
    status: str
    message: Optional[str] = None
    recognized_text: Optional[str] = None
    confidence: float = 0.0
    sign_name: Optional[str] = None
    landmarks_vector: Optional[List[float]] = None  # 可选：返回向量用于调试

