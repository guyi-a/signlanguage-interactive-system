"""
Agent服务 - 使用LangChain create_agent封装大模型Agent
支持异步和流式调用
"""
import logging
import os
from typing import List, Dict, Optional, AsyncIterator, Any
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage, BaseMessage
from langchain_core.tools import BaseTool
# AgentExecutor 在使用时导入

logger = logging.getLogger(__name__)

# MCP 配置
MCP_ENABLED = os.getenv("MCP_ENABLED", "true").lower() == "true"
MCP_TIMEOUT = float(os.getenv("MCP_TIMEOUT", "30.0"))


class AgentService:
    """Agent服务类 - 封装LangChain Agent调用"""
    
    def __init__(self, tools: Optional[List[BaseTool]] = None, system_prompt: Optional[str] = None):
        """
        初始化Agent服务
        
        Args:
            tools: Agent可用的工具列表
            system_prompt: 系统提示词，如果为None则使用默认提示词
        """
        from app.services.llm.llm_factory import get_llm
        
        self.llm = get_llm()
        self.tools = tools or []
        self.system_prompt = system_prompt or """你是友好的手语学习助手，规则如下：
1. 回复简洁明了，适合手语交流场景；
2. 语气亲切，对学习者多鼓励；
3. 如果用户询问手语相关问题，主动使用可用的工具查询准确信息；
4. 使用工具时，必须提供具体的查询内容作为 query 参数，query 参数不能为空或空白；
5. 从用户的问题中提取关键查询内容，作为工具的 query 参数；
6. 结合工具查询结果和你的知识，提供实用、准确的建议和指导；
7. 如果用户做错了手势，给出友好的修正建议；
8. 优先使用工具获取最新、最准确的手语知识，而不是仅凭记忆回答。"""
        
        # 创建Agent
        self.agent = self._create_agent()
        
        logger.info(f"✓ Agent服务已初始化，工具数量: {len(self.tools)}")
    
    def _create_agent(self):
        """
        使用create_agent创建Agent
        
        Returns:
            编译后的Agent图
        """
        try:
            from langchain.agents import create_agent
            
            # create_agent 返回编译后的图，可以直接使用
            agent_graph = create_agent(
                model=self.llm,
                tools=self.tools,
                system_prompt=self.system_prompt,
            )
            return agent_graph
            
        except Exception as e:
            logger.error(f"创建Agent失败: {e}", exc_info=True)
            return None
    
    def _convert_messages(self, messages: List[Dict]) -> tuple[List[BaseMessage], str]:
        """
        将消息字典列表转换为LangChain格式，并提取最后一条用户消息
        
        Args:
            messages: 消息列表，格式: [{"role": "user", "content": "..."}, ...]
            
        Returns:
            (chat_history, current_input) 元组
        """
        chat_history = []
        current_input = ""
        
        # 转换历史消息（不包括最后一条用户消息）
        for msg in messages[:-1]:
            role = msg.get("role", "")
            content = msg.get("content", "")
            
            if role == "system":
                # 系统消息已经在prompt中，这里可以跳过或添加到历史
                pass
            elif role == "user":
                chat_history.append(HumanMessage(content=content))
            elif role == "assistant":
                chat_history.append(AIMessage(content=content))
        
        # 提取最后一条用户消息作为当前输入
        if messages:
            last_msg = messages[-1]
            if last_msg.get("role") == "user":
                current_input = last_msg.get("content", "")
        
        return chat_history, current_input
    
    async def ainvoke(self, messages: List[Dict], **kwargs: Any) -> str:
        """
        异步非流式调用Agent
        
        Args:
            messages: 消息列表，格式: [{"role": "user", "content": "..."}, ...]
            **kwargs: 其他参数，会传递给Agent
            
        Returns:
            Agent回复文本
        """
        if not self.agent:
            return "抱歉，Agent服务暂不可用，请检查配置。"
        
        try:
            # 转换消息格式为 LangChain 格式
            langchain_messages = []
            for msg in messages:
                role = msg.get("role", "")
                content = msg.get("content", "")
                if role == "system":
                    langchain_messages.append(SystemMessage(content=content))
                elif role == "user":
                    langchain_messages.append(HumanMessage(content=content))
                elif role == "assistant":
                    langchain_messages.append(AIMessage(content=content))
            
            if not langchain_messages:
                return "请输入您的问题。"
            
            # 准备输入 - LangChain 1.0+ 使用 messages 作为输入
            agent_input = {"messages": langchain_messages}
            agent_input.update(kwargs)
            
            # 异步调用Agent
            result = await self.agent.ainvoke(agent_input)
            
            # 提取回复内容
            if isinstance(result, dict):
                # LangChain 1.0+ 返回 messages 列表
                if "messages" in result:
                    messages_list = result["messages"]
                    # 获取最后一条 AI 消息
                    for msg in reversed(messages_list):
                        if isinstance(msg, AIMessage):
                            return msg.content.strip() if msg.content else ""
                # 兼容旧格式
                output = result.get("output", "")
                if output:
                    return output.strip()
                return str(result).strip()
            elif isinstance(result, str):
                return result.strip()
            else:
                return str(result).strip()
                
        except Exception as e:
            logger.error(f"Agent调用失败: {e}", exc_info=True)
            return f"抱歉，对话过程中出现错误：{str(e)}"
    
    async def stream(self, messages: List[Dict], **kwargs: Any) -> AsyncIterator[str]:
        """
        流式调用Agent
        
        Args:
            messages: 消息列表，格式: [{"role": "user", "content": "..."}, ...]
            **kwargs: 其他参数，会传递给Agent
            
        Yields:
            Agent回复的文本片段（逐字或逐词）
        """
        if not self.agent:
            yield "抱歉，Agent服务暂不可用，请检查配置。"
            return
        
        try:
            # 转换消息格式为 LangChain 格式
            langchain_messages = []
            for msg in messages:
                role = msg.get("role", "")
                content = msg.get("content", "")
                if role == "system":
                    langchain_messages.append(SystemMessage(content=content))
                elif role == "user":
                    langchain_messages.append(HumanMessage(content=content))
                elif role == "assistant":
                    langchain_messages.append(AIMessage(content=content))
            
            if not langchain_messages:
                yield "请输入您的问题。"
                return
            
            # 准备输入 - LangChain 1.0+ 使用 messages 作为输入
            agent_input = {"messages": langchain_messages}
            agent_input.update(kwargs)
            
            # 流式调用Agent
            full_output = ""
            async for chunk in self.agent.astream(agent_input, stream_mode="messages"):
                # 处理元组格式 (AIMessage, metadata)
                if isinstance(chunk, tuple) and len(chunk) > 0:
                    chunk = chunk[0]  # 取第一个元素（AIMessage）
                
                # 处理 AIMessage 对象
                if isinstance(chunk, AIMessage):
                    if chunk.content and isinstance(chunk.content, str):
                        content = chunk.content
                        # 提取新增的内容
                        if len(content) > len(full_output):
                            new_content = content[len(full_output):]
                            full_output = content
                            yield new_content
                # 处理字典格式
                elif isinstance(chunk, dict):
                    # 检查是否有messages键（LangChain格式）
                    if "messages" in chunk:
                        for msg in chunk["messages"]:
                            if isinstance(msg, AIMessage) and msg.content:
                                content = msg.content
                                if isinstance(content, str):
                                    # 提取新增的内容
                                    if len(content) > len(full_output):
                                        new_content = content[len(full_output):]
                                        full_output = content
                                        yield new_content
                    # 兼容旧格式
                    elif "output" in chunk:
                        output = chunk["output"]
                        if isinstance(output, str) and len(output) > len(full_output):
                            new_content = output[len(full_output):]
                            full_output = output
                            yield new_content
                # 处理字符串
                elif isinstance(chunk, str):
                    if len(chunk) > len(full_output):
                        new_content = chunk[len(full_output):]
                        full_output = chunk
                        yield new_content
                # 处理其他Message对象
                elif hasattr(chunk, "content"):
                    content = chunk.content
                    if isinstance(content, str) and len(content) > len(full_output):
                        new_content = content[len(full_output):]
                        full_output = content
                        yield new_content
                        
        except Exception as e:
            logger.error(f"Agent流式调用失败: {e}", exc_info=True)
            yield f"抱歉，对话过程中出现错误：{str(e)}"
    
    def is_available(self) -> bool:
        """检查Agent服务是否可用"""
        return self.agent is not None
    
    def add_tool(self, tool: BaseTool):
        """
        动态添加工具（需要重新创建Agent）
        
        Args:
            tool: 要添加的工具
        """
        if tool not in self.tools:
            self.tools.append(tool)
            # 重新创建Agent
            self.agent = self._create_agent()
            logger.info(f"已添加工具: {tool.name}")


