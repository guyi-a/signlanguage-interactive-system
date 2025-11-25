"""
学习相关 DTO
"""
from pydantic import BaseModel


class CompareRequest(BaseModel):
    """手势对比请求模型"""
    image_data: str  # base64编码的图像数据（不含前缀）
    gesture_name: str  # 标准手势名称

