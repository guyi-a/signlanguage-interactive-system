# RAG MCP 服务实施计划

## 一、项目概述

### 1.1 目标
创建一个独立的 RAG（检索增强生成）MCP 服务，专门用于手语相关知识的检索和回答。该服务将作为 MCP 服务器运行在独立的 Docker 容器中，为主应用提供手语知识检索能力。

### 1.2 技术栈
- **MCP 协议**：Model Context Protocol，用于工具和资源的标准接口
- **RAG 技术**：使用 LangChain + PostgreSQL + pgvector 实现向量检索
- **向量数据库**：PostgreSQL 15+ with pgvector 扩展
- **嵌入模型**：阿里云 DashScope 文本嵌入模型
- **容器化**：Docker + Docker Compose
- **知识库**：手语相关知识文档（Markdown 格式）

## 二、目录结构

```
backend/
└── mcp/
    └── rag_mcp/
        ├── app/                          # 应用代码目录
        │   ├── __init__.py
        │   ├── server.py                 # MCP 服务器主程序
        │   ├── rag_service.py            # RAG 服务核心逻辑
        │   ├── vector_store.py           # 向量存储管理
        │   └── knowledge_loader.py       # 知识文档加载器
        ├── docs/                         # 文档目录
        │   └── RAG_MCP_SERVICE_PLAN.md   # 实施计划文档
        ├── knowledge/                    # 手语知识文档目录
        │   ├── asl_basics.md             # ASL 基础知识
        │   ├── gesture_guide.md          # 手势指南
        │   ├── learning_tips.md          # 学习技巧
        │   ├── common_phrases.md         # 常用短语
        │   ├── grammar_rules.md          # 语法规则
        │   └── cultural_context.md       # 文化背景
        ├── requirements.txt              # MCP 服务依赖
        ├── .env_rag                       # 环境变量配置（RAG服务专用）
        ├── README.md                     # 服务说明文档
        └── Dockerfile                    # MCP 服务容器配置
```

## 三、实施步骤

### 阶段1：创建目录结构和基础文件

#### 1.1 创建目录
- `backend/mcp/rag_mcp/` - 主服务目录
- `backend/mcp/rag_mcp/knowledge/` - 知识文档目录

#### 1.2 创建基础文件
- `Dockerfile` - 容器构建文件
- `requirements.txt` - Python 依赖
- `.env_rag` - 环境变量配置文件（RAG服务专用，包含默认值）
- `README.md` - 服务文档

### 阶段2：实现 RAG 核心功能

#### 2.1 知识文档生成
创建以下手语知识文档（Markdown 格式）：

1. **asl_basics.md** - ASL 基础知识
   - ASL 简介和历史
   - 字母表（A-Z）
   - 数字（0-9）
   - 基本手势说明

2. **gesture_guide.md** - 手势指南
   - 手势分类（字母、数字、特殊字符）
   - 手势动作详解
   - 常见手势组合
   - 手势识别技巧

3. **learning_tips.md** - 学习技巧
   - 初学者建议
   - 练习方法
   - 常见错误及纠正
   - 学习资源推荐

4. **common_phrases.md** - 常用短语
   - 日常问候语
   - 常用表达
   - 数字表达
   - 时间表达

5. **grammar_rules.md** - 语法规则
   - ASL 语法特点
   - 语序规则
   - 时态表达
   - 疑问句和否定句

6. **cultural_context.md** - 文化背景
   - 聋人文化
   - 手语社区
   - 礼仪和注意事项
   - 历史发展

#### 2.2 实现知识加载器
- **文件**：`knowledge_loader.py`
- **功能**：
  - 扫描 `knowledge/` 目录下的所有 Markdown 文件
  - 解析 Markdown 内容
  - 将文档分割成合适的块（chunks）
  - 返回文档块列表

#### 2.3 实现向量存储
- **文件**：`vector_store.py`
- **功能**：
  - 使用 PostgreSQL + pgvector 创建向量数据库
  - 文档嵌入（embedding）和存储
  - 向量相似度检索（使用 pgvector 的 cosine 距离）
  - 数据库连接和表管理
  - 向量索引优化

**数据库表结构设计**：

