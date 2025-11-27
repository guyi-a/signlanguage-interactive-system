"""
测试AI对话API接口
"""
import requests
import json
import time
import sys

BASE_URL = "http://localhost:8000"


def test_create_session():
    """测试创建会话接口"""
    print("=" * 50)
    print("测试：创建会话")
    print("=" * 50)
    
    url = f"{BASE_URL}/api/dialogue/session"
    response = requests.post(url, json={})
    
    print(f"状态码: {response.status_code}")
    print(f"响应: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
    
    if response.status_code == 200:
        data = response.json()
        if data.get("status") == "success":
            chat_id = data.get("chat_id")
            print(f"✓ 会话创建成功，chat_id: {chat_id}")
            return chat_id
    
    print("✗ 会话创建失败")
    return None


def test_invoke(chat_id, message):
    """测试非流式对话接口"""
    print("\n" + "=" * 50)
    print(f"测试：非流式对话 (chat_id: {chat_id})")
    print(f"消息: {message}")
    print("=" * 50)
    
    url = f"{BASE_URL}/api/dialogue/invoke"
    payload = {
        "message": message,
        "chat_id": chat_id
    }
    
    start_time = time.time()
    response = requests.post(url, json=payload)
    elapsed_time = time.time() - start_time
    
    print(f"状态码: {response.status_code}")
    print(f"耗时: {elapsed_time:.2f}秒")
    
    if response.status_code == 200:
        data = response.json()
        print(f"响应: {json.dumps(data, indent=2, ensure_ascii=False)}")
        
        if data.get("status") == "success":
            ai_reply = data.get("ai_reply")
            print(f"\n✓ AI回复: {ai_reply}")
            return True
        else:
            print(f"\n✗ 错误: {data.get('message')}")
            return False
    else:
        print(f"✗ 请求失败: {response.text}")
        return False


def test_stream(chat_id, message):
    """测试流式对话接口"""
    print("\n" + "=" * 50)
    print(f"测试：流式对话 (chat_id: {chat_id})")
    print(f"消息: {message}")
    print("=" * 50)
    
    url = f"{BASE_URL}/api/dialogue/stream"
    payload = {
        "message": message,
        "chat_id": chat_id
    }
    
    start_time = time.time()
    response = requests.post(url, json=payload, stream=True)
    elapsed_time = time.time() - start_time
    
    print(f"状态码: {response.status_code}")
    
    if response.status_code == 200:
        print("开始接收流式数据...\n")
        full_reply = ""
        chunk_count = 0
        
        for line in response.iter_lines():
            if line:
                line_str = line.decode('utf-8')
                if line_str.startswith('data: '):
                    data_str = line_str[6:].strip()
                    if data_str:
                        try:
                            data = json.loads(data_str)
                            status = data.get("status")
                            
                            if status == "streaming":
                                content = data.get("content", "")
                                full_reply += content
                                chunk_count += 1
                                # 实时打印接收到的内容
                                print(content, end='', flush=True)
                            
                            elif status == "done":
                                print(f"\n\n✓ 流式完成")
                                print(f"接收到的chunk数量: {chunk_count}")
                                print(f"完整回复: {full_reply}")
                                if data.get("chat_id"):
                                    print(f"返回的chat_id: {data.get('chat_id')}")
                                return True
                            
                            elif status == "error":
                                error_msg = data.get("content", "未知错误")
                                print(f"\n✗ 错误: {error_msg}")
                                return False
                        
                        except json.JSONDecodeError as e:
                            print(f"\n⚠ JSON解析错误: {e}, 原始数据: {data_str}")
        
        print(f"\n✓ 流式接收完成，总chunk数: {chunk_count}")
        print(f"完整回复: {full_reply}")
        return True
    else:
        print(f"✗ 请求失败: {response.text}")
        return False


def test_error_cases():
    """测试错误情况"""
    print("\n" + "=" * 50)
    print("测试：错误情况")
    print("=" * 50)
    
    # 测试1: 没有chat_id的情况
    print("\n1. 测试没有chat_id的情况:")
    url = f"{BASE_URL}/api/dialogue/invoke"
    payload = {
        "message": "测试消息",
        # 不提供chat_id
    }
    response = requests.post(url, json=payload)
    print(f"   状态码: {response.status_code}")
    print(f"   响应: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
    
    # 测试2: 空消息
    print("\n2. 测试空消息:")
    chat_id = test_create_session()
    if chat_id:
        payload = {
            "message": "",
            "chat_id": chat_id
        }
        response = requests.post(url, json=payload)
        print(f"   状态码: {response.status_code}")
        print(f"   响应: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")


def main():
    """主测试函数"""
    print("\n" + "=" * 50)
    print("AI对话API测试")
    print("=" * 50)
    
    # 1. 创建会话
    chat_id = test_create_session()
    if not chat_id:
        print("\n✗ 无法创建会话，测试终止")
        return
    
    # 2. 测试非流式对话
    test_invoke(chat_id, "你好，请介绍一下你自己")
    
    # 等待一下
    time.sleep(1)
    
    # 3. 测试流式对话
    test_stream(chat_id, "请用一句话告诉我什么是手语")
    
    # 等待一下
    time.sleep(1)
    
    # 4. 测试多轮对话（验证chat_id是否保持）
    print("\n" + "=" * 50)
    print("测试：多轮对话（验证会话连续性）")
    print("=" * 50)
    
    test_invoke(chat_id, "我刚才问了什么？")
    
    # 5. 测试错误情况
    test_error_cases()
    
    print("\n" + "=" * 50)
    print("测试完成")
    print("=" * 50)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n测试被用户中断")
        sys.exit(0)
    except Exception as e:
        print(f"\n✗ 测试过程中出现错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

