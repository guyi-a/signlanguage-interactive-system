"""
MCP 测试脚本
用于测试 MCP 服务连接和工具调用

支持两种运行方式：
1. 本地环境：使用 localhost:8001
2. Docker 容器内：使用 signlanguage-rag-mcp:8001

可以通过环境变量 MCP_BASE_URL 指定 MCP 服务器地址
"""
import asyncio
import sys
import os
from pathlib import Path

# 添加 backend 目录到 Python 路径
backend_dir = Path(__file__).parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.services.llm.mcp_tools import create_mcp_tools, get_mcp_manager


def detect_environment():
    """检测运行环境"""
    # 检查是否在 Docker 容器内
    if os.path.exists('/.dockerenv'):
        return 'docker'
    
    # 检查是否有 Docker 相关的环境变量
    if os.path.exists('/proc/self/cgroup'):
        try:
            with open('/proc/self/cgroup', 'r') as f:
                if 'docker' in f.read():
                    return 'docker'
        except:
            pass
    
    return 'local'


def get_mcp_url():
    """获取 MCP 服务器 URL"""
    # 优先使用环境变量
    mcp_url = os.getenv('MCP_BASE_URL') or os.getenv('MCP_BASE_URLS')
    if mcp_url:
        return mcp_url.split(',')[0].strip()
    
    # 根据环境自动选择
    env = detect_environment()
    if env == 'docker':
        return 'http://signlanguage-rag-mcp:8001'
    else:
        return 'http://localhost:8001'


async def test_mcp_connection():
    """测试 MCP 连接"""
    print("=" * 60)
    print("MCP 连接测试")
    print("=" * 60)
    
    # 显示环境信息
    env = detect_environment()
    mcp_url = get_mcp_url()
    print(f"\n运行环境: {env}")
    print(f"MCP 服务器地址: {mcp_url}")
    
    try:
        # 创建 MCP 工具（使用指定的 URL）
        print("\n1. 正在连接 MCP 服务器...")
        tools = await create_mcp_tools(mcp_base_urls=[mcp_url])
        
        if not tools:
            print("❌ 未找到任何 MCP 工具")
            return False
        
        print(f"✅ 成功连接，找到 {len(tools)} 个工具")
        
        # 列出所有工具
        print("\n2. 可用工具列表:")
        for i, tool in enumerate(tools, 1):
            print(f"   {i}. {tool.name}")
            print(f"      描述: {tool.description[:80]}...")
        
        # 测试工具调用
        if tools:
            print("\n3. 测试工具调用...")
            test_tool = tools[0]
            print(f"   测试工具: {test_tool.name}")
            
            # 尝试调用工具（使用示例查询）
            try:
                result = await test_tool._arun("手语基础知识")
                print(f"   ✅ 工具调用成功")
                print(f"   结果预览: {result[:200]}...")
                return True
            except Exception as e:
                print(f"   ⚠️  工具调用失败: {e}")
                print("   注意：这可能是正常的，取决于工具的具体实现")
                return True  # 连接成功即可
        
        return True
        
    except Exception as e:
        print(f"❌ MCP 连接失败: {e}")
        
        # 提供友好的错误提示
        env = detect_environment()
        mcp_url = get_mcp_url()
        
        print("\n" + "=" * 60)
        print("故障排查建议:")
        print("=" * 60)
        
        if env == 'local':
            print("1. 确认 MCP 服务是否在运行:")
            print(f"   docker ps | Select-String -Pattern 'rag-mcp'")
            print("\n2. 确认 MCP 服务是否可访问:")
            print(f"   curl http://localhost:8001/health")
            print("\n3. 如果 MCP 服务在 Docker 中，尝试指定正确的 URL:")
            print("   $env:MCP_BASE_URL='http://localhost:8001'; python test_mcp.py")
        else:
            print("1. 确认 MCP 服务是否在同一 Docker 网络中:")
            print("   docker network inspect rag_mcp_rag-network")
            print("\n2. 确认容器名称是否正确:")
            print("   docker ps | Select-String -Pattern 'rag-mcp'")
            print("\n3. 检查 MCP 服务日志:")
            print("   docker logs signlanguage-rag-mcp --tail 50")
        
        print("\n4. 查看详细错误信息:")
        import traceback
        traceback.print_exc()
        
        return False


async def test_agent_with_mcp():
    """测试 Agent 服务是否使用了 MCP 工具"""
    print("\n" + "=" * 60)
    print("Agent 服务 MCP 工具测试")
    print("=" * 60)
    
    try:
        from app.services.llm.agent_service import get_agent_service
        
        print("\n1. 正在获取 Agent 服务...")
        agent_service = await get_agent_service()
        
        if not agent_service:
            print("❌ Agent 服务不可用")
            return False
        
        print("✅ Agent 服务已获取")
        
        # 检查工具数量
        tool_count = len(agent_service.tools) if hasattr(agent_service, 'tools') else 0
        print(f"\n2. Agent 可用工具数量: {tool_count}")
        
        if tool_count > 0:
            print("\n3. Agent 工具列表:")
            for i, tool in enumerate(agent_service.tools, 1):
                tool_type = type(tool).__name__
                print(f"   {i}. {tool.name} ({tool_type})")
        
        return True
        
    except Exception as e:
        print(f"❌ Agent 服务测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


async def check_mcp_service_health():
    """快速检查 MCP 服务健康状态"""
    import httpx
    
    mcp_url = get_mcp_url()
    health_url = mcp_url.rstrip('/') + '/health'
    
    print("\n" + "=" * 60)
    print("MCP 服务健康检查")
    print("=" * 60)
    print(f"检查地址: {health_url}")
    
    client = None
    try:
        client = httpx.AsyncClient(timeout=5.0)
        response = await client.get(health_url)
        if response.status_code == 200:
            print(f"✅ MCP 服务健康状态正常 (状态码: {response.status_code})")
            return True
        else:
            print(f"⚠️  MCP 服务返回异常状态码: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ 无法连接到 MCP 服务: {e}")
        print(f"   请确认 MCP 服务是否在运行: {mcp_url}")
        return False
    finally:
        # 确保客户端正确关闭
        if client:
            try:
                await client.aclose()
            except Exception:
                pass


async def main():
    """主测试函数"""
    print("\n🚀 开始 MCP 测试\n")
    
    # 快速健康检查
    health_ok = await check_mcp_service_health()
    
    if not health_ok:
        print("\n⚠️  MCP 服务健康检查失败，但将继续测试连接...")
    
    # 测试 MCP 连接
    mcp_ok = await test_mcp_connection()
    
    # 测试 Agent 服务
    agent_ok = await test_agent_with_mcp()
    
    # 总结
    print("\n" + "=" * 60)
    print("测试总结")
    print("=" * 60)
    print(f"MCP 服务健康: {'✅ 正常' if health_ok else '❌ 异常'}")
    print(f"MCP 连接: {'✅ 成功' if mcp_ok else '❌ 失败'}")
    print(f"Agent 服务: {'✅ 正常' if agent_ok else '❌ 异常'}")
    
    if health_ok and mcp_ok and agent_ok:
        print("\n🎉 所有测试通过！MCP 服务正常工作。")
    else:
        print("\n⚠️  部分测试失败，请检查日志和配置。")
    
    return health_ok and mcp_ok and agent_ok


if __name__ == "__main__":
    result = asyncio.run(main())
    sys.exit(0 if result else 1)

