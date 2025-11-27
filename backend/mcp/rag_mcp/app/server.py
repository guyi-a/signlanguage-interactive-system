"""
MCP 服务器
实现标准 MCP 协议（JSON-RPC 2.0），提供 RAG 工具服务
"""
import os
import sys
import json
import logging
import asyncio
from contextlib import asynccontextmanager
from typing import List, Dict, Optional, Any
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from .rag_service import get_rag_service
from .vector_store import get_vector_store

logger = logging.getLogger(__name__)


# ==================== 生命周期管理 ====================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    global rag_service, vector_store
    
    # 启动时执行
    logger.info("正在启动 RAG MCP 服务...")
    
    # 初始化服务
    rag_service = get_rag_service()
    vector_store = get_vector_store()
    
    # 检查并初始化知识库
    try:
        stats = await asyncio.to_thread(vector_store.get_document_stats)
        # 检查知识库是否为空或未完全初始化（有文档但没有块）
        if stats["document_count"] == 0 or (stats["document_count"] > 0 and stats["chunk_count"] == 0):
            if stats["document_count"] > 0 and stats["chunk_count"] == 0:
                logger.warning(f"检测到部分初始化的知识库: {stats['document_count']} 个文档但 0 个块，将重新初始化...")
            else:
                logger.info("知识库为空，开始初始化...")
            result = await vector_store.init_knowledge_base(force_reload=(stats["chunk_count"] == 0))
            # 检查初始化结果
            if result.get("status") == "error":
                logger.error(f"知识库初始化失败: {result.get('message')}")
                logger.warning("服务将继续启动，但知识库功能可能不可用")
            else:
                logger.info(f"知识库初始化完成: {result.get('message')}, {result.get('document_count')} 个文档, {result.get('chunk_count')} 个块")
        else:
            logger.info(f"知识库已存在: {stats['document_count']} 个文档, {stats['chunk_count']} 个块")
    except Exception as e:
        logger.error(f"知识库初始化检查失败: {e}", exc_info=True)
        logger.warning("服务将继续启动，但知识库功能可能不可用，将在首次调用时尝试初始化")
    
    logger.info("RAG MCP 服务启动完成")
    
    yield
    
    # 关闭时执行
    logger.info("RAG MCP 服务正在关闭...")


# 创建 FastAPI 应用
app = FastAPI(
    title="RAG MCP 服务",
    description="手语知识检索增强生成 MCP 服务（标准 MCP 协议）",
    version="1.0.0",
    lifespan=lifespan
)

# 全局服务实例
rag_service = None
vector_store = None


# ==================== JSON-RPC 2.0 数据模型 ====================

class JSONRPCRequest(BaseModel):
    """JSON-RPC 2.0 请求"""
    jsonrpc: str = Field(default="2.0", description="JSON-RPC 版本")
    method: str = Field(..., description="方法名")
    params: Optional[Dict[str, Any]] = Field(default=None, description="方法参数")
    id: Optional[Any] = Field(default=None, description="请求 ID")


class JSONRPCResponse(BaseModel):
    """JSON-RPC 2.0 响应"""
    jsonrpc: str = Field(default="2.0", description="JSON-RPC 版本")
    result: Optional[Any] = Field(default=None, description="结果")
    error: Optional[Dict[str, Any]] = Field(default=None, description="错误信息")
    id: Optional[Any] = Field(default=None, description="请求 ID")


# ==================== 工具定义 ====================

