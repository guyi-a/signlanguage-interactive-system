"""
翻译相关API - 手势识别和序列翻译
"""
from fastapi import APIRouter, HTTPException
from app.models.dto import VectorRequest, SequenceRequest
from app.models.vo import RecognitionResponse, TranslationResponse
from app.services.recognition.gesture_classifier import get_classifier
from app.services.recognition.text_generator import get_text_generator
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/translation", tags=["翻译"])


@router.post("/recognize", response_model=RecognitionResponse)
async def recognize_gesture(request: VectorRequest):
    """
    手势识别接口（单帧）
    接收63维关键点向量，直接进行识别（不再需要处理图像）
    """
    try:
        vector = request.landmarks_vector
        
        # 验证向量格式（应该是63维）
        if not vector or len(vector) != 63:
            return RecognitionResponse(
                status="error",
                message=f"向量格式错误，应为63维，实际{len(vector) if vector else 0}维",
                recognized_text=None,
                confidence=0.0
            )
        
        # 使用机器学习模型进行手势识别
        classifier = get_classifier()
        
        if not classifier.is_loaded():
            logger.warning("模型未加载，返回模拟结果")
            return RecognitionResponse(
                status="success",
                recognized_text="[模拟] 识别结果（模型未加载）",
                confidence=0.85,
                sign_name="hello",
                landmarks_vector=vector
            )
        
        # 预测手势
        result = classifier.predict(vector, confidence_threshold=0.7)
        
        if result is None:
            return RecognitionResponse(
                status="error",
                message="手势识别置信度不足",
                recognized_text=None,
                confidence=0.0
            )
        
        # 使用文本生成器进行映射（统一使用text_generator的映射）
        text_generator = get_text_generator()
        gesture_name = result["gesture_name"]
        recognized_text = text_generator.gesture_to_text.get(gesture_name, gesture_name)
        
        return RecognitionResponse(
            status="success",
            recognized_text=recognized_text,
            confidence=result["confidence"],
            sign_name=gesture_name,
            landmarks_vector=vector  # 可选：返回向量用于调试
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"识别失败: {str(e)}")


@router.post("/translate", response_model=TranslationResponse)
async def translate_sequence(request: SequenceRequest):
    """
    手势序列翻译接口
    接收关键点向量序列，直接进行翻译（不再需要处理图像）
    """
    try:
        vectors = request.vectors_sequence
        
        if not vectors or len(vectors) == 0:
            return TranslationResponse(
                status="error",
                message="未检测到有效手势",
                translated_text=None,
                confidence=0.0
            )
        
        # 验证向量格式（每个向量应该是63维）
        valid_vectors = []
        for vector in vectors:
            if vector and len(vector) == 63:
                valid_vectors.append(vector)
        
        if not valid_vectors:
            return TranslationResponse(
                status="error",
                message="向量格式错误",
                translated_text=None,
                confidence=0.0
            )
        
        # 使用机器学习模型进行手势序列识别
        classifier = get_classifier()
        text_generator = get_text_generator()
        
        if not classifier.is_loaded():
            logger.warning("模型未加载，返回模拟结果")
            return TranslationResponse(
                status="success",
                translated_text="[模拟] 你好，世界（模型未加载）",
                confidence=0.90,
                gesture_count=len(valid_vectors),
                frame_count=len(vectors)
            )
        
        # 批量预测手势序列
        classified_gestures = classifier.predict_batch(valid_vectors, confidence_threshold=0.7)
        
        if not classified_gestures:
            return TranslationResponse(
                status="error",
                message="未识别到有效手势",
                translated_text=None,
                confidence=0.0,
                gesture_count=0,
                frame_count=len(vectors)
            )
        
        # 生成文本
        translated_text = text_generator.generate_text(classified_gestures)
        
        # 计算平均置信度
        valid_confidences = [
            g["confidence"] 
            for g in classified_gestures 
            if g["gesture_name"] != "[未知手势]"
        ]
        avg_confidence = sum(valid_confidences) / len(valid_confidences) if valid_confidences else 0.0
        
        return TranslationResponse(
            status="success",
            translated_text=translated_text,
            confidence=avg_confidence,
            gesture_count=len([g for g in classified_gestures if g["gesture_name"] != "[未知手势]"]),
            frame_count=len(vectors)
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"翻译失败: {str(e)}")

