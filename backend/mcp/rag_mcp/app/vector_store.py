"""
向量存储管理
使用 PostgreSQL + pgvector 存储和检索文档向量
"""
import os
import logging
import json
import asyncio
from typing import List, Dict, Optional, Tuple
import psycopg2
from psycopg2.extras import execute_values, Json
from psycopg2.pool import ThreadedConnectionPool
from langchain_community.embeddings import DashScopeEmbeddings
import numpy as np

logger = logging.getLogger(__name__)


class VectorStore:
    """向量存储类"""
    
    def __init__(
        self,
        postgres_host: str = None,
        postgres_port: int = None,
        postgres_db: str = None,
        postgres_user: str = None,
        postgres_password: str = None,
        embedding_model: str = None,
        embedding_dimension: int = None
    ):
        """
        初始化向量存储
        
        Args:
            postgres_host: PostgreSQL 主机地址
            postgres_port: PostgreSQL 端口
            postgres_db: 数据库名称
            postgres_user: 用户名
            postgres_password: 密码
            embedding_model: 嵌入模型名称
            embedding_dimension: 向量维度
        """
        # 从环境变量读取配置
        self.postgres_host = postgres_host or os.getenv("POSTGRES_HOST", "localhost")
        self.postgres_port = postgres_port or int(os.getenv("POSTGRES_PORT", "5432"))
        self.postgres_db = postgres_db or os.getenv("POSTGRES_DB", "signlanguage_rag")
        self.postgres_user = postgres_user or os.getenv("POSTGRES_USER", "rag_user")
        self.postgres_password = postgres_password or os.getenv("POSTGRES_PASSWORD", "rag_password")
        
        # 嵌入模型配置
        self.embedding_model = embedding_model or os.getenv("EMBEDDING_MODEL", "text-embedding-v2")
        self.embedding_dimension = embedding_dimension or int(os.getenv("EMBEDDING_DIMENSION", "1536"))
        
        # 构建数据库连接字符串
        self.connection_string = (
            f"host={self.postgres_host} "
            f"port={self.postgres_port} "
            f"dbname={self.postgres_db} "
            f"user={self.postgres_user} "
            f"password={self.postgres_password}"
        )
        
        # 初始化连接池
        self.connection_pool = None
        
        # 初始化嵌入模型
        self.embeddings = self._init_embeddings()
        
        logger.info(f"向量存储已初始化: {self.postgres_host}:{self.postgres_port}/{self.postgres_db}")
    
    def _init_embeddings(self) -> DashScopeEmbeddings:
        """
        初始化嵌入模型（使用阿里云 DashScope）
        
        Returns:
            DashScopeEmbeddings 实例
        """
        api_key = os.getenv("DASHSCOPE_API_KEY", "")
        model = self.embedding_model
        
        # 使用 DashScope 原生 SDK，确保与阿里云 API 兼容
        return DashScopeEmbeddings(
            model=model,
            dashscope_api_key=api_key
        )
    
    def safe_embed_query(self, text) -> List[float]:
        """
        安全生成查询向量，处理所有非法输入
        
        Args:
            text: 查询文本（可能是各种类型）
            
        Returns:
            向量列表
            
        Raises:
            ValueError: 当输入不合法时
            RuntimeError: 当 API 调用失败时
        """
        # 1. 类型校验 & 转换
        if text is None:
            raise ValueError("查询文本不能为 None")
        
        if not isinstance(text, str):
            # 尝试转换为字符串（仅数字/布尔等基础类型）
            try:
                text = str(text)
                logger.warning(f"查询文本类型转换：{type(text).__name__} -> str")
            except Exception as e:
                raise ValueError(f"查询文本必须是字符串！当前类型：{type(text)}，值：{text}") from e
        
        # 2. 空值/空白校验
        text = text.strip()
        if not text:
            raise ValueError("查询文本不能为空或仅包含空白字符")
        
        # 3. 调用 Embeddings（捕获 API 错误）
        # 注意：使用 embed_documents 而不是 embed_query，因为阿里云 DashScope API 可能对 embed_query 有格式要求
        try:
            logger.debug(f"开始向量化查询文本，类型: {type(text)}, 长度: {len(text)}, 内容前50字符: {text[:50]}")
            # 使用 embed_documents 并取第一个结果，确保格式一致
            embeddings_list = self.embeddings.embed_documents([text])
            if not embeddings_list or len(embeddings_list) == 0:
                raise ValueError("向量化结果为空")
            result = embeddings_list[0]
            logger.debug(f"向量化成功，向量维度: {len(result)}")
            return result
        except Exception as e:
            logger.error(f"OpenAI Embeddings 调用失败：{str(e)}, text类型: {type(text)}, text值: {text[:50] if text else 'None'}...")
            raise RuntimeError(f"OpenAI Embeddings 调用失败：{str(e)}") from e
    
    def safe_embed_documents(self, texts: List) -> List[List[float]]:
        """
        安全批量生成文档向量，处理所有非法输入
        
        Args:
            texts: 文本列表（可能包含非法值）
            
        Returns:
            向量列表列表
        """
        if not texts:
            raise ValueError("文本列表不能为空")
        
        # 过滤和转换非法值
        valid_texts = []
        for i, text in enumerate(texts):
            if text is None:
                logger.warning(f"跳过第 {i} 个 None 值")
                continue
            
            if not isinstance(text, str):
                try:
                    text = str(text)
                    logger.warning(f"第 {i} 个文本类型转换：{type(texts[i]).__name__} -> str")
                except Exception as e:
                    logger.warning(f"跳过第 {i} 个无法转换的文本：{type(texts[i])}")
                    continue
            
            text = text.strip()
            if not text:
                logger.warning(f"跳过第 {i} 个空文本")
                continue
            
            valid_texts.append(text)
        
        if not valid_texts:
            raise ValueError("没有有效的文本内容进行向量化")
        
        # 调用 Embeddings
        try:
            return self.embeddings.embed_documents(valid_texts)
        except Exception as e:
            logger.error(f"批量向量化失败：{str(e)}, texts_count: {len(valid_texts)}")
            raise RuntimeError(f"批量向量化失败：{str(e)}") from e
    
    def get_connection(self):
        """从连接池获取数据库连接"""
        if self.connection_pool is None:
            try:
                self.connection_pool = ThreadedConnectionPool(
                    minconn=1,
                    maxconn=10,
                    dsn=self.connection_string
                )
                logger.info("数据库连接池已创建")
            except Exception as e:
                logger.error(f"创建数据库连接池失败: {e}")
                raise
        
        return self.connection_pool.getconn()
    
    def return_connection(self, conn):
        """归还连接到连接池"""
        if self.connection_pool:
            self.connection_pool.putconn(conn)
    
    def init_database(self):
        """初始化数据库表结构"""
        conn = self.get_connection()
        try:
            with conn.cursor() as cur:
                # 启用 pgvector 扩展
                cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")
                
                # 创建知识文档表
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS knowledge_documents (
                        id SERIAL PRIMARY KEY,
                        document_name VARCHAR(255) NOT NULL,
                        document_type VARCHAR(50) NOT NULL,
                        file_path VARCHAR(500) NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                
                # 创建文档块表
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS document_chunks (
                        id SERIAL PRIMARY KEY,
                        document_id INTEGER REFERENCES knowledge_documents(id) ON DELETE CASCADE,
                        chunk_index INTEGER NOT NULL,
                        content TEXT NOT NULL,
                        content_length INTEGER NOT NULL,
                        embedding vector(%s),
                        metadata JSONB,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        CONSTRAINT unique_document_chunk UNIQUE(document_id, chunk_index)
                    );
                """, (self.embedding_dimension,))
                
                # 创建向量索引（如果不存在）
                cur.execute("""
                    CREATE INDEX IF NOT EXISTS document_chunks_embedding_idx 
                    ON document_chunks USING ivfflat (embedding vector_cosine_ops)
                    WITH (lists = 100);
                """)
                
                # 创建其他索引
                cur.execute("""
                    CREATE INDEX IF NOT EXISTS idx_document_type 
                    ON knowledge_documents(document_type);
                """)
                
                cur.execute("""
                    CREATE INDEX IF NOT EXISTS idx_chunk_document_id 
                    ON document_chunks(document_id);
                """)
                
                conn.commit()
                logger.info("数据库表结构已初始化")
        except Exception as e:
            conn.rollback()
            logger.error(f"初始化数据库失败: {e}")
            raise
        finally:
            self.return_connection(conn)
    
    def add_document(self, document_name: str, document_type: str, file_path: str) -> int:
        """
        添加文档记录
        
        Args:
            document_name: 文档名称
            document_type: 文档类型
            file_path: 文件路径
            
        Returns:
            文档 ID
        """
        conn = self.get_connection()
        try:
            with conn.cursor() as cur:
                # 检查文档是否已存在
                cur.execute("""
                    SELECT id FROM knowledge_documents 
                    WHERE document_name = %s AND document_type = %s
                """, (document_name, document_type))
                
                result = cur.fetchone()
                if result:
                    # 更新现有文档
                    document_id = result[0]
                    cur.execute("""
                        UPDATE knowledge_documents 
                        SET file_path = %s, updated_at = CURRENT_TIMESTAMP
                        WHERE id = %s
                    """, (file_path, document_id))
                    logger.info(f"文档已更新: {document_name} (ID: {document_id})")
                else:
                    # 插入新文档
                    cur.execute("""
                        INSERT INTO knowledge_documents (document_name, document_type, file_path)
                        VALUES (%s, %s, %s)
                        RETURNING id
                    """, (document_name, document_type, file_path))
                    document_id = cur.fetchone()[0]
                    logger.info(f"文档已添加: {document_name} (ID: {document_id})")
                
                conn.commit()
                return document_id
        except Exception as e:
            conn.rollback()
            logger.error(f"添加文档失败: {e}")
            raise
        finally:
            self.return_connection(conn)
    
    def add_chunks(self, document_id: int, chunks: List[Dict]):
        """
        添加文档块并向量化存储
        
        Args:
            document_id: 文档 ID
            chunks: 文档块列表，每个块包含 content 和 metadata
        """
        if not chunks:
            return
        
        # 批量向量化（使用安全方法）
        texts = []
        valid_chunks = []
        for chunk in chunks:
            content = chunk.get("content")
            if content is None:
                logger.warning(f"跳过 content 为 None 的块")
                continue
            
            # 类型转换和校验
            if not isinstance(content, str):
                try:
                    content = str(content)
                    logger.warning(f"块内容类型转换：{type(chunk.get('content')).__name__} -> str")
                except Exception:
                    logger.warning(f"跳过无法转换的块内容：{type(content)}")
                    continue
            
            content = content.strip()
            if not content:
                logger.warning(f"跳过空内容块")
                continue
            
            texts.append(content)
            valid_chunks.append(chunk)
        
        if not texts:
            logger.warning("没有有效的文本内容进行向量化")
            return
        
        logger.info(f"开始向量化 {len(texts)} 个文档块（已过滤 {len(chunks) - len(texts)} 个无效块）...")
        
        try:
            # 使用安全的批量向量化方法
            embeddings_list = self.safe_embed_documents(texts)
            logger.info(f"向量化完成，共 {len(embeddings_list)} 个向量")
        except (ValueError, RuntimeError) as e:
            logger.error(f"向量化失败: {e}")
            raise
        except Exception as e:
            logger.error(f"向量化未知错误: {e}")
            raise RuntimeError(f"向量化失败：{str(e)}") from e
        
        # 准备批量插入数据
        conn = self.get_connection()
        try:
            with conn.cursor() as cur:
                # 先删除该文档的旧块（如果存在）
                cur.execute("DELETE FROM document_chunks WHERE document_id = %s", (document_id,))
                
                # 批量插入新块（使用过滤后的有效块）
                values = []
                for i, (chunk, embedding) in enumerate(zip(valid_chunks, embeddings_list)):
                    # 将 embedding 转换为 PostgreSQL vector 格式
                    embedding_str = "[" + ",".join(map(str, embedding)) + "]"
                    
                    values.append((
                        document_id,
                        chunk.get("chunk_index", i),
                        chunk["content"],
                        chunk.get("content_length", len(chunk["content"])),
                        embedding_str,  # PostgreSQL 会自动转换为 vector 类型
                        Json(chunk.get("metadata", {}))
                    ))
                
                # 使用 execute_values 批量插入
                execute_values(
                    cur,
                    """
                    INSERT INTO document_chunks 
                    (document_id, chunk_index, content, content_length, embedding, metadata)
                    VALUES %s
                    """,
                    values,
                    template=None,
                    page_size=100
                )
                
                conn.commit()
                logger.info(f"已存储 {len(values)} 个文档块到数据库")
        except Exception as e:
            conn.rollback()
            logger.error(f"存储文档块失败: {e}")
            raise
        finally:
            self.return_connection(conn)
    
    def _search_similar_sync(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        document_types: Optional[List[str]] = None,
        threshold: float = 0.0
    ) -> List[Dict]:
        """
        同步执行相似度检索（内部方法）
        
        Args:
            query_embedding: 查询向量
            top_k: 返回最相似的前 K 个结果
            document_types: 文档类型过滤（可选）
            threshold: 相似度阈值（0-1，0 表示不限制）
            
        Returns:
            相似文档块列表
        """
        # 构建查询 SQL
        conn = self.get_connection()
        try:
            with conn.cursor() as cur:
                # 构建 WHERE 条件
                where_conditions = []
                params = []
                
                if document_types:
                    placeholders = ",".join(["%s"] * len(document_types))
                    where_conditions.append(
                        f"d.document_type IN ({placeholders})"
                    )
                    params.extend(document_types)
                
                where_clause = ""
                if where_conditions:
                    where_clause = "WHERE " + " AND ".join(where_conditions)
                
                # 执行相似度查询
                # 使用 pgvector 的 <=> 操作符计算余弦距离
                # 1 - (embedding <=> query_embedding) 得到相似度分数
                # 将 embedding 转换为字符串格式
                embedding_str = "[" + ",".join(map(str, query_embedding)) + "]"
                
                # 构建 SQL 和参数
                # SQL 占位符顺序（从左到右，按出现顺序）：
                # 1. SELECT 中的 embedding_str (用于计算相似度: 1 - (c.embedding <=> %s::vector))
                # 2. WHERE 子句中的 document_types（如果有，在 WHERE 子句中）
                # 3. ORDER BY 中的 embedding_str (用于排序: ORDER BY c.embedding <=> %s::vector)
                # 4. LIMIT 中的 top_k
                # 
                # 注意：WHERE 子句在 SELECT 之后，但占位符在 WHERE 子句中，所以参数顺序应该是：
                # 1. SELECT 中的 embedding_str
                # 2. WHERE 中的 document_types（如果有）
                # 3. ORDER BY 中的 embedding_str
                # 4. LIMIT 中的 top_k
                query_sql = f"""
                    SELECT 
                        c.id,
                        c.document_id,
                        c.chunk_index,
                        c.content,
                        c.content_length,
                        c.metadata,
                        d.document_name,
                        d.document_type,
                        d.file_path,
                        1 - (c.embedding <=> %s::vector) as similarity_score
                    FROM document_chunks c
                    JOIN knowledge_documents d ON c.document_id = d.id
                    {where_clause}
                    ORDER BY c.embedding <=> %s::vector
                    LIMIT %s
                """
                
                # 构建参数列表：按 SQL 占位符从左到右的出现顺序
                # SQL 中 %s 的出现顺序：
                # 1. SELECT 子句：1 - (c.embedding <=> %s::vector) - 第一个 %s，需要 embedding_str
                # 2. WHERE 子句（如果有）：d.document_type IN (%s) - 第二个 %s，需要 document_types
                # 3. ORDER BY 子句：ORDER BY c.embedding <=> %s::vector - 第三个 %s，需要 embedding_str
                # 4. LIMIT 子句：LIMIT %s - 第四个 %s，需要 top_k
                final_params = []
                # 第一个参数：SELECT 中的 embedding_str
                final_params.append(embedding_str)
                # 第二个参数：WHERE 中的 document_types（如果有）
                if document_types:
                    final_params.extend(params)  # params 包含 document_types
                # 第三个参数：ORDER BY 中的 embedding_str
                final_params.append(embedding_str)
                # 第四个参数：LIMIT 中的 top_k
                final_params.append(top_k)
                
                # 验证：如果有 document_types，应该有 4 个参数；否则有 3 个参数
                expected_count = 3 + (len(params) if document_types else 0)
                if len(final_params) != expected_count:
                    logger.error(f"参数数量错误！期望: {expected_count}, 实际: {len(final_params)}")
                    logger.error(f"document_types: {document_types}, params: {params}")
                    raise ValueError(f"参数数量错误：期望 {expected_count}，实际 {len(final_params)}")
                
                # 验证参数数量
                placeholder_count = query_sql.count('%s')
                if len(final_params) != placeholder_count:
                    error_msg = f"参数数量不匹配！SQL占位符数量: {placeholder_count}, 实际参数数量: {len(final_params)}"
                    logger.error(error_msg)
                    logger.error(f"SQL: {query_sql}")
                    logger.error(f"参数: {[str(p)[:50] if isinstance(p, str) else p for p in final_params]}")
                    raise ValueError(error_msg)
                
                # 打印调试信息
                logger.info(f"执行查询，参数数量: {len(final_params)}, SQL占位符数量: {placeholder_count}")
                logger.info(f"参数类型: {[type(p).__name__ for p in final_params]}")
                logger.info(f"参数值预览: {[str(p)[:30] if isinstance(p, str) and len(str(p)) > 30 else p for p in final_params]}")
                if document_types:
                    logger.info(f"document_types: {document_types}, 数量: {len(document_types)}")
                
                cur.execute(query_sql, final_params)
                results = cur.fetchall()
                
                # 转换为字典列表
                similar_chunks = []
                for row in results:
                    chunk_id, doc_id, chunk_idx, content, content_len, metadata, \
                    doc_name, doc_type, file_path, similarity = row
                    
                    # 过滤低于阈值的结果
                    if similarity < threshold:
                        continue
                    
                    similar_chunks.append({
                        "id": chunk_id,
                        "document_id": doc_id,
                        "chunk_index": chunk_idx,
                        "content": content,
                        "content_length": content_len,
                        "metadata": metadata if isinstance(metadata, dict) else json.loads(metadata) if metadata else {},
                        "document_name": doc_name,
                        "document_type": doc_type,
                        "file_path": file_path,
                        "similarity_score": float(similarity)
                    })
                
                logger.info(f"检索到 {len(similar_chunks)} 个相似文档块")
                return similar_chunks
        except Exception as e:
            logger.error(f"相似度检索失败: {e}")
            raise
        finally:
            self.return_connection(conn)
    
    async def search_similar(
        self,
        query_text: str,
        top_k: int = 5,
        document_types: Optional[List[str]] = None,
        threshold: float = 0.0
    ) -> List[Dict]:
        """
        异步相似度检索
        
        Args:
            query_text: 查询文本
            top_k: 返回最相似的前 K 个结果
            document_types: 文档类型过滤（可选）
            threshold: 相似度阈值（0-1，0 表示不限制）
            
        Returns:
            相似文档块列表，每个包含 content, metadata, similarity_score 等
        """
        # 向量化查询文本（异步执行，使用安全方法）
        try:
            # 使用安全的 embed_query 方法，自动处理类型转换和校验
            query_embedding = await asyncio.to_thread(
                self.safe_embed_query,
                query_text
            )
            if not query_embedding or len(query_embedding) == 0:
                raise ValueError("向量化结果为空")
        except (ValueError, RuntimeError) as e:
            logger.error(f"查询向量化失败: {e}, query_text类型: {type(query_text)}, query_text值: {str(query_text)[:50] if query_text else 'None'}...")
            raise
        except Exception as e:
            logger.error(f"查询向量化未知错误: {e}, query_text类型: {type(query_text)}")
            raise RuntimeError(f"查询向量化失败：{str(e)}") from e
        
        # 使用 asyncio.to_thread 执行数据库查询
        try:
            similar_chunks = await asyncio.to_thread(
                self._search_similar_sync,
                query_embedding,
                top_k,
                document_types,
                threshold
            )
            return similar_chunks
        except Exception as e:
            logger.error(f"相似度检索失败: {e}")
            raise
    
    def delete_document(self, document_id: int):
        """
        删除文档及其所有块
        
        Args:
            document_id: 文档 ID
        """
        conn = self.get_connection()
        try:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM knowledge_documents WHERE id = %s", (document_id,))
                # 由于设置了 ON DELETE CASCADE，文档块会自动删除
                conn.commit()
                logger.info(f"文档已删除: ID {document_id}")
        except Exception as e:
            conn.rollback()
            logger.error(f"删除文档失败: {e}")
            raise
        finally:
            self.return_connection(conn)
    
    async def init_knowledge_base(self, force_reload: bool = False) -> Dict:
        """
        初始化知识库：加载、切割、向量化、存储所有文档
        
        Args:
            force_reload: 如果为 True，强制重新加载（删除旧数据）
            
        Returns:
            初始化结果字典，包含加载的文档数和块数
        """
        from .knowledge_loader import get_knowledge_loader
        
        try:
            # 1. 检查是否已初始化
            stats = self.get_document_stats()
            if stats["document_count"] > 0 and not force_reload:
                logger.info(f"知识库已存在 {stats['document_count']} 个文档，跳过初始化")
                return {
                    "status": "skipped",
                    "message": "知识库已存在，如需重新加载请设置 force_reload=True",
                    "document_count": stats["document_count"],
                    "chunk_count": stats["chunk_count"]
                }
            
            # 2. 如果强制重新加载，先删除所有数据
            if force_reload:
                logger.info("强制重新加载，删除旧数据...")
                conn = self.get_connection()
                try:
                    with conn.cursor() as cur:
                        cur.execute("DELETE FROM document_chunks")
                        cur.execute("DELETE FROM knowledge_documents")
                        conn.commit()
                    logger.info("旧数据已删除")
                finally:
                    self.return_connection(conn)
            
            # 3. 加载并切割所有文档
            logger.info("开始加载知识文档...")
            loader = get_knowledge_loader()
            all_chunks = loader.load_and_split_all()
            
            if not all_chunks:
                logger.warning("未找到任何文档块")
                return {
                    "status": "error",
                    "message": "未找到任何文档块",
                    "document_count": 0,
                    "chunk_count": 0
                }
            
            # 4. 按文档分组
            logger.info("按文档分组...")
            documents_map = {}
            for chunk in all_chunks:
                doc_name = chunk["document_name"]
                if doc_name not in documents_map:
                    documents_map[doc_name] = {
                        "name": doc_name,
                        "type": chunk["document_type"],
                        "path": chunk["file_path"],
                        "chunks": []
                    }
                documents_map[doc_name]["chunks"].append(chunk)
            
            logger.info(f"共 {len(documents_map)} 个文档需要处理")
            
            # 5. 存储每个文档
            total_chunks = 0
            for doc_name, doc_info in documents_map.items():
                logger.info(f"处理文档: {doc_name} ({len(doc_info['chunks'])} 个块)")
                
                # 添加文档元数据
                doc_id = self.add_document(
                    doc_info["name"],
                    doc_info["type"],
                    doc_info["path"]
                )
                
                # 存储文档块（会自动向量化）
                self.add_chunks(doc_id, doc_info["chunks"])
                total_chunks += len(doc_info["chunks"])
            
            logger.info(f"知识库初始化完成: {len(documents_map)} 个文档, {total_chunks} 个块")
            
            return {
                "status": "success",
                "message": "知识库初始化成功",
                "document_count": len(documents_map),
                "chunk_count": total_chunks
            }
            
        except Exception as e:
            logger.error(f"初始化知识库失败: {e}", exc_info=True)
            return {
                "status": "error",
                "message": f"初始化失败: {str(e)}",
                "document_count": 0,
                "chunk_count": 0
            }
    
    def get_document_stats(self) -> Dict:
        """
        获取文档统计信息
        
        Returns:
            统计信息字典
        """
        conn = self.get_connection()
        try:
            with conn.cursor() as cur:
                # 文档数量
                cur.execute("SELECT COUNT(*) FROM knowledge_documents")
                doc_count = cur.fetchone()[0]
                
                # 文档块数量
                cur.execute("SELECT COUNT(*) FROM document_chunks")
                chunk_count = cur.fetchone()[0]
                
                # 按类型统计
                cur.execute("""
                    SELECT document_type, COUNT(*) 
                    FROM knowledge_documents 
                    GROUP BY document_type
                """)
                type_stats = {row[0]: row[1] for row in cur.fetchall()}
                
                return {
                    "document_count": doc_count,
                    "chunk_count": chunk_count,
                    "type_statistics": type_stats
                }
        except Exception as e:
            logger.error(f"获取统计信息失败: {e}")
            raise
        finally:
            self.return_connection(conn)


# 全局单例
_vector_store_instance: Optional[VectorStore] = None


def get_vector_store() -> VectorStore:
    """
    获取向量存储单例
    
    Returns:
        VectorStore 实例
    """
    global _vector_store_instance
    
    if _vector_store_instance is None:
        _vector_store_instance = VectorStore()
        # 自动初始化数据库
        try:
            _vector_store_instance.init_database()
        except Exception as e:
            logger.warning(f"数据库初始化失败，可能需要手动初始化: {e}")
    
    return _vector_store_instance

