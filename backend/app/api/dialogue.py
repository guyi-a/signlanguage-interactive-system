"""
AI对话API - 手势识别和AI对话
"""
from fastapi import APIRouter, HTTPException
from app.models.dto import DialogueRequest
from app.models.vo import DialogueResponse

router = APIRouter(prefix="/api/dialogue", tags=["AI对话"])


@router.post("/chat", response_model=DialogueResponse)
async def dialogue_with_ai(request: DialogueRequest):
    """
    AI对话接口
    接收关键点向量，直接进行识别和AI对话（不再需要处理图像）
    """
    try:
        vector = request.landmarks_vector
        
        # 验证向量格式（应该是63维）
        if not vector or len(vector) != 63:
            return DialogueResponse(
                status="error",
                message="向量格式错误，应为63维",
                recognized_text=None,
                ai_reply="请做出手势后再进行对话",
                confidence=0.0,
                user_id=request.user_id
            )
        
        # TODO: 使用vector进行手势识别
        recognized_text = "[模拟] 你好"
        
        # TODO: 实现实际的AI对话逻辑（Langgraph + RAG）
        ai_reply = "[模拟] 你好！很高兴与你对话。"
        
        return DialogueResponse(
            status="success",
            recognized_text=recognized_text,
            ai_reply=ai_reply,
            confidence=0.88,
            user_id=request.user_id
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"对话失败: {str(e)}")

