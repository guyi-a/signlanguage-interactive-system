# 智能手语学习与交互系统

## 项目简介

智能手语学习与交互系统是一个面向手语初学者的智能辅助工具，通过MediaPipe实时手势识别、LangChain语义理解和LangGraph工作流，实现手语学习、实时翻译和AI对话三大核心功能。

## 核心功能

1. **🎓 手语手势学习** - 实时识别与矫正，学习标准手语动作
2. **🔄 实时翻译** - 手语与文字/语音双向转换，辅助沟通
3. **💬 手语与AI对话** - 通过手语与AI进行自然对话，提供场景化练习

## 技术栈

### 前端
- HTML5 + CSS3 + JavaScript (ES6+)
- WebRTC (getUserMedia API) - 摄像头调用
- Canvas API - 图形绘制
- MediaPipe Hands (CDN) - 手势识别

### 后端
- FastAPI (Python 3.8+)
- LangChain + LangGraph
- MySQL 8.0+ - 主数据库
- Redis - 缓存和对话记忆
- Chroma - 向量库
- 千问大模型 (通义千问 API) - LLM

### 基础设施
- Docker + Docker Compose - 容器化部署

## 项目结构

```
signlanguage-interactive-system/
├── backend/                 # 后端代码
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py          # FastAPI入口（包含静态文件服务）
│   │   ├── core/            # 核心模块
│   │   │   └── config.py    # 配置文件
│   │   ├── database.py      # 数据库连接
│   │   ├── models/          # 数据模型
│   │   ├── api/             # API路由
│   │   ├── services/        # 业务逻辑
│   │   └── utils/           # 工具函数
│   ├── static/              # 前端静态文件（HTML/CSS/JS）
│   │   ├── index.html       # 首页
│   │   ├── learning.html    # 学习中心
│   │   ├── translation.html # 实时翻译
│   │   ├── dialogue.html   # AI对话
│   │   ├── css/
│   │   │   └── style.css    # 样式文件
│   │   ├── js/
│   │   │   ├── main.js      # 主逻辑
│   │   │   ├── mediapipe.js # MediaPipe封装
│   │   │   ├── camera.js   # 摄像头管理
│   │   │   └── canvas.js    # Canvas绘制
│   │   └── assets/          # 静态资源
│   ├── config/              # 配置文件目录（JSON格式）
│   │   ├── app.json         # 应用配置
│   │   ├── mediapipe.json   # MediaPipe配置
│   │   ├── gesture.json     # 手势识别配置
│   │   ├── vector_db.json   # 向量库配置
│   │   └── scenarios.json   # 场景配置
│   ├── env.example          # 环境变量示例文件
│   └── Dockerfile
├── docker/                  # Docker配置
│   ├── docker-compose.yml
│   ├── mysql/
│   │   └── init.sql         # 数据库初始化
│   └── redis/
│       └── redis.conf
├── .gitignore
├── README.md
├── 开发计划.md
└── 工程计划.md
```

## 环境要求

- Docker & Docker Compose
- Python 3.10+ (本地开发)
- 现代浏览器（支持WebRTC和Canvas）

## 快速开始

### 1. 克隆项目

```bash
git clone <repository-url>
cd signlanguage-interactive-system
```

### 2. 配置环境变量

复制环境变量示例文件并填写配置：

```bash
cd backend
cp .env.example .env
```

然后编辑 `.env` 文件，填写实际的配置值（特别是 `QIANWEN_API_KEY`）。

### 3. 启动服务

```bash
cd docker
docker-compose up -d
```

### 4. 访问应用

- **前端页面**: http://localhost:8000/ （首页）
- **API文档**: http://localhost:8000/docs
- **健康检查**: http://localhost:8000/health

## 开发指南

### 后端开发（最小启动）

```bash

# 创建虚拟环境（可选）
python -m venv venv

# 激活虚拟环境
.\venv\Scripts\Activate.ps1

# 从根目录下载依赖
pip install -r requirements.txt

# 进入backend
cd backend

# 运行开发服务器
python start.py
# 或
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

访问以下地址：
- **前端页面**: http://localhost:8000/ （首页）
- **API文档**: http://localhost:8000/docs
- **健康检查**: http://localhost:8000/health

> 注意：前端文件已集成在后端，通过FastAPI静态文件服务提供，无需单独启动前端服务器。

### 数据库操作

```bash
# 进入MySQL容器
docker exec -it signlang_mysql mysql -uroot -proot123 signlanguage_db

# 查看表结构
SHOW TABLES;
```

## API文档

启动后端服务后，访问 http://localhost:8000/docs 查看Swagger API文档。