TOOLS = [
    {
        "name": "query_asl_basics",
        "description": "查询 ASL 基础知识文档，包括字母表、数字、基本手势等",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "用户查询问题"
                },
                "max_results": {
                    "type": "integer",
                    "description": "最大返回结果数",
                    "default": 3
                }
            },
            "required": ["query"]
        }
    },
    {
        "name": "query_gesture_guide",
        "description": "查询手势指南文档，包括手势动作详解、手势组合、识别技巧等",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "用户查询问题"
                },
                "max_results": {
                    "type": "integer",
                    "description": "最大返回结果数",
                    "default": 3
                }
            },
            "required": ["query"]
        }
    },
    {
        "name": "query_learning_tips",
        "description": "查询学习技巧文档，包括初学者指南、练习方法、常见错误纠正等",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "用户查询问题"
                },
                "max_results": {
                    "type": "integer",
                    "description": "最大返回结果数",
                    "default": 3
                }
            },
            "required": ["query"]
        }
    },
    {
        "name": "query_common_phrases",
        "description": "查询常用短语文档，包括问候语、常用表达、数字和时间表达等",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "用户查询问题"
                },
                "max_results": {
                    "type": "integer",
                    "description": "最大返回结果数",
                    "default": 3
                }
            },
            "required": ["query"]
        }
    },
    {
        "name": "query_grammar_rules",
        "description": "查询语法规则文档，包括语序、时态、疑问句、否定句等",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "用户查询问题"
                },
                "max_results": {
                    "type": "integer",
                    "description": "最大返回结果数",
                    "default": 3
                }
            },
            "required": ["query"]
        }
    },
    {
        "name": "query_cultural_context",
        "description": "查询文化背景文档，包括聋人文化、社区、礼仪、历史等",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "用户查询问题"
                },
                "max_results": {
                    "type": "integer",
                    "description": "最大返回结果数",
                    "default": 3
                }
            },
            "required": ["query"]
        }
    },
    {
        "name": "query_sign_language_knowledge",
        "description": "通用手语知识查询，可在所有知识文档中搜索，或指定多个文档类型",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "用户查询问题"
                },
                "document_types": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "指定搜索的文档类型，如 ['asl_basics', 'gesture_guide']，不指定则搜索所有文档"
                },
                "max_results": {
                    "type": "integer",
                    "description": "最大返回结果数",
                    "default": 5
                }
            },
            "required": ["query"]
        }
    }
]

# 文档类型映射
DOCUMENT_TYPE_MAP = {
    "query_asl_basics": "asl_basics",
    "query_gesture_guide": "gesture_guide",
    "query_learning_tips": "learning_tips",
    "query_common_phrases": "common_phrases",
    "query_grammar_rules": "grammar_rules",
    "query_cultural_context": "cultural_context"
}


# ==================== JSON-RPC 2.0 方法处理 ====================

async def handle_initialize(params: Optional[Dict[str, Any]]) -> Dict:
    """
    处理 initialize 方法
    
    Args:
        params: 初始化参数
        
    Returns:
        初始化结果
    """
    return {
        "protocolVersion": "2024-11-05",
        "capabilities": {
            "tools": {}
        },
        "serverInfo": {
            "name": "rag-mcp",
            "version": "1.0.0"
        }
    }


async def handle_tools_list(params: Optional[Dict[str, Any]]) -> Dict:
    """
    处理 tools/list 方法
    
    Args:
        params: 方法参数
        
    Returns:
        工具列表
    """
    return {
        "tools": TOOLS
    }


async def handle_tools_call(params: Optional[Dict[str, Any]]) -> Dict:
    """
    处理 tools/call 方法
    
    Args:
        params: 方法参数，包含 name 和 arguments
        
    Returns:
        工具调用结果
    """
    if not params:
        raise ValueError("params 不能为空")
    
    tool_name = params.get("name")
    arguments = params.get("arguments", {})
    
    if not tool_name:
        raise ValueError("工具名称不能为空")
    
    query = arguments.get("query", "")
    max_results = arguments.get("max_results", 3 if tool_name != "query_sign_language_knowledge" else 5)
    
    # 严格校验 query 参数
    if query is None:
        raise ValueError("query 参数不能为 None")
    
    if not isinstance(query, str):
        # 尝试转换为字符串
        try:
            query = str(query)
            logger.warning(f"query 参数类型转换：{type(arguments.get('query')).__name__} -> str")
        except Exception:
            raise ValueError(f"query 参数必须是字符串！当前类型：{type(arguments.get('query'))}")
    
    query = query.strip()
    if not query:
        raise ValueError("query 参数不能为空或仅包含空白字符")
    
    # 根据工具名称确定文档类型
    if tool_name == "query_sign_language_knowledge":
        # 通用工具：可以指定多个文档类型
        document_types = arguments.get("document_types", None)
        result = await rag_service.query(
            query_text=query,
            document_types=document_types,
            top_k=max_results
        )
    else:
        # 专用工具：查询特定文档类型
        document_type = DOCUMENT_TYPE_MAP.get(tool_name)
        if not document_type:
            raise ValueError(f"未知的工具名称: {tool_name}")
        
        result = await rag_service.query(
            query_text=query,
            document_types=[document_type],
            top_k=max_results
        )
    
    return {
        "content": [
            {
                "type": "text",
                "text": result.get("answer", "")
            }
        ],
        "isError": False,
        "metadata": {
            "sources": result.get("sources", [])
        }
    }


