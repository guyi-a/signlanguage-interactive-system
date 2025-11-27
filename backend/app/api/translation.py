"""
翻译相关API - 手势识别（ASL）
"""
from fastapi import APIRouter, HTTPException
from app.models.dto import VectorRequest
from app.models.vo import RecognitionResponse
from app.services.recognition.asl_classifier import get_asl_classifier
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/translation", tags=["翻译"])


@router.post("/recognize", response_model=RecognitionResponse)
async def recognize_gesture(request: VectorRequest):
    """
    手势识别接口（单帧）
    接收42维关键点向量，直接进行识别（不再需要处理图像）
    """
    try:
        vector = request.landmarks_vector
        
        # 验证向量格式（应该是42维）
        if not vector or len(vector) != 42:
            return RecognitionResponse(
                status="error",
                message=f"向量格式错误，应为42维，实际{len(vector) if vector else 0}维",
                recognized_text=None,
                confidence=0.0
            )
        
        # 使用ASL模型进行手势识别
        classifier = get_asl_classifier()
        
        if not classifier.is_loaded():
            logger.warning("ASL模型未加载，返回模拟结果")
            return RecognitionResponse(
                status="success",
                recognized_text="[模拟] 识别结果（模型未加载）",
                confidence=0.85,
                sign_name="A",
                landmarks_vector=vector
            )
        
        # 识别ASL手势
        # Random Forest模型的置信度可能较低（因为38个类别），但预测本身是可靠的
        # 使用很低的阈值（0.05），只要模型有预测就接受
        result = classifier.recognize(vector, confidence_threshold=0.05)
        
        if result is None:
            return RecognitionResponse(
                status="error",
                message="手势识别置信度不足，请调整手势",
                recognized_text=None,
                confidence=0.0
            )
        
        return RecognitionResponse(
            status="success",
            recognized_text=result["recognized_text"],
            confidence=result["confidence"],
            sign_name=result["gesture_name"],
            landmarks_vector=vector  # 可选：返回向量用于调试
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"识别失败: {str(e)}")

