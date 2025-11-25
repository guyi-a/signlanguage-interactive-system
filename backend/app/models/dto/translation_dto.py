"""
翻译相关 DTO
"""
from pydantic import BaseModel
from typing import List


class VectorRequest(BaseModel):
    """向量请求模型（单帧识别）"""
    landmarks_vector: List[float]  # 63维关键点向量


class SequenceRequest(BaseModel):
    """手势序列请求模型（序列翻译）"""
    vectors_sequence: List[List[float]]  # 连续多帧的63维关键点向量序列