```sql
-- 知识文档表
CREATE TABLE knowledge_documents (
    id SERIAL PRIMARY KEY,
    document_name VARCHAR(255) NOT NULL,
    document_type VARCHAR(50) NOT NULL,  -- 'asl_basics', 'gesture_guide', 'learning_tips', etc.
    file_path VARCHAR(500) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 文档块表（存储分割后的文档片段和向量）
CREATE TABLE document_chunks (
    id SERIAL PRIMARY KEY,
    document_id INTEGER REFERENCES knowledge_documents(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,  -- 块在文档中的索引
    content TEXT NOT NULL,  -- 文档块文本内容
    content_length INTEGER NOT NULL,  -- 内容长度
    embedding vector(1536),  -- 向量嵌入（维度根据阿里模型确定）
    metadata JSONB,  -- 元数据（章节、标题等）
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT unique_document_chunk UNIQUE(document_id, chunk_index)
);

-- 创建向量索引（用于快速相似度搜索）
CREATE INDEX ON document_chunks USING ivfflat (embedding vector_cosine_ops)
WITH (lists = 100);

-- 创建文档类型索引
CREATE INDEX idx_document_type ON knowledge_documents(document_type);
CREATE INDEX idx_chunk_document_id ON document_chunks(document_id);
```

#### 2.4 实现 RAG 服务
- **文件**：`rag_service.py`
- **功能**：
  - 接收查询问题
  - 向量检索相关文档块
  - 使用 LLM 生成回答（基于检索到的上下文）
  - 返回答案和引用来源

### 阶段3：实现 MCP 服务器

#### 3.1 MCP 服务器主程序
- **文件**：`server.py`
- **功能**：
  - 实现 MCP 协议服务器
  - 注册 RAG 工具（tools）
  - 处理 MCP 客户端请求
  - 调用 RAG 服务并返回结果

#### 3.2 MCP 工具定义

采用一个文档对应一个工具的设计，每个工具专门查询对应的知识文档：

1. **工具1：`query_asl_basics`**
   - **对应文档**：`asl_basics.md`
   - **工具描述**：查询 ASL 基础知识文档，包括字母表、数字、基本手势等
   - **输入参数**：
     - `query` (string): 用户查询问题
     - `max_results` (int, optional): 最大返回结果数，默认 3
   - **输出**：
     - `answer` (string): AI 生成的回答
     - `sources` (array): 引用的知识文档片段

2. **工具2：`query_gesture_guide`**
   - **对应文档**：`gesture_guide.md`
   - **工具描述**：查询手势指南文档，包括手势动作详解、手势组合、识别技巧等
   - **输入参数**：
     - `query` (string): 用户查询问题
     - `max_results` (int, optional): 最大返回结果数，默认 3
   - **输出**：
     - `answer` (string): AI 生成的回答
     - `sources` (array): 引用的知识文档片段

3. **工具3：`query_learning_tips`**
   - **对应文档**：`learning_tips.md`
   - **工具描述**：查询学习技巧文档，包括初学者指南、练习方法、常见错误纠正等
   - **输入参数**：
     - `query` (string): 用户查询问题
     - `max_results` (int, optional): 最大返回结果数，默认 3
   - **输出**：
     - `answer` (string): AI 生成的回答
     - `sources` (array): 引用的知识文档片段

4. **工具4：`query_common_phrases`**
   - **对应文档**：`common_phrases.md`
   - **工具描述**：查询常用短语文档，包括问候语、常用表达、数字和时间表达等
   - **输入参数**：
     - `query` (string): 用户查询问题
     - `max_results` (int, optional): 最大返回结果数，默认 3
   - **输出**：
     - `answer` (string): AI 生成的回答
     - `sources` (array): 引用的知识文档片段

5. **工具5：`query_grammar_rules`**
   - **对应文档**：`grammar_rules.md`
   - **工具描述**：查询语法规则文档，包括语序、时态、疑问句、否定句等
   - **输入参数**：
     - `query` (string): 用户查询问题
     - `max_results` (int, optional): 最大返回结果数，默认 3
   - **输出**：
     - `answer` (string): AI 生成的回答
     - `sources` (array): 引用的知识文档片段

