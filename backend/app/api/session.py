"""
会话管理API
统一管理对话会话的创建、查询、删除等操作
"""
import logging
import uuid
from fastapi import APIRouter, HTTPException
from typing import Optional

from app.contexts.memory.memory_store import get_memory_store
from app.models.dto.dialogue_dto import CreateSessionRequest
from app.models.vo.dialogue_vo import (
    SessionResponse, 
    ChatListResponse, 
    ChatListItem,
    ChatMessagesResponse
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/session", tags=["会话管理"])


@router.post("/create", response_model=SessionResponse)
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

