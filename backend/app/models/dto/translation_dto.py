"""
翻译相关 DTO
"""
from pydantic import BaseModel
from typing import List


class ImageRequest(BaseModel):
    """图像请求模型"""
    image_data: str  # base64编码的图像数据（不含前缀）
    format: str = "jpeg"  # 图像格式：jpeg, png


class SequenceRequest(BaseModel):
    """手势序列请求模型"""
    vectors_sequence: List[List[float]]  # 连续多帧的63维关键点向量序列

