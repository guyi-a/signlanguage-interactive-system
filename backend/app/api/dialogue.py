"""
AI对话API
"""
import logging
import uuid
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from typing import Optional
import json
import asyncio

from app.services.llm.llm_service import get_llm_service
from app.contexts.memory.memory_store import get_memory_store
from app.models.dto.dialogue_dto import ChatRequest, CreateSessionRequest
from app.models.vo.dialogue_vo import (
    ChatResponse, 
    SessionResponse, 
    ChatListResponse, 
    ChatListItem,
    ChatMessagesResponse
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/dialogue", tags=["AI对话"])


@router.post("/session", response_model=SessionResponse)
async def create_session(request: CreateSessionRequest):
    """
    创建新的对话会话
    返回chat_id，后续消息必须使用此chat_id
    """
    try:
        # 生成新的chat_id
        chat_id = f"chat_{uuid.uuid4().hex[:16]}"
        
        # 初始化空的对话历史
        memory_store = get_memory_store()
        await memory_store.save_records(chat_id, [])
        
        # 添加到chat_id列表
        await memory_store.add_chat_id(chat_id)
        
        logger.info(f"创建新会话: {chat_id}")
        
        return SessionResponse(
            status="success",
            chat_id=chat_id,
            message="会话创建成功"
        )
    except Exception as e:
        logger.error(f"创建会话失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"创建会话失败: {str(e)}")


@router.post("/invoke", response_model=ChatResponse)
async def invoke_chat(request: ChatRequest):
    """
    同步调用AI对话接口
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
        
        # 获取服务实例
        memory_store = get_memory_store()
        llm_service = get_llm_service()
        
        if not llm_service.is_available():
            return ChatResponse(
                status="error",
                message="AI服务暂不可用，请检查配置",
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
        
        # 调用LLM（异步非流式）
        ai_reply = await llm_service.ainvoke(memory_messages)
        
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
        logger.error(f"对话失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"对话失败: {str(e)}")


@router.post("/stream")
async def stream_chat(request: ChatRequest):
    """
    流式返回AI对话接口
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
        
        # 获取服务实例
        memory_store = get_memory_store()
        llm_service = get_llm_service()
        
        if not llm_service.is_available():
            async def error_response():
                chunk = {
                    "status": "error",
                    "content": "AI服务暂不可用，请检查配置"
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
                # 流式调用LLM
                async for chunk in llm_service.stream(memory_messages):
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
                logger.error(f"流式对话失败: {e}", exc_info=True)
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
        logger.error(f"流式对话失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"流式对话失败: {str(e)}")


@router.get("/chats", response_model=ChatListResponse)
async def get_chat_list():
    """
    获取所有对话列表
    返回所有chat_id及其预览信息
    """
    try:
        memory_store = get_memory_store()
        
        # 获取所有chat_id
        chat_ids = await memory_store.get_chat_list()
        
        # 获取每个chat的预览信息
        chat_items = []
        for chat_id in chat_ids:
            preview = await memory_store.get_chat_preview(chat_id)
            if preview:
                chat_items.append(ChatListItem(**preview))
        
        return ChatListResponse(
            status="success",
            chats=chat_items
        )
    except Exception as e:
        logger.error(f"获取对话列表失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取对话列表失败: {str(e)}")


@router.get("/chats/{chat_id}/messages", response_model=ChatMessagesResponse)
async def get_chat_messages(chat_id: str):
    """
    获取指定对话的所有消息
    用于切换对话时加载历史消息
    """
    try:
        memory_store = get_memory_store()
        messages = await memory_store.get_records(chat_id)
        
        return ChatMessagesResponse(
            status="success",
            chat_id=chat_id,
            messages=messages
        )
    except Exception as e:
        logger.error(f"获取对话消息失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取对话消息失败: {str(e)}")


@router.delete("/chats/{chat_id}")
async def delete_chat(chat_id: str):
    """
    删除指定对话（从列表和Redis中删除）
    """
    try:
        memory_store = get_memory_store()
        await memory_store.delete_chat_id(chat_id)
        
        return {
            "status": "success",
            "message": "对话已删除"
        }
    except Exception as e:
        logger.error(f"删除对话失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"删除对话失败: {str(e)}")

