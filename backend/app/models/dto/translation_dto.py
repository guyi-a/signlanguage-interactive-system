"""
翻译相关 DTO
"""
from pydantic import BaseModel
from typing import List


class VectorRequest(BaseModel):
    """向量请求模型（单帧识别）"""
    landmarks_vector: List[float]  # 42维关键点向量

