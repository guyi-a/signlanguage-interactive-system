"""
学习相关 VO
"""
from pydantic import BaseModel
from typing import Optional, List


class DeviationInfo(BaseModel):
    """偏差信息"""
    point_index: int
    deviation: float
    description: str


class TemplateResponse(BaseModel):
    """标准手势模板响应"""
    status: str
    gesture_name: str
    description: str
    landmarks: Optional[List[float]] = None  # 标准关键点（63维向量）
    video_url: Optional[str] = None  # 标准视频URL


class CompareResponse(BaseModel):
    """手势对比响应"""
    status: str
    message: Optional[str] = None
    similarity: float  # 相似度 0-1
    suggestions: List[str] = []
    differences: List[DeviationInfo] = []
    user_vector: Optional[List[float]] = None  # 可选：返回向量用于调试