# ==================== JSON-RPC 2.0 路由处理 ====================

async def handle_jsonrpc_request(request: JSONRPCRequest) -> JSONRPCResponse:
    """
    处理 JSON-RPC 2.0 请求
    
    Args:
        request: JSON-RPC 请求
        
    Returns:
        JSON-RPC 响应
    """
    method = request.method
    params = request.params or {}
    request_id = request.id
    
    try:
        # 路由到对应的处理方法
        if method == "initialize":
            result = await handle_initialize(params)
        elif method == "tools/list":
            result = await handle_tools_list(params)
        elif method == "tools/call":
            result = await handle_tools_call(params)
        else:
            raise ValueError(f"未知的方法: {method}")
        
        return JSONRPCResponse(
            result=result,
            id=request_id
        )
    except ValueError as e:
        return JSONRPCResponse(
            error={
                "code": -32602,
                "message": "Invalid params",
                "data": str(e)
            },
            id=request_id
        )
    except Exception as e:
        logger.error(f"处理请求失败: {method}, {e}", exc_info=True)
        return JSONRPCResponse(
            error={
                "code": -32603,
                "message": "Internal error",
                "data": str(e)
            },
            id=request_id
        )


# ==================== API 路由 ====================

@app.post("/")
async def jsonrpc_endpoint(request: Request):
    """
    JSON-RPC 2.0 端点（标准 MCP 协议）
    
    支持标准的 JSON-RPC 2.0 请求格式
    """
    try:
        body = await request.json()
        
        # 支持单个请求或批量请求
        if isinstance(body, list):
            # 批量请求
            responses = []
            for req_data in body:
                req = JSONRPCRequest(**req_data)
                response = await handle_jsonrpc_request(req)
                responses.append(response.model_dump(exclude_none=True))
            return responses
        else:
            # 单个请求
            req = JSONRPCRequest(**body)
            response = await handle_jsonrpc_request(req)
            return response.model_dump(exclude_none=True)
    except Exception as e:
        logger.error(f"处理 JSON-RPC 请求失败: {e}", exc_info=True)
        return JSONRPCResponse(
            error={
                "code": -32700,
                "message": "Parse error",
                "data": str(e)
            },
            id=None
        ).model_dump(exclude_none=True)


@app.get("/health")
async def health_check():
    """健康检查（非标准，用于监控）"""
    return {
        "status": "ok",
        "service": "rag-mcp",
        "version": "1.0.0"
    }


@app.get("/stats")
async def get_stats():
    """
    获取知识库统计信息（非标准，用于管理）
    
    Returns:
        统计信息
    """
    try:
        stats = vector_store.get_document_stats()
        return stats
    except Exception as e:
        logger.error(f"获取统计信息失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取统计信息失败: {str(e)}")


@app.post("/init")
async def init_knowledge_base(force_reload: bool = False):
    """
    初始化知识库（非标准，用于管理）
    
    Args:
        force_reload: 是否强制重新加载
        
    Returns:
        初始化结果
    """
    try:
        result = await vector_store.init_knowledge_base(force_reload=force_reload)
        return result
    except Exception as e:
        logger.error(f"初始化知识库失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"初始化知识库失败: {str(e)}")


# ==================== 全局服务实例 ====================

# 在 lifespan 中初始化，这里声明为全局变量
rag_service = None
vector_store = None


# ==================== 主程序入口 ====================

if __name__ == "__main__":
    import uvicorn
    
    port = int(os.getenv("MCP_PORT", "8001"))
    host = os.getenv("MCP_HOST", "0.0.0.0")
    
    uvicorn.run(
        "app.server:app",
        host=host,
        port=port,
        reload=False
    )