6. **工具6：`query_cultural_context`**
   - **对应文档**：`cultural_context.md`
   - **工具描述**：查询文化背景文档，包括聋人文化、社区、礼仪、历史等
   - **输入参数**：
     - `query` (string): 用户查询问题
     - `max_results` (int, optional): 最大返回结果数，默认 3
   - **输出**：
     - `answer` (string): AI 生成的回答
     - `sources` (array): 引用的知识文档片段

7. **工具7：`query_sign_language_knowledge`（通用工具）**
   - **对应文档**：所有文档（跨文档搜索）
   - **工具描述**：通用手语知识查询，可在所有知识文档中搜索，或指定多个文档类型
   - **输入参数**：
     - `query` (string): 用户查询问题
     - `document_types` (array, optional): 指定搜索的文档类型，如 ["asl_basics", "gesture_guide"]，不指定则搜索所有文档
     - `max_results` (int, optional): 最大返回结果数，默认 5
   - **输出**：
     - `answer` (string): AI 生成的回答
     - `sources` (array): 引用的知识文档片段

### 阶段4：Docker 容器化

#### 4.1 创建 Dockerfile
- **基础镜像**：`python:3.10-slim`
- **安装依赖**：从 `requirements.txt` 安装
- **暴露端口**：MCP 服务端口（如 8001）
- **启动命令**：运行 MCP 服务器

#### 4.2 更新 docker-compose.yml
- 添加 `rag-mcp` 服务
- 配置网络连接
- 配置卷挂载（知识文档目录）
- 配置环境变量
- 设置健康检查

### 阶段5：集成和测试

#### 5.1 在主应用中集成
- 在主应用的 MCP 工具集中添加对 RAG MCP 服务的调用
- 更新 Agent 服务以使用 RAG 工具

#### 5.2 测试
- 测试 MCP 服务器启动
- 测试知识文档加载
- 测试向量检索功能
- 测试 RAG 问答功能
- 测试 Docker 容器运行

## 四、技术实现细节

### 4.1 MCP 协议实现
- 使用 `mcp` Python SDK（如果存在）或手动实现 MCP 协议
- 支持标准 MCP 工具注册和调用
- 实现 JSON-RPC 2.0 协议

### 4.2 RAG 实现
- **文档分割**：使用 LangChain 的 `RecursiveCharacterTextSplitter`
  - Chunk size: 500 字符
  - Chunk overlap: 100 字符
- **向量化**：使用阿里云 DashScope 文本嵌入模型
  - 模型：`text-embedding-v2` 或 `text-embedding-v1`
  - API：DashScope Embedding API
  - 维度：1536（text-embedding-v2）或 1536（text-embedding-v1）
  - 使用 LangChain 的 `DashScopeEmbeddings` 或自定义封装
- **检索策略**：使用 pgvector 的余弦相似度检索
  - SQL 查询：`SELECT ... ORDER BY embedding <=> $1 LIMIT K`
  - Top K: 3-5 个相关文档块
  - 支持按文档类型过滤
- **生成**：使用 LLM 基于检索到的上下文生成回答
  - 提示词模板：包含用户问题和检索到的上下文
  - LLM：使用阿里云 DashScope（与主应用一致）

### 4.3 向量存储
- **数据库**：PostgreSQL 15+ with pgvector 扩展
- **持久化**：数据存储在 PostgreSQL 数据库中
- **表结构**：
  - `knowledge_documents` - 知识文档元数据表
  - `document_chunks` - 文档块和向量存储表
- **索引**：使用 ivfflat 索引优化向量检索性能
- **元数据**：存储在 JSONB 字段中，包含文档来源、章节、标题等信息

### 4.4 环境变量
```env
# LLM 配置（用于生成回答）
LLM_MODEL=qwen-turbo
LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
DASHSCOPE_API_KEY=your_api_key

# Embedding 配置（用于向量化 - 阿里云 DashScope）
EMBEDDING_MODEL=text-embedding-v2
EMBEDDING_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
EMBEDDING_DIMENSION=1536

# PostgreSQL 配置
POSTGRES_HOST=postgres
POSTGRES_PORT=5432
POSTGRES_DB=signlanguage_rag
POSTGRES_USER=rag_user
POSTGRES_PASSWORD=rag_password

# MCP 服务配置
MCP_PORT=8001
MCP_HOST=0.0.0.0

# RAG 配置
CHUNK_SIZE=500
CHUNK_OVERLAP=100
TOP_K_RESULTS=5
```

