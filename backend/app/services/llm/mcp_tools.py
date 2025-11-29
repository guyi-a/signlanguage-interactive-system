"""
MCP 工具适配器
将 MCP 工具转换为 LangChain BaseTool 格式
支持多个 MCP 服务器
"""
import logging
import os
from typing import Optional, Dict, Any, List
from pydantic import ConfigDict, BaseModel, Field
from langchain_core.tools import BaseTool
from mcp.client.mcp_client import MCPClient

logger = logging.getLogger(__name__)


class MCPToolInput(BaseModel):
    """MCP 工具的输入参数模型"""
    query: str = Field(..., description="用户查询问题，必填，不能为空")
    max_results: Optional[int] = Field(default=3, description="最大返回结果数")


class MCPToolAdapter(BaseTool):
    """MCP 工具适配器，将 MCP 工具包装为 LangChain BaseTool"""
    
    # 配置模型允许额外字段（用于存储不可序列化的对象）
    model_config = ConfigDict(extra='allow', arbitrary_types_allowed=True)
    
    def __init__(
        self,
        name: str,
        description: str,
        mcp_client: MCPClient,
        tool_name: str,
        input_schema: Optional[Dict[str, Any]] = None,
        **kwargs
    ):
        # 从 kwargs 中移除自定义字段，避免传递给父类
        kwargs.pop('mcp_client', None)
        kwargs.pop('tool_name', None)
        kwargs.pop('input_schema', None)
        
        # 初始化父类
        super().__init__(
            name=name,
            description=description,
            **kwargs
        )
        # 设置私有属性（不会被 Pydantic 序列化，但可以通过 extra='allow' 存储）
        object.__setattr__(self, '_mcp_client', mcp_client)
        object.__setattr__(self, '_tool_name', tool_name)
        object.__setattr__(self, '_input_schema', input_schema or {})
    
    def _run(self, *args, **kwargs) -> str:
        """
        同步调用 MCP 工具（通过异步方法实现）
        
        注意：由于 MCP 客户端是异步的，这个方法会创建一个新的事件循环。
        在 LangChain Agent 环境中，建议使用异步方法 _arun。
        """
        import asyncio
        
        # 检查是否已有运行的事件循环
        try:
            asyncio.get_running_loop()
            # 如果有运行中的循环，使用线程池执行
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(self._run_in_new_loop, *args, **kwargs)
                return future.result(timeout=60)  # 60秒超时
        except RuntimeError:
            # 没有运行中的循环，创建一个新的
            return asyncio.run(self._arun(*args, **kwargs))
    
    def _run_in_new_loop(self, *args, **kwargs) -> str:
        """在新的事件循环中运行异步方法（用于线程池）"""
        import asyncio
        loop = None
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            return loop.run_until_complete(self._arun(*args, **kwargs))
        finally:
            # 清理事件循环，避免资源泄漏
            if loop:
                try:
                    # 取消所有待处理的任务（仅在循环未关闭时）
                    if not loop.is_closed():
                        pending = [t for t in asyncio.all_tasks(loop) if not t.done()]
                        if pending:
                            for task in pending:
                                task.cancel()
                            # 等待所有任务完成或被取消
                            loop.run_until_complete(
                                asyncio.gather(*pending, return_exceptions=True)
                            )
                except Exception:
                    pass
                
                try:
                    if not loop.is_closed():
                        loop.close()
                except Exception:
                    pass
                
                try:
                    asyncio.set_event_loop(None)
                except Exception:
                    pass
    
    async def _arun(self, *args, **kwargs) -> str:
        """异步调用 MCP 工具"""
        try:
            # 构建参数字典
            arguments = {}
            
            # 处理位置参数
            if args:
                # 如果第一个参数是字典，直接使用（LangChain 可能这样传递）
                if len(args) == 1 and isinstance(args[0], dict):
                    arguments = args[0].copy()
                # 如果第一个参数是字符串，作为 query
                elif len(args) == 1 and isinstance(args[0], str):
                    arguments["query"] = args[0]
                # 多个位置参数
                else:
                    # 尝试将第一个参数作为 query
                    if args and args[0]:
                        arguments["query"] = str(args[0])
            
            # 合并关键字参数（优先级更高）
            arguments.update(kwargs)
            
            # 从字典中提取 query 参数（可能在不同的键下）
            query = None
            
            # 优先从 arguments 字典中查找 query（排除空字符串和 None）
            for key in ["query", "question", "text", "input", "q"]:
                if key in arguments:
                    value = arguments[key]
                    # 检查值是否有效（非 None，非空字符串）
                    if value is not None:
                        if isinstance(value, str):
                            if value.strip():  # 非空字符串
                                query = value
                                break
                        else:
                            # 非字符串类型，尝试转换
                            query = str(value).strip()
                            if query:
                                break
            
            # 如果还没找到，尝试从 args 中获取
            if not query and args:
                # 如果第一个参数是字符串，直接使用
                if len(args) == 1 and isinstance(args[0], str) and args[0].strip():
                    query = args[0]
                # 如果第一个参数是字典，尝试从中提取
                elif len(args) == 1 and isinstance(args[0], dict):
                    for key in ["query", "question", "text", "input"]:
                        if key in args[0] and args[0][key]:
                            query = args[0][key]
                            break
                # 多个参数，第一个作为 query
                elif args[0]:
                    query = str(args[0])
            
            # 验证和清理 query 参数
            if not query:
                # 记录详细的参数信息用于调试（只在日志中，不返回给 Agent）
                logger.error(
                    f"MCP 工具 {self._tool_name} 调用时 query 参数为空或无效。\n"
                    f"  - args 类型: {[type(a).__name__ for a in args]}, 值: {args}\n"
                    f"  - kwargs 键: {list(kwargs.keys())}, 值: {kwargs}\n"
                    f"  - arguments 键: {list(arguments.keys())}, 值: {arguments}\n"
                    f"  - 输入 schema: {getattr(self, '_input_schema', 'N/A')}"
                )
                # 返回简洁的错误信息，引导 Agent 重新调用工具
                return (
                    f"工具调用失败：缺少必需的查询参数。"
                    f"请使用格式: {self._tool_name}(query=\"你的查询内容\")，"
                    f"其中 query 参数不能为空，必须包含要查询的具体内容。"
                )
            
            # 确保 query 是字符串并去除空白
            if not isinstance(query, str):
                query = str(query)
            
            query = query.strip()
            if not query:
                logger.error(
                    f"MCP 工具 {self._tool_name} 调用时 query 参数为空字符串。"
                    f"参数详情: args={args}, kwargs={kwargs}, arguments={arguments}"
                )
                # 返回简洁的错误信息
                return (
                    f"工具调用失败：查询参数不能为空。"
                    f"请重新调用工具并提供具体的查询内容作为 query 参数。"
                )
            
            # 更新 arguments，确保 query 是正确的
            arguments["query"] = query
            
            logger.debug(f"MCP 工具 {self._tool_name} 调用参数: query={query[:50]}...")
            
            # 调用 MCP 工具
            result = await self._mcp_client.call_tool(
                tool_name=self._tool_name,
                arguments=arguments
            )
            
            # 提取文本内容
            text = result.get("text", "")
            if result.get("isError", False):
                logger.warning(f"MCP 工具 {self._tool_name} 返回错误: {text}")
                return f"错误: {text}"
            
            return text
            
        except Exception as e:
            logger.error(f"调用 MCP 工具 {self._tool_name} 失败: {e}", exc_info=True)
            return f"调用工具失败: {str(e)}"


