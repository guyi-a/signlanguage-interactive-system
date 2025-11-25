"""
检测相关 DTO
"""
from pydantic import BaseModel


class ImageRequest(BaseModel):
    """图像请求模型"""
    image_data: str  # base64编码的图像数据（不含前缀）
    format: str = "jpeg"  # 图像格式：jpeg, png

