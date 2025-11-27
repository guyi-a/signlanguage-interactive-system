"""
RAG 服务
检索增强生成服务，结合向量检索和 LLM 生成
"""
import os
import logging
from typing import List, Dict, Optional, AsyncIterator, AsyncIterator
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage

from .vector_store import get_vector_store

logger = logging.getLogger(__name__)


class RAGService:
    """RAG 服务类"""
    
    def __init__(
        self,
        llm_model: str = None,
        llm_base_url: str = None,
        llm_api_key: str = None,
        temperature: float = 0.3,
        max_tokens: int = 2000
    ):
        """
        初始化 RAG 服务
        
        Args:
            llm_model: LLM 模型名称
            llm_base_url: LLM API 基础 URL
            llm_api_key: LLM API Key
            temperature: 温度参数
            max_tokens: 最大 token 数
        """
        # 从环境变量读取配置
        self.llm_model = llm_model or os.getenv("LLM_MODEL", "qwen-turbo")
        self.llm_base_url = llm_base_url or os.getenv("LLM_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
        self.llm_api_key = llm_api_key or os.getenv("DASHSCOPE_API_KEY", "")
        
        # 初始化 LLM
        self.llm = ChatOpenAI(
            model=self.llm_model,
            base_url=self.llm_base_url,
            api_key=self.llm_api_key,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=None,
            max_retries=2
        )
        
        # 获取向量存储实例
        self.vector_store = get_vector_store()
        
        # 系统提示词
        self.system_prompt = """你是一个专业的手语学习助手，擅长回答关于美国手语（ASL）的问题。

规则：
1. 基于提供的上下文信息回答问题，确保答案准确、详细
2. 如果上下文信息不足以回答问题，请诚实说明
3. 回答要简洁明了，适合手语学习者理解
4. 语气亲切友好，多鼓励学习者
5. 如果涉及具体手势，尽量详细描述手势动作
6. 可以引用上下文中的具体内容，但要确保准确性

请用中文回答。"""
        
        logger.info("RAG 服务已初始化")
    
    def _build_context(self, similar_chunks: List[Dict]) -> str:
        """
        构建上下文文本
        
        Args:
            similar_chunks: 相似的文档块列表
            
        Returns:
            上下文文本
        """
        if not similar_chunks:
            return ""
        
        context_parts = []
        for i, chunk in enumerate(similar_chunks, 1):
            doc_name = chunk.get("document_name", "未知文档")
            doc_type = chunk.get("document_type", "未知类型")
            content = chunk.get("content", "")
            similarity = chunk.get("similarity_score", 0.0)
            
            context_parts.append(
                f"[来源 {i}: {doc_name} ({doc_type}), 相似度: {similarity:.2f}]\n{content}\n"
            )
        
        return "\n".join(context_parts)
    
    def _build_prompt(self, query: str, context: str) -> str:
        """
        构建提示词
        
        Args:
            query: 用户查询
            context: 上下文信息
            
        Returns:
            完整的提示词
        """
        if context:
            prompt = f"""基于以下上下文信息回答问题：

{context}

问题：{query}

请基于上下文信息提供详细、准确的回答。如果上下文信息不足以回答问题，请说明。"""
        else:
            prompt = f"""问题：{query}

请回答这个问题。如果信息不足，请说明。"""
        
        return prompt
    
    async def query(
        self,
        query_text: str,
        document_types: Optional[List[str]] = None,
        top_k: int = 5,
        similarity_threshold: float = 0.0
    ) -> Dict:
        """
        异步执行 RAG 查询
        
        Args:
            query_text: 查询文本
            document_types: 文档类型过滤（可选）
            top_k: 返回最相似的前 K 个结果
            similarity_threshold: 相似度阈值
            
        Returns:
            包含答案和来源的字典
        """
        try:
            # 1. 向量检索（异步）
            logger.info(f"开始检索: {query_text}")
            similar_chunks = await self.vector_store.search_similar(
                query_text=query_text,
                top_k=top_k,
                document_types=document_types,
                threshold=similarity_threshold
            )
            
            if not similar_chunks:
                return {
                    "answer": "抱歉，我没有找到相关的信息来回答您的问题。请尝试换一种方式提问。",
                    "sources": [],
                    "has_context": False
                }
            
            # 2. 构建上下文
            context = self._build_context(similar_chunks)
            
            # 3. 构建提示词
            prompt = self._build_prompt(query_text, context)
            
            # 4. 异步调用 LLM 生成回答
            logger.info("开始生成回答...")
            messages = [
                SystemMessage(content=self.system_prompt),
                HumanMessage(content=prompt)
            ]
            
            response = await self.llm.ainvoke(messages)
            answer = response.content if hasattr(response, 'content') else str(response)
            
            # 5. 构建来源信息
            sources = []
            for chunk in similar_chunks:
                sources.append({
                    "document_name": chunk.get("document_name", ""),
                    "document_type": chunk.get("document_type", ""),
                    "content": chunk.get("content", "")[:200] + "..." if len(chunk.get("content", "")) > 200 else chunk.get("content", ""),
                    "similarity_score": round(chunk.get("similarity_score", 0.0), 3),
                    "file_path": chunk.get("file_path", "")
                })
            
            logger.info(f"查询完成，返回 {len(sources)} 个来源")
            
            return {
                "answer": answer.strip(),
                "sources": sources,
                "has_context": True,
                "query": query_text
            }
            
        except Exception as e:
            logger.error(f"RAG 查询失败: {e}", exc_info=True)
            return {
                "answer": f"抱歉，处理您的查询时出现错误：{str(e)}",
                "sources": [],
                "has_context": False,
                "error": str(e)
            }
    
    async def aquery(
        self,
        query_text: str,
        document_types: Optional[List[str]] = None,
        top_k: int = 5,
        similarity_threshold: float = 0.0
    ) -> Dict:
        """
        异步执行 RAG 查询
        
        Args:
            query_text: 查询文本
            document_types: 文档类型过滤（可选）
            top_k: 返回最相似的前 K 个结果
            similarity_threshold: 相似度阈值
            
        Returns:
            包含答案和来源的字典
        """
        try:
            # 1. 向量检索（异步）
            logger.info(f"开始检索: {query_text}")
            similar_chunks = await self.vector_store.search_similar(
                query_text=query_text,
                top_k=top_k,
                document_types=document_types,
                threshold=similarity_threshold
            )
            
            if not similar_chunks:
                return {
                    "answer": "抱歉，我没有找到相关的信息来回答您的问题。请尝试换一种方式提问。",
                    "sources": [],
                    "has_context": False
                }
            
            # 2. 构建上下文
            context = self._build_context(similar_chunks)
            
            # 3. 构建提示词
            prompt = self._build_prompt(query_text, context)
            
            # 4. 异步调用 LLM 生成回答（非流式）
            logger.info("开始生成回答...")
            messages = [
                SystemMessage(content=self.system_prompt),
                HumanMessage(content=prompt)
            ]
            
            response = await self.llm.ainvoke(messages)
            answer = response.content if hasattr(response, 'content') else str(response)
            
            # 5. 构建来源信息
            sources = []
            for chunk in similar_chunks:
                sources.append({
                    "document_name": chunk.get("document_name", ""),
                    "document_type": chunk.get("document_type", ""),
                    "content": chunk.get("content", "")[:200] + "..." if len(chunk.get("content", "")) > 200 else chunk.get("content", ""),
                    "similarity_score": round(chunk.get("similarity_score", 0.0), 3),
                    "file_path": chunk.get("file_path", "")
                })
            
            logger.info(f"查询完成，返回 {len(sources)} 个来源")
            
            return {
                "answer": answer.strip(),
                "sources": sources,
                "has_context": True,
                "query": query_text
            }
            
        except Exception as e:
            logger.error(f"RAG 查询失败: {e}", exc_info=True)
            return {
                "answer": f"抱歉，处理您的查询时出现错误：{str(e)}",
                "sources": [],
                "has_context": False,
                "error": str(e)
            }
    
    async def astream_query(
        self,
        query_text: str,
        document_types: Optional[List[str]] = None,
        top_k: int = 5,
        similarity_threshold: float = 0.0
    ) -> AsyncIterator[Dict]:
        """
        异步流式执行 RAG 查询
        
        Args:
            query_text: 查询文本
            document_types: 文档类型过滤（可选）
            top_k: 返回最相似的前 K 个结果
            similarity_threshold: 相似度阈值
            
        Yields:
            流式返回字典，包含：
            - "type": "chunk" | "sources" | "done" | "error"
            - "content": 内容（chunk 时为文本片段，sources 时为来源列表）
            - "sources": 来源信息（仅在 type="sources" 或 "done" 时）
        """
        try:
            # 1. 向量检索（异步）
            logger.info(f"开始检索: {query_text}")
            similar_chunks = await self.vector_store.search_similar(
                query_text=query_text,
                top_k=top_k,
                document_types=document_types,
                threshold=similarity_threshold
            )
            
            if not similar_chunks:
                yield {
                    "type": "error",
                    "content": "抱歉，我没有找到相关的信息来回答您的问题。请尝试换一种方式提问。",
                    "sources": []
                }
                return
            
            # 2. 构建上下文
            context = self._build_context(similar_chunks)
            
            # 3. 构建提示词
            prompt = self._build_prompt(query_text, context)
            
            # 4. 构建来源信息
            sources = []
            for chunk in similar_chunks:
                sources.append({
                    "document_name": chunk.get("document_name", ""),
                    "document_type": chunk.get("document_type", ""),
                    "content": chunk.get("content", "")[:200] + "..." if len(chunk.get("content", "")) > 200 else chunk.get("content", ""),
                    "similarity_score": round(chunk.get("similarity_score", 0.0), 3),
                    "file_path": chunk.get("file_path", "")
                })
            
            # 5. 异步流式调用 LLM 生成回答
            logger.info("开始流式生成回答...")
            messages = [
                SystemMessage(content=self.system_prompt),
                HumanMessage(content=prompt)
            ]
            
            # 流式生成答案
            full_answer = ""
            async for chunk in self.llm.astream(messages):
                if hasattr(chunk, 'content'):
                    content = chunk.content
                elif isinstance(chunk, str):
                    content = chunk
                else:
                    content = str(chunk)
                
                if content:
                    full_answer += content
                    yield {
                        "type": "chunk",
                        "content": content,
                        "sources": None
                    }
            
            # 6. 发送来源信息
            yield {
                "type": "sources",
                "content": None,
                "sources": sources
            }
            
            # 7. 发送完成标记
            yield {
                "type": "done",
                "content": full_answer.strip(),
                "sources": sources,
                "has_context": True,
                "query": query_text
            }
            
            logger.info(f"流式查询完成，返回 {len(sources)} 个来源")
            
        except Exception as e:
            logger.error(f"RAG 流式查询失败: {e}", exc_info=True)
            yield {
                "type": "error",
                "content": f"抱歉，处理您的查询时出现错误：{str(e)}",
                "sources": [],
                "error": str(e)
            }
    
    async def query_by_type(
        self,
        query_text: str,
        document_type: str,
        top_k: int = 3,
        similarity_threshold: float = 0.0
    ) -> Dict:
        """
        异步按文档类型查询
        
        Args:
            query_text: 查询文本
            document_type: 文档类型
            top_k: 返回最相似的前 K 个结果
            similarity_threshold: 相似度阈值
            
        Returns:
            包含答案和来源的字典
        """
        return await self.query(
            query_text=query_text,
            document_types=[document_type],
            top_k=top_k,
            similarity_threshold=similarity_threshold
        )
    
    async def astream_query_by_type(
        self,
        query_text: str,
        document_type: str,
        top_k: int = 3,
        similarity_threshold: float = 0.0
    ) -> AsyncIterator[Dict]:
        """
        异步流式按文档类型查询
        
        Args:
            query_text: 查询文本
            document_type: 文档类型
            top_k: 返回最相似的前 K 个结果
            similarity_threshold: 相似度阈值
            
        Yields:
            流式返回字典
        """
        async for result in self.astream_query(
            query_text=query_text,
            document_types=[document_type],
            top_k=top_k,
            similarity_threshold=similarity_threshold
        ):
            yield result


# 全局单例
_rag_service_instance: Optional[RAGService] = None


def get_rag_service() -> RAGService:
    """
    获取 RAG 服务单例
    
    Returns:
        RAGService 实例
    """
    global _rag_service_instance
    
    if _rag_service_instance is None:
        _rag_service_instance = RAGService()
    
    return _rag_service_instance