class MCPToolsManager:
    """MCP 工具管理器，支持多个 MCP 服务器"""
    
    def __init__(self):
        self._clients: Dict[str, MCPClient] = {}
        self._tools_cache: Dict[str, List[BaseTool]] = {}
        self._initialized = False
    
    async def initialize(self, mcp_urls: List[str], timeout: float = 30.0):
        """
        初始化所有 MCP 服务器
        
        Args:
            mcp_urls: MCP 服务器 URL 列表
            timeout: 请求超时时间
        """
        if self._initialized:
            return
        
        for url in mcp_urls:
            url = url.strip()
            if not url:
                continue
            
            try:
                logger.info(f"正在初始化 MCP 服务器: {url}")
                client = MCPClient(base_url=url, timeout=timeout)
                await client.initialize()
                
                # 获取工具列表
                mcp_tools = await client.list_tools()
                logger.info(f"从 {url} 获取到 {len(mcp_tools)} 个工具")
                
                # 创建工具适配器
                tools = []
                for mcp_tool in mcp_tools:
                    tool_name = mcp_tool.get("name", "")
                    tool_description = mcp_tool.get("description", "")
                    tool_input_schema = mcp_tool.get("inputSchema", {})
                    
                    if not tool_name:
                        logger.warning(f"跳过无效的 MCP 工具: {mcp_tool}")
                        continue
                    
                    # 创建工具适配器
                    adapter = MCPToolAdapter(
                        name=tool_name,
                        description=tool_description,
                        mcp_client=client,
                        tool_name=tool_name,
                        input_schema=tool_input_schema  # 传递 schema 信息
                    )
                    tools.append(adapter)
                
                self._clients[url] = client
                self._tools_cache[url] = tools
                logger.info(f"成功从 {url} 创建 {len(tools)} 个工具适配器")
                
            except Exception as e:
                logger.error(f"初始化 MCP 服务器 {url} 失败: {e}", exc_info=True)
                # 继续处理其他服务器，不阻塞
        
        self._initialized = True
        total_tools = sum(len(tools) for tools in self._tools_cache.values())
        logger.info(f"MCP 工具管理器初始化完成，共 {total_tools} 个工具来自 {len(self._tools_cache)} 个服务器")
    
    def get_all_tools(self) -> List[BaseTool]:
        """
        获取所有 MCP 工具
        
        Returns:
            所有工具的列表
        """
        all_tools = []
        for tools in self._tools_cache.values():
            all_tools.extend(tools)
        return all_tools
    
    async def close(self):
        """关闭所有 MCP 客户端连接"""
        for client in self._clients.values():
            try:
                await client.close()
            except Exception as e:
                logger.warning(f"关闭 MCP 客户端失败: {e}")


