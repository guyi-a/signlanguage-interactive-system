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
- Canvas API - 图形绘制（支持多手显示）
- MediaPipe Hands (后端处理) - 手部关键点检测
- Fetch API - HTTP请求
- 节流控制与预测性绘制 - 性能优化

### 后端
- **FastAPI** (Python 3.10+) - Web框架
- **MediaPipe** - 手部关键点检测（后端处理）
- **Pydantic** - 数据验证和模型定义（DTO/VO）
- **NumPy** - 数值计算、向量运算
- **LangChain + LangGraph** - AI工作流（规划中）
- **MySQL 8.0+** - 主数据库（规划中）
- **Redis** - 缓存和对话记忆（规划中）
- **Chroma** - 向量库（规划中）
- **通义千问 API** - LLM（规划中）

### 架构设计
- **API设计**：按业务场景划分（detection, translation, dialogue, learning, system）
- **数据模型**：DTO（请求）/ VO（响应）/ Entity（数据库）三层模型
- **数据传输优化**：关键点向量（63维）替代图像传输，降低延迟
- **性能优化**：前端节流控制、预测性绘制、后端统一MediaPipe处理

### 基础设施
- Docker + Docker Compose - 容器化部署（规划中）

## 项目结构

```
signlanguage-interactive-system/
├── backend/                 # 后端代码
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py          # FastAPI应用入口
│   │   ├── core/            # 核心模块
│   │   │   └── config.py    # 配置管理（统一JSON配置）
│   │   ├── api/             # API路由（按业务场景划分）
│   │   │   ├── system.py    # 系统接口（健康检查、根路径）
│   │   │   ├── detection.py # 手部检测接口
│   │   │   ├── translation.py # 翻译接口（识别+序列翻译）
│   │   │   ├── dialogue.py  # AI对话接口
│   │   │   └── learning.py  # 学习模式接口
│   │   ├── models/          # 数据模型
│   │   │   ├── dto/         # 数据传输对象（请求模型）
│   │   │   ├── vo/          # 值对象（响应模型）
│   │   │   └── entity/      # 实体模型（数据库模型，待实现）
│   │   ├── utils/           # 工具函数
│   │   │   └── mediapipe_utils.py # MediaPipe工具（检测、向量提取）
│   │   └── services/        # 业务逻辑（待实现）
│   ├── static/              # 前端静态文件（HTML/CSS/JS）
│   │   ├── index.html       # 首页
│   │   ├── learning.html    # 学习中心
│   │   ├── translation.html # 实时翻译
│   │   ├── dialogue.html    # AI对话
│   │   ├── css/
│   │   │   └── style.css    # 样式文件
│   │   └── js/
│   │       ├── main.js      # 主逻辑（页面初始化、事件处理）
│   │       ├── mediapipe.js # MediaPipe封装（后端检测、节流控制）
│   │       ├── camera.js    # 摄像头管理
│   │       ├── canvas.js    # Canvas绘制（支持多手显示）
│   │       ├── api_client.js # API客户端封装
│   │       └── feedback.js  # 反馈服务（文字、语音）
│   ├── config/              # 配置文件目录（JSON格式）
│   │   └── app.json         # 统一应用配置（MediaPipe、服务器等）
│   ├── start.py             # 项目启动脚本
│   ├── demo/                # 演示和测试脚本
│   └── requirements.txt     # Python依赖
├── docker/                  # Docker配置（待实现）
│   ├── docker-compose.yml
│   ├── mysql/
│   │   └── init.sql         # 数据库初始化
│   └── redis/
│       └── redis.conf
├── .gitignore
├── README.md
├── 项目开发计划.md          # 详细开发计划
├── 手语识别训练方案.md      # 模型训练指南
└── AI对话+RAG实现方案.md    # AI对话和RAG实现指南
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

### 后端开发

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

### API接口概览

#### 系统接口 (`/api/system`)
- `GET /` - 根路径（首页）
- `GET /health` - 健康检查

#### 检测接口 (`/api/detection`)
- `POST /api/detection/detect` - 手部检测（返回关键点）

#### 翻译接口 (`/api/translation`)
- `POST /api/translation/recognize` - 手势识别（单帧）
- `POST /api/translation/translate` - 手势序列翻译（接收向量序列）

#### 对话接口 (`/api/dialogue`)
- `POST /api/dialogue/chat` - AI对话（接收关键点向量）

#### 学习接口 (`/api/learning`)
- `GET /api/learning/template/{gesture_name}` - 获取标准手势模板
- `POST /api/learning/compare` - 对比用户手势与标准手势

### 数据格式

**关键点向量**：63维浮点数数组（21个关键点 × 3坐标）

**请求示例**（翻译序列）：
```json
{
  "vectors_sequence": [
    [0.1, 0.2, ..., 0.63],  // 第一帧的63维向量
    [0.2, 0.3, ..., 0.64]   // 第二帧的63维向量
  ]
}
```

## 最近更新

### v1.0.0 (2024-11-24)
- ✅ 重构API架构，按业务场景划分接口
- ✅ 统一数据传输：改为发送关键点向量，降低延迟
- ✅ 优化前端性能：实现节流控制和预测性绘制
- ✅ 修复Canvas绘制：解决重影问题，支持多手显示
- ✅ 添加DTO/VO模型结构，规范API数据模型
- ✅ 统一配置文件管理，移除冗余配置
- ✅ 添加项目计划文档和实现方案文档



