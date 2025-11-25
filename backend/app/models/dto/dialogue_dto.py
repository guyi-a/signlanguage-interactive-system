"""
对话相关 DTO
"""
from pydantic import BaseModel
from typing import List


class DialogueRequest(BaseModel):
    """对话请求模型"""
    landmarks_vector: List[float]  # 63维关键点向量（直接从MediaPipe结果提取）
    user_id: str = "default"