# 全局 MCP 工具管理器实例
_mcp_manager: Optional[MCPToolsManager] = None


def get_mcp_manager() -> MCPToolsManager:
    """获取全局 MCP 工具管理器实例"""
    global _mcp_manager
    if _mcp_manager is None:
        _mcp_manager = MCPToolsManager()
    return _mcp_manager


async def create_mcp_tools(
    mcp_base_urls: Optional[List[str]] = None,
    timeout: float = 30.0
) -> List[BaseTool]:
    """
    从 MCP 服务器创建 LangChain 工具列表（支持多个服务器）
    
    Args:
        mcp_base_urls: MCP 服务器 URL 列表，如果为 None 则从环境变量读取
        timeout: 请求超时时间
        
    Returns:
        LangChain 工具列表
    """
    # 如果没有提供 URL 列表，从环境变量读取
    if mcp_base_urls is None:
        # 默认 URL：优先使用容器名（Docker 环境）
        # 如果环境变量未设置，使用容器名作为默认值
        default_url = "http://signlanguage-rag-mcp:8001"
        mcp_urls_str = os.getenv(
            "MCP_BASE_URLS", 
            os.getenv("MCP_BASE_URL", default_url)
        )
        # 支持逗号分隔的多个 URL（可以配置多个 URL 作为备选）
        mcp_base_urls = [url.strip() for url in mcp_urls_str.split(",") if url.strip()]
        
        logger.info(f"MCP 服务器 URL 配置: {mcp_base_urls}")
    
    if not mcp_base_urls:
        logger.warning("未配置 MCP 服务器 URL")
        return []
    
    # 获取管理器并初始化
    manager = get_mcp_manager()
    await manager.initialize(mcp_base_urls, timeout)
    
    return manager.get_all_tools()

