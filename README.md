# 智能手语学习与交互系统

## 项目简介

智能手语学习与交互系统是一个面向手语初学者的智能辅助工具，通过MediaPipe实时手势识别、LangChain语义理解和LangGraph工作流，实现手语学习、实时翻译和AI对话三大核心功能。

**当前版本**：基于ASL（美国手语）预训练模型，支持38个手势（26个字母A-Z、10个数字0-9、空格、句号）。

## 核心功能

1. **🎓 手语手势学习** - 浏览ASL标准手势图片，学习基础词汇
2. **🔄 实时翻译** - 手语实时识别并转换为文字/语音，支持稳定化缓冲机制
3. **💬 AI对话** - 通过文本与AI进行自然对话，支持流式和非流式两种模式

## 技术栈

### 前端
- HTML5 + CSS3 + JavaScript (ES6+)
- WebRTC (getUserMedia API) - 摄像头调用
- Canvas API - 图形绘制（手部关键点可视化）
- MediaPipe Hands (后端处理) - 手部关键点检测
- Fetch API - HTTP请求
- Server-Sent Events (SSE) - 流式对话
- 节流控制与稳定化缓冲 - 性能优化

### 后端
- **FastAPI** (Python 3.10+) - Web框架
- **MediaPipe** - 手部关键点检测（后端处理）
- **Pydantic** - 数据验证和模型定义（DTO/VO）
- **NumPy** - 数值计算、向量运算
- **scikit-learn** - 机器学习模型（Random Forest）
- **LangChain** - AI工作流和LLM集成
- **LangChain OpenAI** - 支持OpenAI兼容API
- **Redis** - 对话记忆存储（使用tiktoken进行token管理）
- **tiktoken** - Token计数和消息截断

### 模型
- **ASL预训练模型** - Random Forest分类器，支持38个ASL手势
- **特征提取** - 42维向量（21个关键点的x, y相对坐标）

### 架构设计
- **API设计**：按业务场景划分（detection, translation, dialogue, learning, system）
- **数据模型**：DTO（请求）/ VO（响应）两层模型
- **数据传输优化**：关键点向量（42维）替代图像传输，降低延迟
- **性能优化**：前端节流控制、稳定化缓冲、后端统一MediaPipe处理
- **对话记忆**：Redis存储，自动token截断（最大2000 tokens）

### 基础设施
- **Docker + Docker Compose** - 容器化部署（后端服务 + Redis）

## 项目结构

```
signlanguage-interactive-system/
├── backend/                 # 后端代码
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py          # FastAPI应用入口
│   │   ├── api/             # API路由（按业务场景划分）
│   │   │   ├── system.py    # 系统接口（健康检查、根路径）
│   │   │   ├── detection.py # 手部检测接口
│   │   │   ├── translation.py # 翻译接口（识别+序列翻译）
│   │   │   ├── dialogue.py  # AI对话接口（流式/非流式）
│   │   │   └── learning.py  # 学习模式接口
│   │   ├── models/          # 数据模型
│   │   │   ├── dto/         # 数据传输对象（请求模型）
│   │   │   └── vo/          # 值对象（响应模型）
│   │   ├── services/        # 业务逻辑
│   │   │   ├── recognition/ # 识别服务
│   │   │   │   └── asl_classifier.py # ASL分类器
│   │   │   └── llm/         # LLM服务
│   │   │       ├── llm_factory.py # LLM工厂
│   │   │       └── llm_service.py # LLM服务封装
│   │   ├── contexts/        # 上下文管理
│   │   │   └── memory/      # 对话记忆
│   │   │       └── memory_store.py # Redis记忆存储
│   │   ├── utils/           # 工具函数
│   │   │   └── mediapipe_utils.py # MediaPipe工具（检测、向量提取）
│   │   └── config/          # 配置文件
│   │       └── asl_gesture_dict.json # ASL手势字典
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
│   │       ├── canvas.js    # Canvas绘制（手部关键点可视化）
│   │       └── api_client.js # API客户端封装
│   ├── asl_models/          # ASL预训练模型
│   │   └── model.p          # Random Forest模型文件
│   ├── Dockerfile           # Docker镜像构建文件
│   └── requirements.txt     # Python依赖
├── docker-compose.yml       # Docker Compose配置
├── requirements.txt         # 项目依赖（根目录）
├── .env                     # 环境变量配置（需创建）
├── .gitignore
└── README.md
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

在项目根目录创建 `.env` 文件：

```bash
# LLM配置（支持OpenAI兼容API）
DASHSCOPE_API_KEY=your_api_key_here
LLM_MODEL=qwen-turbo
LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1

# Redis配置（可选，Docker Compose会自动配置）
REDIS_HOST=redis
REDIS_PORT=6379
```

### 3. 启动服务

使用Docker Compose一键启动所有服务：

```bash
docker-compose up -d --build
```

这将启动：
- **后端服务** (端口 8000)
- **Redis服务** (端口 6380)

### 4. 访问应用

- **前端页面**: http://localhost:8000/ （首页）
- **API文档**: http://localhost:8000/docs
- **健康检查**: http://localhost:8000/health

### 5. 查看服务状态

```bash
docker-compose ps
docker-compose logs -f backend  # 查看后端日志
docker-compose logs -f redis    # 查看Redis日志
```

### 6. 重启服务

```bash
# 重启所有服务
docker-compose restart

