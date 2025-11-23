"""
FastAPI应用入口文件 - 最小启动版本
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path

# 创建FastAPI应用实例
app = FastAPI(
    title="智能手语学习系统API",
    description="手语学习、实时翻译、AI对话功能API",
    version="1.0.0"
)

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 开发环境，生产环境需限制具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载静态文件（前端页面）
static_dir = Path(__file__).parent.parent / "static"
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")


@app.get("/")
async def root():
    """根路径 - 重定向到前端首页"""
    from fastapi.responses import FileResponse
    static_dir = Path(__file__).parent.parent / "static"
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


@app.get("/health")
async def health_check():
    """健康检查接口"""
    return {"status": "ok", "service": "手语学习系统"}


# TODO: 后续添加路由
# from app.api import gesture, translation, dialogue, learning
# app.include_router(gesture.router)
# app.include_router(translation.router)
# app.include_router(dialogue.router)
# app.include_router(learning.router)

