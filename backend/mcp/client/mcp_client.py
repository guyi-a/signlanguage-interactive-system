"""
MCP 客户端实现
支持连接到 MCP 服务器并调用工具
"""
import json
import logging
from typing import Dict, List, Optional, Any, Union
from urllib.parse import urljoin

import httpx

logger = logging.getLogger(__name__)


class MCPClient:
    """
    MCP 客户端
    
    用于连接 MCP 服务器并调用其提供的工具
    """
    
    def __init__(
        self,
        base_url: str,
        timeout: float = 30.0,
        headers: Optional[Dict[str, str]] = None
    ):
        """
        初始化 MCP 客户端
        
        Args:
            base_url: MCP 服务器的基础 URL（例如：http://localhost:8001）
            timeout: 请求超时时间（秒）
            headers: 额外的 HTTP 请求头
        """
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout
        self.headers = headers or {}
        
        # 默认请求头
        self.headers.setdefault('Content-Type', 'application/json')
        
        # 初始化状态
        self._initialized = False
        self._server_info: Optional[Dict[str, Any]] = None
        self._tools: List[Dict[str, Any]] = []
        
        # 创建 HTTP 客户端
        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=self.timeout,
            headers=self.headers
        )
    
    async def __aenter__(self):
        """异步上下文管理器入口"""
        await self.initialize()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        await self.close()
    
    async def close(self):
        """关闭客户端连接"""
        await self._client.aclose()
    
    async def _request(
        self,
        method: str,
        params: Optional[Dict[str, Any]] = None,
        request_id: Optional[Union[str, int]] = None
    ) -> Dict[str, Any]:
        """
        发送 JSON-RPC 2.0 请求
        
        Args:
            method: 方法名（例如：initialize, tools/list, tools/call）
            params: 方法参数
            request_id: 请求 ID（可选，自动生成）
            
        Returns:
            响应结果
            
        Raises:
            Exception: 请求失败或返回错误
        """
        if request_id is None:
            import time
            request_id = int(time.time() * 1000)
        
        payload = {
            "jsonrpc": "2.0",
            "method": method,
            "id": request_id
        }
        
        if params is not None:
            payload["params"] = params
        
        try:
            logger.debug(f"发送 MCP 请求: {method} to {self.base_url}")
            response = await self._client.post("/", json=payload)
            response.raise_for_status()
            
            result = response.json()
            
            # 检查 JSON-RPC 错误
            if "error" in result:
                error = result["error"]
                error_msg = error.get("message", "Unknown error")
                error_code = error.get("code", -1)
                error_data = error.get("data", "")
                
                raise RuntimeError(
                    f"MCP 服务器错误 [{error_code}]: {error_msg}"
                    + (f" - {error_data}" if error_data else "")
                )
            
            if "result" not in result:
                raise ValueError(f"无效的 MCP 响应: 缺少 result 字段")
            
            return result["result"]
            
        except httpx.HTTPError as e:
            raise RuntimeError(f"HTTP 请求失败: {str(e)}")
        except json.JSONDecodeError as e:
            raise ValueError(f"响应解析失败: {str(e)}")
        except Exception as e:
            raise RuntimeError(f"未知错误: {str(e)}")
    
    async def initialize(self) -> Dict[str, Any]:
        """
        初始化 MCP 连接
        
        Returns:
            服务器信息
        """
        if self._initialized:
            return self._server_info or {}
        
        try:
            result = await self._request("initialize", params={})
            self._server_info = result.get("serverInfo", {})
            self._initialized = True
            
            logger.info(f"MCP 客户端已初始化: {self._server_info.get('name', 'Unknown')}")
            return result
            
        except Exception as e:
            logger.error(f"初始化 MCP 连接失败: {e}")
            raise
    
    async def list_tools(self, refresh: bool = False) -> List[Dict[str, Any]]:
        """
        获取可用工具列表
        
        Args:
            refresh: 是否强制刷新（默认使用缓存）
            
        Returns:
            工具列表
        """
        if not self._initialized:
            await self.initialize()
        
        if not refresh and self._tools:
            return self._tools
        
        try:
            result = await self._request("tools/list")
            self._tools = result.get("tools", [])
            
            logger.info(f"获取到 {len(self._tools)} 个工具")
            return self._tools
            
        except Exception as e:
            logger.error(f"获取工具列表失败: {e}")
            raise
    
    async def call_tool(
        self,
        tool_name: str,
        arguments: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        调用 MCP 工具
        
        Args:
            tool_name: 工具名称
            arguments: 工具参数
            
        Returns:
            工具调用结果
        """
        if not self._initialized:
            await self.initialize()
        
        if arguments is None:
            arguments = {}
        
        try:
            result = await self._request(
                "tools/call",
                params={
                    "name": tool_name,
                    "arguments": arguments
                }
            )
            
            # 提取内容
            content = result.get("content", [])
            is_error = result.get("isError", False)
            metadata = result.get("metadata", {})
            
            # 组合文本内容
            text_content = []
            for item in content:
                if item.get("type") == "text":
                    text_content.append(item.get("text", ""))
            
            return {
                "text": "\n".join(text_content),
                "isError": is_error,
                "metadata": metadata,
                "raw": result
            }
            
        except Exception as e:
            logger.error(f"调用工具 {tool_name} 失败: {e}")
            raise
    
    async def health_check(self) -> Dict[str, Any]:
        """
        健康检查（如果服务器支持）
        
        Returns:
            健康状态
        """
        try:
            response = await self._client.get("/health")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.warning(f"健康检查失败: {e}")
            return {"status": "unknown", "error": str(e)}
    
    def get_tool_info(self, tool_name: str) -> Optional[Dict[str, Any]]:
        """
        获取工具信息（从缓存）
        
        Args:
            tool_name: 工具名称
            
        Returns:
            工具信息，如果不存在返回 None
        """
        for tool in self._tools:
            if tool.get("name") == tool_name:
                return tool
        return None
    
    async def get_server_info(self) -> Dict[str, Any]:
        """
        获取服务器信息
        
        Returns:
            服务器信息
        """
        if not self._initialized:
            await self.initialize()
        
        return self._server_info or {}


# ==================== 便捷函数 ====================

async def create_client(
    base_url: str,
    timeout: float = 30.0,
    auto_initialize: bool = True
) -> MCPClient:
    """
    创建并初始化 MCP 客户端
    
    Args:
        base_url: MCP 服务器的基础 URL
        timeout: 请求超时时间
        auto_initialize: 是否自动初始化
        
    Returns:
        MCP 客户端实例
    """
    client = MCPClient(base_url=base_url, timeout=timeout)
    
    if auto_initialize:
        await client.initialize()
    
    return client