## 五、Docker Compose 配置

### 5.1 PostgreSQL 服务定义
```yaml
postgres-rag:
  image: pgvector/pgvector:pg15
  container_name: signlanguage-postgres-rag
  ports:
    - "5433:5432"
  environment:
    POSTGRES_DB: signlanguage_rag
    POSTGRES_USER: rag_user
    POSTGRES_PASSWORD: rag_password
  volumes:
    - postgres-rag-data:/var/lib/postgresql/data
    - ./backend/mcp/rag_mcp/init.sql:/docker-entrypoint-initdb.d/init.sql
  restart: unless-stopped
  networks:
    - signlanguage-network
  healthcheck:
    test: ["CMD-SHELL", "pg_isready -U rag_user -d signlanguage_rag"]
    interval: 10s
    timeout: 5s
    retries: 5
```

### 5.2 RAG MCP 服务定义
```yaml
rag-mcp:
  build:
    context: ./backend/mcp/rag_mcp
    dockerfile: Dockerfile
  container_name: signlanguage-rag-mcp
  ports:
    - "8001:8001"
  volumes:
    - ./backend/mcp/rag_mcp/knowledge:/app/knowledge:ro
  env_file:
    - ./backend/mcp/rag_mcp/.env_rag
  environment:
    - POSTGRES_HOST=postgres-rag
    - POSTGRES_PORT=5432
    - REDIS_HOST=redis
    - REDIS_PORT=6379
  depends_on:
    postgres-rag:
      condition: service_healthy
    redis:
      condition: service_healthy
  restart: unless-stopped
  networks:
    - signlanguage-network
  healthcheck:
    test: ["CMD", "python", "-c", "import requests; requests.get('http://localhost:8001/health')"]
    interval: 30s
    timeout: 10s
    retries: 3
```

### 5.3 卷定义
```yaml
volumes:
  postgres-rag-data:
    driver: local
```

### 5.4 数据库初始化脚本
创建 `backend/mcp/rag_mcp/init.sql` 用于初始化数据库和表结构：
```sql
-- 启用 pgvector 扩展
CREATE EXTENSION IF NOT EXISTS vector;

-- 创建知识文档表
CREATE TABLE IF NOT EXISTS knowledge_documents (
    id SERIAL PRIMARY KEY,
    document_name VARCHAR(255) NOT NULL,
    document_type VARCHAR(50) NOT NULL,
    file_path VARCHAR(500) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 创建文档块表
CREATE TABLE IF NOT EXISTS document_chunks (
    id SERIAL PRIMARY KEY,
    document_id INTEGER REFERENCES knowledge_documents(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,
    content TEXT NOT NULL,
    content_length INTEGER NOT NULL,
    embedding vector(1536),
    metadata JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT unique_document_chunk UNIQUE(document_id, chunk_index)
);

-- 创建向量索引
CREATE INDEX IF NOT EXISTS document_chunks_embedding_idx 
ON document_chunks USING ivfflat (embedding vector_cosine_ops)
WITH (lists = 100);

-- 创建其他索引
CREATE INDEX IF NOT EXISTS idx_document_type ON knowledge_documents(document_type);
CREATE INDEX IF NOT EXISTS idx_chunk_document_id ON document_chunks(document_id);
```

## 六、知识文档内容大纲

### 6.1 asl_basics.md
- ASL 简介
- 字母表（A-Z）详细说明
- 数字（0-9）详细说明
- 特殊字符（空格、句号等）
- 基本手势动作要领

### 6.2 gesture_guide.md
- 手势分类体系
- 每个手势的详细动作说明
- 手势组合规则
- 常见手势变体
- 识别技巧和注意事项

### 6.3 learning_tips.md
- 初学者入门指南
- 练习方法和建议
- 常见错误及纠正方法
- 学习进度规划
- 推荐学习资源

