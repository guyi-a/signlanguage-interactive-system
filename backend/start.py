"""
本地开发启动脚本
"""
import sys
import uvicorn
from pathlib import Path

# 添加 backend 目录到 Python 路径
backend_dir = Path(__file__).parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.core.config import settings, json_config

if __name__ == "__main__":
    # 从配置文件读取启动参数（支持嵌套结构）
    server_config = json_config.get("server", {})
    host = server_config.get("host", "0.0.0.0")
    port = server_config.get("port", 8000)
    reload = server_config.get("reload", settings.DEBUG)  # 开发模式默认开启热重载
    
    print(f"""
    ╔═══════════════════════════════════════════════════════════╗
    ║        智能手语学习系统 API 服务启动中...                  ║
    ╠═══════════════════════════════════════════════════════════╣
    ║  服务地址: http://{host}:{port}                            ║
    ║  API文档:  http://{host}:{port}/docs                       ║
    ║  前端页面: http://{host}:{port}/                           ║
    ║  热重载:   {'开启' if reload else '关闭'}                                    ║
    ╚═══════════════════════════════════════════════════════════╝
    """)
    
    uvicorn.run(
        "app.main:app",
        host=host,
        port=port,
        reload=reload,
        log_level="info" if settings.DEBUG else "warning"
    )

