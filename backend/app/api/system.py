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