### 6.4 common_phrases.md
- 日常问候语（你好、谢谢、再见等）
- 常用表达（是、不是、请、对不起等）
- 数字表达方式
- 时间表达（今天、明天、昨天等）
- 基本对话示例

### 6.5 grammar_rules.md
- ASL 语法特点
- 语序规则（与英语的区别）
- 时态表达方式
- 疑问句构成
- 否定句构成
- 复杂句结构

### 6.6 cultural_context.md
- 聋人文化简介
- 手语社区和活动
- 使用手语的礼仪
- 注意事项和禁忌
- ASL 历史发展
- 不同地区的手语差异

## 七、API 接口设计

### 7.1 MCP 工具接口

#### 专用工具调用示例（以 query_asl_basics 为例）
- **调用方式**：通过 MCP 协议调用
- **请求格式**：
```json
{
  "method": "tools/call",
  "params": {
    "name": "query_asl_basics",
    "arguments": {
      "query": "如何学习字母A的手语？",
      "max_results": 3
    }
  }
}
```

- **响应格式**：
```json
{
  "answer": "学习字母A的手语需要...",
  "sources": [
    {
      "document": "asl_basics.md",
      "document_type": "asl_basics",
      "content": "字母A的手语动作是...",
      "relevance_score": 0.95,
      "chunk_index": 0
    }
  ]
}
```

#### 通用工具调用示例
- **请求格式**：
```json
{
  "method": "tools/call",
  "params": {
    "name": "query_sign_language_knowledge",
    "arguments": {
      "query": "手语学习的基本步骤",
      "document_types": ["asl_basics", "learning_tips"],
      "max_results": 5
    }
  }
}
```

### 7.2 健康检查接口
- **路径**：`GET /health`
- **响应**：`{"status": "ok", "service": "rag-mcp"}`

## 八、依赖项

### 8.1 Python 包
```
# MCP 相关
mcp>=0.1.0  # 或使用 langchain-mcp

# RAG 相关
langchain>=1.0.4
langchain-community>=0.4.1

# PostgreSQL 和 pgvector
psycopg2-binary>=2.9.9
pgvector>=0.2.0
sqlalchemy>=2.0.23

# LLM 和 Embedding 相关
langchain-openai>=0.1.0
dashscope>=1.17.0  # 阿里云 DashScope SDK

# 其他
fastapi>=0.104.1  # 用于健康检查端点
uvicorn>=0.24.0
python-dotenv>=1.0.0
numpy>=1.26.2
```

## 九、开发顺序

1. ✅ 创建目录结构和基础文件
2. ✅ 生成手语知识文档（Markdown）
3. ✅ 实现知识加载器
4. ✅ 实现向量存储
5. ✅ 实现 RAG 服务
6. ✅ 实现 MCP 服务器
7. ✅ 创建 Dockerfile
8. ✅ 更新 docker-compose.yml
9. ✅ 测试和优化
10. ✅ 集成到主应用

## 十、注意事项

1. **知识文档质量**：确保生成的手语知识文档内容准确、全面
2. **向量化性能**：考虑文档数量，优化向量化过程；使用批量处理提高效率
3. **检索准确性**：调整 chunk size 和检索策略以获得最佳效果；优化 ivfflat 索引的 lists 参数
4. **容器资源**：确保 Docker 容器有足够的内存和 CPU；PostgreSQL 需要足够的内存用于向量索引
5. **数据持久化**：PostgreSQL 数据需要持久化存储，避免重启后数据丢失
6. **数据库连接**：实现连接池管理，避免连接泄漏
7. **错误处理**：实现完善的错误处理和日志记录
8. **安全性**：MCP 服务应该只在内网访问，或添加认证机制；数据库密码使用环境变量
9. **嵌入模型**：确保阿里云 DashScope API Key 配置正确，注意 API 调用限制
10. **索引优化**：根据数据量调整 ivfflat 索引的 lists 参数（建议 lists = sqrt(rows)）

## 十一、后续优化

1. 支持知识文档的增量更新
2. 添加多语言支持
3. 实现更高级的检索策略（如混合检索）
4. 添加用户反馈机制，优化检索结果
5. 支持知识文档的版本管理
6. 添加缓存机制提高响应速度

