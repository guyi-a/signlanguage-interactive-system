"""
知识文档加载器
扫描 knowledge/ 目录下的 Markdown 文件，解析并分割成文档块
"""
import os
import logging
from pathlib import Path
from typing import List, Dict, Optional
from langchain_text_splitters import RecursiveCharacterTextSplitter

logger = logging.getLogger(__name__)


class KnowledgeLoader:
    """知识文档加载器"""
    
    # 文档类型映射：文件名 -> document_type
    DOCUMENT_TYPE_MAP = {
        "asl_basics.md": "asl_basics",
        "gesture_guide.md": "gesture_guide",
        "learning_tips.md": "learning_tips",
        "common_phrases.md": "common_phrases",
        "grammar_rules.md": "grammar_rules",
        "cultural_context.md": "cultural_context",
    }
    
    def __init__(
        self,
        knowledge_dir: str = "knowledge",
        chunk_size: int = 500,
        chunk_overlap: int = 100
    ):
        """
        初始化知识加载器
        
        Args:
            knowledge_dir: 知识文档目录路径
            chunk_size: 文档块大小（字符数）
            chunk_overlap: 文档块重叠大小（字符数）
        """
        self.knowledge_dir = Path(knowledge_dir)
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        
        # 初始化文本分割器
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", "。", "，", " ", ""]
        )
        
        logger.info(f"知识加载器已初始化: {knowledge_dir}, chunk_size={chunk_size}, chunk_overlap={chunk_overlap}")
    
    def get_document_type(self, filename: str) -> str:
        """
        根据文件名获取文档类型
        
        Args:
            filename: 文件名
            
        Returns:
            文档类型，如果未映射则返回文件名（不含扩展名）
        """
        return self.DOCUMENT_TYPE_MAP.get(filename, filename.replace(".md", ""))
    
    def load_document(self, file_path: Path) -> Optional[Dict]:
        """
        加载单个文档
        
        Args:
            file_path: 文件路径
            
        Returns:
            文档内容字典，包含文件名、类型、内容等，如果加载失败返回 None
        """
        try:
            # 读取文件内容
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 获取文档信息
            filename = file_path.name
            document_type = self.get_document_type(filename)
            
            return {
                "filename": filename,
                "document_type": document_type,
                "file_path": str(file_path),
                "content": content,
                "content_length": len(content)
            }
        except Exception as e:
            logger.error(f"加载文档失败: {file_path}, {e}")
            return None
    
    def split_document(self, document: Dict) -> List[Dict]:
        """
        将文档分割成多个块
        
        Args:
            document: 文档字典
            
        Returns:
            文档块列表，每个块包含文档信息和块内容
        """
        content = document["content"]
        
        # 使用文本分割器分割文档
        chunks = self.text_splitter.split_text(content)
        
        # 构建文档块列表
        document_chunks = []
        for index, chunk_content in enumerate(chunks):
            chunk = {
                "document_name": document["filename"],
                "document_type": document["document_type"],
                "file_path": document["file_path"],
                "chunk_index": index,
                "content": chunk_content,
                "content_length": len(chunk_content),
                "metadata": {
                    "source": document["filename"],
                    "document_type": document["document_type"],
                    "chunk_index": index,
                    "total_chunks": len(chunks)
                }
            }
            document_chunks.append(chunk)
        
        logger.info(f"文档 {document['filename']} 已分割成 {len(document_chunks)} 个块")
        return document_chunks
    
    def load_all_documents(self) -> List[Dict]:
        """
        加载所有知识文档
        
        Returns:
            所有文档的列表
        """
        if not self.knowledge_dir.exists():
            logger.error(f"知识文档目录不存在: {self.knowledge_dir}")
            return []
        
        documents = []
        
        # 扫描目录下的所有 .md 文件
        for file_path in self.knowledge_dir.glob("*.md"):
            document = self.load_document(file_path)
            if document:
                documents.append(document)
                logger.info(f"已加载文档: {file_path.name}")
        
        logger.info(f"共加载 {len(documents)} 个文档")
        return documents
    
    def load_and_split_all(self) -> List[Dict]:
        """
        加载所有文档并分割成块
        
        Returns:
            所有文档块的列表
        """
        documents = self.load_all_documents()
        
        all_chunks = []
        for document in documents:
            chunks = self.split_document(document)
            all_chunks.extend(chunks)
        
        logger.info(f"共生成 {len(all_chunks)} 个文档块")
        return all_chunks
    
    def get_document_by_type(self, document_type: str) -> List[Dict]:
        """
        根据文档类型获取文档块
        
        Args:
            document_type: 文档类型
            
        Returns:
            该类型的所有文档块
        """
        all_chunks = self.load_and_split_all()
        
        # 过滤指定类型的文档块
        filtered_chunks = [
            chunk for chunk in all_chunks
            if chunk["document_type"] == document_type
        ]
        
        logger.info(f"文档类型 {document_type} 共有 {len(filtered_chunks)} 个块")
        return filtered_chunks
    
    def get_documents_by_types(self, document_types: List[str]) -> List[Dict]:
        """
        根据多个文档类型获取文档块
        
        Args:
            document_types: 文档类型列表
            
        Returns:
            这些类型的所有文档块
        """
        all_chunks = self.load_and_split_all()
        
        # 过滤指定类型的文档块
        filtered_chunks = [
            chunk for chunk in all_chunks
            if chunk["document_type"] in document_types
        ]
        
        logger.info(f"文档类型 {document_types} 共有 {len(filtered_chunks)} 个块")
        return filtered_chunks


# 全局实例（延迟初始化）
_knowledge_loader_instance: Optional[KnowledgeLoader] = None


def get_knowledge_loader(
    knowledge_dir: str = None,
    chunk_size: int = None,
    chunk_overlap: int = None
) -> KnowledgeLoader:
    """
    获取知识加载器单例
    
    Args:
        knowledge_dir: 知识文档目录路径，如果为 None 则使用默认值
        chunk_size: 文档块大小，如果为 None 则从环境变量读取
        chunk_overlap: 文档块重叠大小，如果为 None 则从环境变量读取
        
    Returns:
        KnowledgeLoader 实例
    """
    import os
    from pathlib import Path
    
    global _knowledge_loader_instance
    
    if _knowledge_loader_instance is None:
        # 默认值
        if knowledge_dir is None:
            # 默认使用项目根目录下的 knowledge 目录
            knowledge_dir = str(Path(__file__).parent.parent / "knowledge")
        
        if chunk_size is None:
            chunk_size = int(os.getenv("CHUNK_SIZE", "500"))
        
        if chunk_overlap is None:
            chunk_overlap = int(os.getenv("CHUNK_OVERLAP", "100"))
        
        _knowledge_loader_instance = KnowledgeLoader(
            knowledge_dir=knowledge_dir,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap
        )
    
    return _knowledge_loader_instance

