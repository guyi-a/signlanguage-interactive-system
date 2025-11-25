"""
手部检测API - 用于实时绘制手部关键点
"""
from fastapi import APIRouter, HTTPException
from app.utils.mediapipe_utils import detect_hands_from_image, decode_image_from_base64
from app.models.dto import DetectionImageRequest
from app.models.vo import DetectionResponse, HealthResponse

router = APIRouter(prefix="/api/detection", tags=["手部检测"])


@router.post("/detect", response_model=DetectionResponse)
async def detect_hands(request: DetectionImageRequest):
    """
    检测手部关键点
    接收base64编码的图像，返回手部关键点数据
    用于前端实时绘制手部骨架
    """
    try:
        # 使用共享工具函数解码图像
        image = decode_image_from_base64(request.image_data)
        
        # 使用共享工具函数检测手部
        results = detect_hands_from_image(image)
        
        # 转换为响应模型
        from app.models.vo.detection_vo import HandLandmark, HandInfo
        
        # 转换关键点
        hand_landmarks = []
        for landmarks in results.get("multiHandLandmarks", []):
            hand_landmarks.append([
                HandLandmark(x=lm["x"], y=lm["y"], z=lm["z"]) 
                for lm in landmarks
            ])
        
        # 转换手部信息
        hand_info = [
            HandInfo(label=hand["label"], score=hand["score"])
            for hand in results.get("multiHandedness", [])
        ]
        
        return DetectionResponse(
            status="success",
            multiHandLandmarks=hand_landmarks,
            multiHandedness=hand_info
        )
        
    except ValueError as e:
        # 图像解码失败等错误
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"处理失败: {str(e)}")


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """检测服务健康检查"""
    return HealthResponse(
        status="ok",
        service="手部检测",
        version="Python MediaPipe"
    )

