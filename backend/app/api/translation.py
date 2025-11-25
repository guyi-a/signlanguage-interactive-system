"""
翻译相关API - 手势识别和序列翻译
"""
from fastapi import APIRouter, HTTPException
from app.utils.mediapipe_utils import detect_and_extract_vector
from app.models.dto import TranslationImageRequest, SequenceRequest
from app.models.vo import RecognitionResponse, TranslationResponse

router = APIRouter(prefix="/api/translation", tags=["翻译"])


@router.post("/recognize", response_model=RecognitionResponse)
async def recognize_gesture(request: TranslationImageRequest):
    """
    手势识别接口
    接收图像，内部完成MediaPipe检测和识别
    """
    try:
        # 检测手部并提取63维向量
        vector = detect_and_extract_vector(request.image_data)
        
        if vector is None:
            return RecognitionResponse(
                status="error",
                message="未检测到手部",
                recognized_text=None,
                confidence=0.0
            )
        
        # TODO: 使用vector进行实际的手势识别逻辑
        # 这里可以调用识别模型或服务
        
        return RecognitionResponse(
            status="success",
            recognized_text="[模拟] 识别结果",
            confidence=0.85,
            sign_name="hello",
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
        
        # TODO: 使用valid_vectors序列进行实际的翻译逻辑（ML模型）
        
        return TranslationResponse(
            status="success",
            translated_text="[模拟] 你好，世界",
            confidence=0.90,
            gesture_count=len(valid_vectors),
            frame_count=len(vectors)
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"翻译失败: {str(e)}")

