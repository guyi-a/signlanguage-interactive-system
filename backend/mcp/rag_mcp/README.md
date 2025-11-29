# RAG MCP 服务

手语相关知识检索增强生成（RAG）MCP 服务，提供基于向量检索的智能问答功能。

## 功能特性

- 支持 6 个知识文档的专用查询工具
- 支持跨文档通用查询
- 使用 PostgreSQL + pgvector 进行向量存储和检索
- 使用阿里云 DashScope 文本嵌入模型
- 基于 LangChain 的 RAG 实现

## 知识文档

- `asl_basics.md` - ASL 基础知识
- `gesture_guide.md` - 手势指南
- `learning_tips.md` - 学习技巧
- `common_phrases.md` - 常用短语
- `grammar_rules.md` - 语法规则
- `cultural_context.md` - 文化背景

## MCP 工具

1. `query_asl_basics` - 查询 ASL 基础知识
2. `query_gesture_guide` - 查询手势指南
3. `query_learning_tips` - 查询学习技巧
4. `query_common_phrases` - 查询常用短语
5. `query_grammar_rules` - 查询语法规则
6. `query_cultural_context` - 查询文化背景
7. `query_sign_language_knowledge` - 通用查询（跨文档）

## 环境配置

复制 `.env` 文件并配置以下变量：

- `DASHSCOPE_API_KEY` - 阿里云 DashScope API Key
- `POSTGRES_*` - PostgreSQL 数据库配置

## 启动服务

使用 Docker Compose 启动：
```bash
cd backend/mcp/rag_mcp
```
```bash
启动所有服务（后台运行）
docker-compose up -d --build
```
```bash
只启动特定服务
docker-compose up -d rag-mcp
```

## 健康检查

```bash
curl http://localhost:8001/health
```

