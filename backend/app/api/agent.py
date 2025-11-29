"""
Agent对话API
使用Agent模式调用
"""
import logging
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
import json

from app.services.llm.agent_service import get_agent_service
from app.contexts.memory.memory_store import get_memory_store
from app.models.dto.dialogue_dto import ChatRequest
from app.models.vo.dialogue_vo import ChatResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/agent", tags=["Agent对话"])


@router.post("/invoke", response_model=ChatResponse)
async def invoke_chat(request: ChatRequest):
    """
    同步调用Agent对话接口
    接收用户消息，返回完整AI回复
    """
    try:
        message = request.message.strip()
        if not message:
            return ChatResponse(
                status="error",
                message="消息不能为空",
                ai_reply=None
            )
        
        # 获取服务实例（会自动加载 MCP 工具）
        memory_store = get_memory_store()
        agent_service = await get_agent_service()
        
        if not agent_service.is_available():
            return ChatResponse(
                status="error",
                message="Agent服务暂不可用，请检查配置",
                ai_reply=None
            )
        
        # 验证chat_id（必须提供）
        if not request.chat_id:
            return ChatResponse(
                status="error",
                message="chat_id不能为空，请先创建会话",
                ai_reply=None
            )
        
        chat_id = request.chat_id
        memory_messages = await memory_store.get_records(chat_id)
        
        # 添加用户消息
        memory_messages.append({
            "role": "user",
            "content": message
        })
        
        # 调用Agent（异步非流式）
        ai_reply = await agent_service.ainvoke(memory_messages)
        
        # 添加AI回复
        memory_messages.append({
            "role": "assistant",
            "content": ai_reply
        })
        
        # 保存更新后的消息
        await memory_store.save_records(chat_id, memory_messages)
        
        return ChatResponse(
            status="success",
            ai_reply=ai_reply,
            chat_id=chat_id
        )
    except Exception as e:
        logger.error(f"Agent对话失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Agent对话失败: {str(e)}")


@router.post("/stream")
async def stream_chat(request: ChatRequest):
    """
    流式返回Agent对话接口
    接收用户消息，流式返回AI回复
    """
    try:
        message = request.message.strip()
        if not message:
            async def error_response():
                chunk = {
                    "status": "error",
                    "content": "消息不能为空"
                }
                yield f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n"
            
            return StreamingResponse(
                error_response(),
                media_type="text/event-stream"
            )
        
        # 获取服务实例（会自动加载 MCP 工具）
        memory_store = get_memory_store()
        agent_service = await get_agent_service()
        
        if not agent_service.is_available():
            async def error_response():
                chunk = {
                    "status": "error",
                    "content": "Agent服务暂不可用，请检查配置"
                }
                yield f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n"
            
            return StreamingResponse(
                error_response(),
                media_type="text/event-stream"
            )
        
        # 验证chat_id（必须提供）
        if not request.chat_id:
            async def error_response():
                chunk = {
                    "status": "error",
                    "content": "chat_id不能为空，请先创建会话"
                }
                yield f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n"
            
            return StreamingResponse(
                error_response(),
                media_type="text/event-stream"
            )
        
        chat_id = request.chat_id
        memory_messages = await memory_store.get_records(chat_id)
        
        # 添加用户消息
        memory_messages.append({
            "role": "user",
            "content": message
        })
        
        async def generate_response():
            """生成流式响应"""
            full_reply = ""
            
            try:
                # 流式调用Agent
                async for chunk in agent_service.stream(memory_messages):
                    full_reply += chunk
                    
                    # 发送流式数据块
                    data_chunk = {
                        "status": "streaming",
                        "content": chunk
                    }
                    yield f"data: {json.dumps(data_chunk, ensure_ascii=False)}\n\n"
                
                # 添加AI回复到历史
                memory_messages.append({
                    "role": "assistant",
                    "content": full_reply
                })
                
                # 保存更新后的消息（用户消息 + AI回复一起保存）
                await memory_store.save_records(chat_id, memory_messages)
                
                # 发送结束标记（包含chat_id）
                end_chunk = {
                    "status": "done",
                    "content": "",
                    "chat_id": chat_id
                }
                yield f"data: {json.dumps(end_chunk, ensure_ascii=False)}\n\n"
            except Exception as e:
                logger.error(f"流式Agent对话失败: {e}", exc_info=True)
                error_chunk = {
                    "status": "error",
                    "content": f"对话过程中出现错误：{str(e)}"
                }
                yield f"data: {json.dumps(error_chunk, ensure_ascii=False)}\n\n"
        
        return StreamingResponse(
            generate_response(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no"
            }
        )
    except Exception as e:
        logger.error(f"流式Agent对话失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"流式Agent对话失败: {str(e)}")



