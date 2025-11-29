"""
FastAPI应用入口文件
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from app.api import system, detection, translation, dialogue, agent, session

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


# 系统路由（根路径、健康检查等）
app.include_router(system.router)

# 业务路由
app.include_router(detection.router)
app.include_router(translation.router)
app.include_router(session.router)
app.include_router(dialogue.router)
app.include_router(agent.router)