# 重启特定服务
docker-compose restart backend   # 只重启后端
docker-compose restart redis     # 只重启Redis

# 重新构建并启动（代码更新后）
docker-compose up -d --build
```

### 7. 停止服务

```bash
docker-compose down
```

## 开发指南

### 本地开发（不使用Docker）

#### 后端开发

```bash
# 创建虚拟环境（可选）
python -m venv venv

# 激活虚拟环境
# Windows:
.\venv\Scripts\Activate.ps1
# macOS/Linux:
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 启动Redis（如果本地没有）
docker run -d -p 6380:6379 redis:latest

# 进入backend目录
cd backend

# 运行开发服务器
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

访问以下地址：
- **前端页面**: http://localhost:8000/ （首页）
- **API文档**: http://localhost:8000/docs
- **健康检查**: http://localhost:8000/health

> 注意：前端文件已集成在后端，通过FastAPI静态文件服务提供，无需单独启动前端服务器。

## API文档

启动后端服务后，访问 http://localhost:8000/docs 查看Swagger API文档。

### API接口概览

#### 系统接口 (`/api/system`)
- `GET /` - 根路径（首页）
- `GET /health` - 健康检查

#### 检测接口 (`/api/detection`)
- `POST /api/detection/detect` - 手部检测（返回关键点）

#### 翻译接口 (`/api/translation`)
- `POST /api/translation/recognize` - 手势识别（单帧，42维向量）
- `POST /api/translation/translate` - 手势序列翻译（接收向量序列）

#### 对话接口 (`/api/dialogue`)
- `POST /api/dialogue/invoke` - AI对话（非流式，文本输入）
- `POST /api/dialogue/stream` - AI对话（流式，文本输入，SSE）

#### 学习接口 (`/api/learning`)
- `GET /api/learning/gestures` - 获取所有ASL手势列表
- `GET /api/learning/template/{gesture_name}` - 获取标准手势模板
- `POST /api/learning/compare` - 对比用户手势与标准手势

### 数据格式

**关键点向量**：42维浮点数数组（21个关键点 × 2坐标：x, y相对坐标）

**请求示例**（手势识别）：
```json
{
  "landmarks_vector": [0.1, 0.2, ..., 0.42]  // 42维向量
}
```

**请求示例**（AI对话 - 非流式）：
```json
{
  "message": "你好",
  "chat_id": "chat_1234567890"  // 可选
}
```

**响应示例**（AI对话 - 流式，SSE格式）：
```
data: {"status": "streaming", "content": "你"}

data: {"status": "streaming", "content": "好"}

data: {"status": "done", "content": ""}
```

## 功能说明

### 1. 学习中心
- 浏览38个ASL标准手势（A-Z、0-9、空格、句号）
- 点击手势查看详细信息和图片
- 支持手势分类浏览（字母、数字、特殊）

### 2. 实时翻译
- 实时识别手语手势并转换为文字
- 使用稳定化缓冲机制（30帧缓冲，25帧阈值）提高识别准确性
- 支持单词和句子累积
- 支持语音播报（Web Speech API）
- 注册延迟机制（1.5秒）防止重复识别

### 3. AI对话
- 文本输入与AI进行对话
- 支持流式和非流式两种模式（可切换）
- 对话历史自动保存到Redis
- 自动token截断（最大2000 tokens）
- 支持多轮对话上下文

## 技术细节

### ASL模型
- **模型类型**：Random Forest分类器
- **输入维度**：42维（21个关键点的x, y相对坐标）
- **输出类别**：38个（A-Z、0-9、SPACE、PERIOD）
- **特征提取**：相对坐标（`x - min(x_)`, `y - min(y_)`）

### 稳定化缓冲机制
- **缓冲区大小**：30帧（约1秒，假设30fps）
- **稳定化阈值**：25帧（30帧中需要25帧相同才认为稳定）
- **注册延迟**：1.5秒（防止同一字符快速重复注册）

### 对话记忆管理
- **存储方式**：Redis（JSON序列化）
- **Token管理**：使用tiktoken进行token计数
- **最大Token数**：2000 tokens
- **截断策略**：从最旧的消息开始删除，保留系统消息

## 最近更新

### v2.0.0 (2025-01-XX)
- ✅ 集成ASL预训练模型（Random Forest）
- ✅ 重构学习中心（移除摄像头，改为图片展示）
- ✅ 实现AI对话功能（流式/非流式）
- ✅ 集成LangChain和Redis
- ✅ 实现对话记忆管理（token截断）
- ✅ Docker Compose容器化部署
- ✅ 优化向量格式（63维改为42维，使用相对坐标）

### v1.0.0 (2024-11-24)
- ✅ 重构API架构，按业务场景划分接口
- ✅ 统一数据传输：改为发送关键点向量，降低延迟
- ✅ 优化前端性能：实现节流控制和预测性绘制
- ✅ 修复Canvas绘制：解决重影问题，支持多手显示
- ✅ 添加DTO/VO模型结构，规范API数据模型

## 许可证

MIT License

## 贡献

欢迎提交Issue和Pull Request！
