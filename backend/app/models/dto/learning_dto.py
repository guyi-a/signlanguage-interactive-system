"""
学习相关 DTO
"""
from pydantic import BaseModel
from typing import List


class CompareRequest(BaseModel):
    """手势对比请求模型"""
    landmarks_vector: List[float]  # 63维关键点向量（直接从MediaPipe结果提取）
    gesture_name: str  # 标准手势名称

