"""
学习模式API - 标准手势模板和手势对比
"""
from fastapi import APIRouter, HTTPException
from app.models.dto import CompareRequest
from app.models.vo import TemplateResponse, CompareResponse

router = APIRouter(prefix="/api/learning", tags=["学习"])


@router.get("/template/{gesture_name}", response_model=TemplateResponse)
async def get_standard_gesture(gesture_name: str):
    """
    获取标准手势模板
    """
    # TODO: 从数据库或文件加载标准手势模板
    return TemplateResponse(
        status="success",
        gesture_name=gesture_name,
        description=f"这是{gesture_name}的标准手势，请按照标准动作进行学习。",
        landmarks=None,  # TODO: 返回标准关键点（63维向量）
        video_url=None  # TODO: 返回标准视频URL
    )


@router.post("/compare", response_model=CompareResponse)
async def compare_gesture(request: CompareRequest):
    """
    对比用户手势与标准手势
    接收63维关键点向量，直接进行对比（不再需要处理图像）
    """
    try:
        user_vector = request.landmarks_vector
        
        # 验证向量格式（应该是63维）
        if not user_vector or len(user_vector) != 63:
            return CompareResponse(
                status="error",
                message=f"向量格式错误，应为63维，实际{len(user_vector) if user_vector else 0}维",
                similarity=0.0,
                suggestions=["请确保手部关键点数据完整"],
                differences=[]
            )
        
        # TODO: 从数据库或文件加载标准手势模板（63维向量）
        # standard_vector = load_standard_gesture(request.gesture_name)
        standard_vector = None  # 占位符
        
        if standard_vector is None:
            # 如果标准手势不存在，返回提示
            return CompareResponse(
                status="error",
                message=f"标准手势 '{request.gesture_name}' 不存在",
                similarity=0.0,
                suggestions=[],
                differences=[]
            )
        
        # TODO: 实现实际的手势对比逻辑
        # similarity = calculate_similarity(user_vector, standard_vector)
        # differences = calculate_differences(user_vector, standard_vector)
        
        # 模拟对比结果
        from app.models.vo.learning_vo import DeviationInfo
        
        similarity = 0.75
        suggestions = [
            "建议：手指稍微张开一些",
            "建议：手腕角度需要调整"
        ]
        differences = [
            DeviationInfo(
                point_index=8,
                deviation=0.15,
                description="食指指尖位置偏差较大"
            )
        ]
        
        return CompareResponse(
            status="success",
            similarity=similarity,  # 相似度 0-1
            suggestions=suggestions,
            differences=differences,
            user_vector=user_vector  # 可选：返回向量用于调试
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"对比失败: {str(e)}")

