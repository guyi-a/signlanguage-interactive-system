"""
LLM工厂类 - 统一创建和管理LLM实例
"""
import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

load_dotenv()


def get_llm() -> ChatOpenAI:
    """
    获取LLM实例（使用固定模型名称）
    
    Returns:
        LLM实例
    """
    model = os.getenv("LLM_MODEL", "")
    base_url = os.getenv("LLM_BASE_URL", "")
    api_key = os.getenv("DASHSCOPE_API_KEY", "")
    
    return ChatOpenAI(
        temperature=0.3,
        max_tokens=50000,
        timeout=None,
        max_retries=2,
        base_url=base_url,
        api_key=api_key,
        model=model
    )

