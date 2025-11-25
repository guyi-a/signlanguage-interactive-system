"""
检测相关 VO
"""
from pydantic import BaseModel
from typing import List, Dict, Any, Optional


class HandLandmark(BaseModel):
    """手部关键点"""
    x: float
    y: float
    z: float


class HandInfo(BaseModel):
    """手部信息"""
    label: str  # Left 或 Right
    score: float


class DetectionResponse(BaseModel):
    """检测响应"""
    status: str
    multiHandLandmarks: List[List[HandLandmark]] = []
    multiHandedness: List[HandInfo] = []


class HealthResponse(BaseModel):
    """健康检查响应"""
    status: str
    service: str
    version: str

