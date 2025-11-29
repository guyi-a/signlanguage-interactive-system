"""
系统相关API - 根路径、健康检查等
"""
from fastapi import APIRouter
from fastapi.responses import FileResponse
from pathlib import Path

router = APIRouter(tags=["系统"])


@router.get("/")
async def root():
    """根路径 - 重定向到前端首页"""
    static_dir = Path(__file__).parent.parent.parent / "static"
    index_file = static_dir / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    return {
        "message": "智能手语学习系统API",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
        "frontend": "/static/index.html"
    }


@router.get("/health")
async def health_check():
    """健康检查接口"""
    return {"status": "ok", "service": "手语学习系统"}


@router.get("/api/system/mcp/status")
async def mcp_status():
    """检查 MCP 服务状态和工具列表"""
    import os
    from app.services.llm.mcp_tools import get_mcp_manager
    
    mcp_enabled = os.getenv("MCP_ENABLED", "true").lower() == "true"
    mcp_base_url = os.getenv("MCP_BASE_URLS", os.getenv("MCP_BASE_URL", "http://signlanguage-rag-mcp:8001"))
    
    status = {
        "mcp_enabled": mcp_enabled,
        "mcp_base_url": mcp_base_url,
        "tools_count": 0,
        "tools": [],
        "error": None
    }
    
    if not mcp_enabled:
        status["error"] = "MCP 服务已禁用"
        return status
    
    try:
        manager = get_mcp_manager()
        if manager._initialized:
            tools = manager.get_all_tools()
            status["tools_count"] = len(tools)
            status["tools"] = [
                {
                    "name": tool.name,
                    "description": tool.description[:100] + "..." if len(tool.description) > 100 else tool.description
                }
                for tool in tools
            ]
        else:
            status["error"] = "MCP 管理器尚未初始化"
    except Exception as e:
        status["error"] = str(e)
    
    return status