# 全局单例
_agent_service_instance: Optional[AgentService] = None
_agent_service_tools: Optional[List[BaseTool]] = None


async def _load_all_tools(custom_tools: Optional[List[BaseTool]] = None) -> List[BaseTool]:
    """
    加载所有工具（包括自定义工具和 MCP 工具）
    
    Args:
        custom_tools: 自定义工具列表
    
    Returns:
        所有工具的列表
    """
    tools = list(custom_tools) if custom_tools else []
    
    # 如果启用了 MCP，自动加载 MCP 工具
    if MCP_ENABLED:
        try:
            from app.services.llm.mcp_tools import create_mcp_tools
            mcp_tools = await create_mcp_tools(timeout=MCP_TIMEOUT)
            tools.extend(mcp_tools)
            logger.info(f"自动加载了 {len(mcp_tools)} 个 MCP 工具")
        except Exception as e:
            logger.warning(f"加载 MCP 工具失败: {e}，将使用无 MCP 工具模式")
    
    return tools


async def get_agent_service(tools: Optional[List[BaseTool]] = None, system_prompt: Optional[str] = None) -> AgentService:
    """
    获取Agent服务单例（异步，会自动加载 MCP 工具）
    
    Args:
        tools: Agent可用的自定义工具列表，如果提供且与当前实例不同，会重新创建
        system_prompt: 系统提示词，仅在首次创建时生效
    
    Returns:
        AgentService实例
    """
    global _agent_service_instance, _agent_service_tools
    
    # 加载所有工具（包括 MCP 工具）
    all_tools = await _load_all_tools(tools)
    
    # 如果工具列表发生变化，重新创建实例
    if _agent_service_instance is None or all_tools != _agent_service_tools:
        _agent_service_instance = AgentService(tools=all_tools, system_prompt=system_prompt)
        _agent_service_tools = all_tools
    
    return _agent_service_instance

