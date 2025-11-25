# AI对话+RAG极简实现方案（贴合项目技术栈，零复杂开发）

## 核心思路

**用LangChain封装大模型API+RAG检索，结合Redis缓存对话历史，嵌入Langgraph工作流作为独立节点**——无需训练大模型，仅需配置API密钥+简单知识库搭建，即可实现"结合手语专业知识+对话记忆"的AI对话，让AI从"通用助手"变成"手语专属助手"。

---

## 一、核心设计原则（简单优先，聚焦实用）

### 1.1 不训练模型

直接调用成熟大模型API（通义千问/OpenAI/讯飞星火），RAG仅做"知识检索"，不涉及复杂模型训练。

### 1.2 知识库极简

搭建"结构化+非结构化"轻量知识库，无需海量数据，5-10条核心知识即可启动。

### 1.3 流程一体化

RAG检索作为AI对话的前置步骤，检索结果自动传入AI，无需手动干预。

### 1.4 节点化集成

Langgraph中串联"RAG检索节点→AI对话节点"，流程清晰，易调试。

---

## 二、分步骤实现方案（全程无复杂代码）

### 步骤1：前置准备（知识库搭建+依赖安装）

#### 1.1 搭建轻量手语知识库（RAG核心）

无需复杂数据库操作，初期用"本地JSON+简单文本"搭建，后续可迁移到MySQL+Chroma。

##### 结构化知识（JSON文件：`sign_structured_kb.json`）

存储手语词汇的标准动作、场景等：

```json
{
  "hello": {
    "action_desc": "手掌伸直，掌心朝向对方，轻轻摆动",
    "scene": "日常问候、见面打招呼",
    "common_error": "掌心朝下、手指弯曲"
  },
  "thank_you": {
    "action_desc": "掌心向上，四指并拢，轻轻点头",
    "scene": "表达感谢、回应帮助",
    "common_error": "手指分开、掌心朝下"
  },
  "goodbye": {
    "action_desc": "手掌伸直，掌心朝向对方，左右挥手",
    "scene": "告别、离开时使用",
    "common_error": "挥手幅度太大、手指弯曲"
  },
  "i": {
    "action_desc": "食指指向自己胸口",
    "scene": "表示自己、第一人称",
    "common_error": "指向位置不准确"
  },
  "want": {
    "action_desc": "手掌向上，向前伸出",
    "scene": "表达需求、想要",
    "common_error": "手掌方向错误"
  }
}
```

##### 非结构化知识（文本文件：`sign_unstructured_kb.txt`）

存储学习技巧、常见问题：

```txt
新手学习手语建议：先练单个手势的标准动作，再练习连续拼接

手语"OK"的多场景含义：日常交流表示"好的"，工作场景表示"完成"

手势不标准怎么办？先对照标准动作调整关键点，再重复练习10-20次

手语学习常见误区：动作幅度过大、手指不够灵活、节奏过快

如何提高手语识别准确率：保持手势稳定、光线充足、背景简洁

手语对话技巧：每个手势要清晰完整，不要急于做下一个动作

手语与口语的区别：手语更注重空间位置和动作轨迹，口语更注重声音

手语学习进度建议：每天练习30分钟，先掌握10个基础手势，再逐步扩展
```

#### 1.2 安装依赖（仅1行）

```bash
pip install langchain langchain-community dashscope redis numpy faiss-cpu
```

**注意**：
- `faiss-cpu`：本地向量库（无需部署）
- `dashscope`：通义千问SDK
- `langchain-community`：LangChain社区集成

---

### 步骤2：LangChain封装RAG检索（核心检索逻辑）

用LangChain实现"结构化+非结构化"知识的混合检索，无需复杂向量数据库，初期用本地文件检索（后续可无缝迁移到Chroma）。

#### RAG检索代码（极简版）

```python
import json
from pathlib import Path
from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import CharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import DashScopeEmbeddings

class RAGService:
    """RAG检索服务（极简版）"""
    def __init__(self, api_key: str, kb_dir: str = "knowledge_base"):
        self.kb_dir = Path(kb_dir)
        self.kb_dir.mkdir(exist_ok=True)
        
        # 初始化Embedding（通义千问开源Embedding，免费易用）
        self.embedding = DashScopeEmbeddings(
            model="text-embedding-v1",
            api_key=api_key  # 同大模型API密钥，无需额外申请
        )
        
        # 加载结构化知识
        self.structured_kb = self._load_structured_kb()
        
        # 初始化向量库
        self.vector_db = self._init_vector_db()
    
    def _load_structured_kb(self) -> dict:
        """加载结构化知识（JSON文件）"""
        kb_file = self.kb_dir / "sign_structured_kb.json"
        if kb_file.exists():
            with open(kb_file, "r", encoding="utf-8") as f:
                return json.load(f)
        return {}
    
    def _init_vector_db(self):
        """初始化向量库（非结构化知识）"""
        txt_file = self.kb_dir / "sign_unstructured_kb.txt"
        faiss_dir = self.kb_dir / "faiss_db"
        
        if faiss_dir.exists() and (faiss_dir / "index.faiss").exists():
            # 直接加载已有向量库
            return FAISS.load_local(
                str(faiss_dir),
                self.embedding,
                allow_dangerous_deserialization=True
            )
        
        # 首次构建向量库
        if txt_file.exists():
            loader = TextLoader(str(txt_file), encoding="utf-8")
            documents = loader.load()
            
            # 文本分割（适配检索）
            text_splitter = CharacterTextSplitter(
                chunk_size=200,
                chunk_overlap=20,
                separator="\n"
            )
            split_docs = text_splitter.split_documents(documents)
            
            # 构建向量库
            vector_db = FAISS.from_documents(split_docs, self.embedding)
            vector_db.save_local(str(faiss_dir))
            return vector_db
        
        return None
    
    def retrieve(self, query: str, sign_name: str = "") -> str:
        """
        RAG检索核心函数
        
        Args:
            query: 检索关键词（如"谢谢 动作规范""OK 含义"）
            sign_name: 识别到的手语名称（如"thank_you"，可选）
        
        Returns:
            拼接后的检索结果（供AI参考）
        """
        results = []
        
        # 第一步：检索结构化知识（JSON中的动作规范、场景）
        if sign_name and sign_name in self.structured_kb:
            sign_info = self.structured_kb[sign_name]
            structured_text = (
                f"手语「{sign_name}」的标准动作：{sign_info['action_desc']}；"
                f"适用场景：{sign_info['scene']}；"
                f"常见错误：{sign_info['common_error']}"
            )
            results.append(structured_text)
        
        # 第二步：检索非结构化知识（文本文件中的学习技巧、常见问题）
        if self.vector_db:
            retriever = self.vector_db.as_retriever(search_kwargs={"k": 2})  # 最多返回2条
            unstructured_docs = retriever.get_relevant_documents(query)
            for doc in unstructured_docs:
                results.append(doc.page_content)
        
        # 第三步：拼接检索结果（去重+简洁化）
        all_results = "\n".join(results).strip()
        return all_results if all_results else "暂无相关手语知识"
    
    def rebuild_vector_db(self):
        """重新构建向量库（新增知识后调用）"""
        faiss_dir = self.kb_dir / "faiss_db"
        if faiss_dir.exists():
            import shutil
            shutil.rmtree(faiss_dir)
        self.vector_db = self._init_vector_db()
        print("✓ 向量库已重新构建")
```

---

### 步骤3：LangChain封装大模型+Redis对话记忆

沿用之前的极简逻辑，仅在AI对话前加入RAG检索调用。

```python
from langchain_community.chat_models import DashScopeChat
from langchain.schema import HumanMessage, SystemMessage, AIMessage
import redis
import json
from typing import List

class AIService:
    """AI对话服务（通义千问 + Redis对话记忆）"""
    def __init__(self, api_key: str, redis_host: str = "localhost", redis_port: int = 6379):
        # 初始化大模型（通义千问）
        self.llm = DashScopeChat(
            model="qwen-turbo",
            api_key=api_key,
            temperature=0.6,
            max_tokens=100  # 限制回复长度（15字以内）
        )
        
        # 初始化Redis（缓存对话历史）
        self.redis_client = redis.Redis(
            host=redis_host,
            port=redis_port,
            db=0,
            decode_responses=True
        )
        
        # 系统提示词
        self.system_prompt = """你是友好的手语助手，规则如下：
1. 回复简洁，控制在15字以内，适合手语交流场景；
2. 必须结合提供的手语知识（RAG检索结果），优先给出实用信息；
3. 语气亲切，对学习者多鼓励，识别错误时给出修正建议。"""
    
    def get_chat_history(self, user_id: str) -> List:
        """获取对话历史"""
        history_key = f"chat_history:{user_id}"
        history_str = self.redis_client.get(history_key)
        
        if not history_str:
            return [SystemMessage(content=self.system_prompt)]
        
        history_list = json.loads(history_str)
        message_map = {
            "system": SystemMessage,
            "human": HumanMessage,
            "ai": AIMessage
        }
        return [message_map[msg["role"]](content=msg["content"]) for msg in history_list]
    
    def update_chat_history(self, user_id: str, messages: List):
        """更新对话历史"""
        history_key = f"chat_history:{user_id}"
        history_list = []
        
        for msg in messages[-10:]:  # 保留最近10轮
            if isinstance(msg, SystemMessage):
                history_list.append({"role": "system", "content": msg.content})
            elif isinstance(msg, HumanMessage):
                history_list.append({"role": "human", "content": msg.content})
            elif isinstance(msg, AIMessage):
                history_list.append({"role": "ai", "content": msg.content})
        
        # 保存到Redis，7天过期
        self.redis_client.set(
            history_key,
            json.dumps(history_list, ensure_ascii=False),
            ex=60*60*24*7
        )
    
    def chat(self, user_message: str, rag_context: str, user_id: str = "default") -> str:
        """
        AI对话（结合RAG上下文）
        
        Args:
            user_message: 用户消息（手语识别结果）
            rag_context: RAG检索的手语知识
            user_id: 用户ID（用于对话历史隔离）
        
        Returns:
            AI回复文本
        """
        # 获取对话历史
        chat_history = self.get_chat_history(user_id)
        
        # 构建用户消息（强制让AI参考RAG结果）
        user_msg = HumanMessage(
            content=f"用户通过手语输入：{user_message}\n"
                   f"必须参考的手语知识：{rag_context}\n"
                   f"请按规则回复"
        )
        
        # 调用大模型
        all_messages = chat_history + [user_msg]
        response = self.llm.invoke(all_messages)
        
        # 更新对话历史
        updated_history = chat_history + [user_msg, response]
        self.update_chat_history(user_id, updated_history)
        
        return response.content.strip()
    
    def reset_history(self, user_id: str):
        """重置对话历史"""
        history_key = f"chat_history:{user_id}"
        self.redis_client.delete(history_key)
```

---

### 步骤4：Langgraph节点串联（RAG+AI对话）

将RAG检索和AI对话封装为两个节点，串联到工作流中。

```python
from langgraph.graph import StateGraph, END
from typing import TypedDict

class DialogueState(TypedDict):
    """对话模式工作流状态"""
    user_id: str
    landmarks: list  # 输入：关键点数据
    recognized_text: str  # 识别结果：语义文本
    sign_name: str  # 手势名称（英文）
    rag_retrieval_results: str  # RAG检索结果
    ai_reply: str  # AI回复
    feedback_data: dict  # 反馈数据

class DialogueWorkflow:
    """对话模式工作流（AI智能体 + RAG）"""
    def __init__(self, api_key: str):
        self.rag_service = RAGService(api_key)
        self.ai_service = AIService(api_key)
        self.graph = StateGraph(DialogueState)
        self._build_graph()
    
    def _build_graph(self):
        """构建对话工作流"""
        self.graph.add_node("sign_recognition", self.sign_recognition_node)
        self.graph.add_node("rag_retrieval", self.rag_retrieval_node)
        self.graph.add_node("ai_chat", self.ai_chat_node)
        self.graph.add_node("generate_feedback", self.generate_feedback_node)
        
        # 定义流程
        self.graph.set_entry_point("sign_recognition")
        self.graph.add_edge("sign_recognition", "rag_retrieval")
        self.graph.add_edge("rag_retrieval", "ai_chat")
        self.graph.add_edge("ai_chat", "generate_feedback")
        self.graph.add_edge("generate_feedback", END)
    
    def sign_recognition_node(self, state: DialogueState) -> DialogueState:
        """手语识别节点（调用之前训练的SVM模型）"""
        landmarks = state["landmarks"]
        
        # 调用手势分类器
        from services.recognition.gesture_classifier import get_gesture_classifier
        classifier = get_gesture_classifier()
        result = classifier.recognize(landmarks)
        
        if result:
            state["recognized_text"] = result["recognized_text"]
            state["sign_name"] = result["sign_name"]
        else:
            state["recognized_text"] = "[未知手势]"
            state["sign_name"] = ""
        
        return state
    
    def rag_retrieval_node(self, state: DialogueState) -> DialogueState:
        """RAG检索节点：给AI准备手语知识"""
        recognized_text = state["recognized_text"]
        sign_name = state["sign_name"]
        user_id = state["user_id"]
        
        # 构建检索关键词（结合识别文本+对话历史，提升检索精准度）
        chat_history = self.ai_service.get_chat_history(user_id)
        recent_history = " ".join([
            msg.content for msg in chat_history[-2:] 
            if isinstance(msg, (HumanMessage, AIMessage))
        ])  # 最近2轮对话
        
        query = f"{recent_history} {recognized_text} 手语知识"
        
        # 调用RAG检索
        try:
            rag_results = self.rag_service.retrieve(query, sign_name)
        except Exception as e:
            print(f"RAG检索失败：{e}")
            rag_results = "暂无相关知识"
        
        state["rag_retrieval_results"] = rag_results
        return state
    
    def ai_chat_node(self, state: DialogueState) -> DialogueState:
        """AI对话节点：结合RAG知识生成回复"""
        user_id = state["user_id"]
        recognized_text = state["recognized_text"]
        rag_context = state["rag_retrieval_results"]
        
        # 调用AI服务
        try:
            ai_reply = self.ai_service.chat(recognized_text, rag_context, user_id)
        except Exception as e:
            print(f"AI对话失败：{e}")
            ai_reply = "抱歉，我暂时无法回复。"
        
        state["ai_reply"] = ai_reply
        return state
    
    def generate_feedback_node(self, state: DialogueState) -> DialogueState:
        """反馈生成节点"""
        ai_reply = state["ai_reply"]
        
        state["feedback_data"] = {
            "text": ai_reply,
            "audio": self._generate_audio(ai_reply),  # TTS生成
            "sign_language": self._generate_sign_language(ai_reply)  # 手语动画
        }
        return state
    
    def _generate_audio(self, text: str) -> str:
        """生成语音（TTS）"""
        # 使用edge-tts或其他TTS服务
        # 返回音频文件路径或base64
        return ""
    
    def _generate_sign_language(self, text: str) -> dict:
        """生成手语动画数据"""
        # 将AI回复转换为手语动画
        return {}
    
    def compile(self):
        """编译工作流"""
        return self.graph.compile()
```

---

### 步骤5：工作流调用示例

```python
# 初始化工作流
from dotenv import load_dotenv
import os

load_dotenv()
api_key = os.getenv("QIANWEN_API_KEY")

workflow = DialogueWorkflow(api_key)
app = workflow.compile()

# 调用工作流
initial_state = {
    "user_id": "user_001",
    "landmarks": [0.512, 0.489, 0.102, ...],  # 63维向量
    "recognized_text": "",
    "sign_name": "",
    "rag_retrieval_results": "",
    "ai_reply": "",
    "feedback_data": {}
}

result = app.invoke(initial_state)
print(f"AI回复：{result['ai_reply']}")
print(f"反馈数据：{result['feedback_data']}")
```

---

## 三、核心场景验证（确保RAG有效赋能）

### 场景1：基础手语学习（结合结构化知识）

**输入**：用户做"thank_you"（谢谢）手势 → 识别结果"谢谢"

**RAG检索**：
- 结构化知识返回："手语「thank_you」的标准动作：掌心向上，四指并拢，轻轻点头；适用场景：表达感谢、回应帮助；常见错误：手指分开、掌心朝下"

**AI回复**："谢谢～ 记得四指要并拢哦！"（结合知识给出练习建议）

### 场景2：手语问题咨询（结合非结构化知识）

**输入**：用户做"OK"手势+"什么意思"手势 → 拼接为"OK什么意思"

**RAG检索**：
- 非结构化知识返回："手语'OK'的多场景含义：日常交流表示'好的'，工作场景表示'完成'"

**AI回复**："日常是好的，工作中是完成～"（基于检索结果精准回答）

### 场景3：多轮对话+知识复用

**第1轮**：
- 输入：用户做"hello"手势
- RAG检索："你好动作规范"
- AI回复："你好呀！掌心朝对方～"

**第2轮**：
- 输入：用户做"怎么练"手势
- RAG检索：结合历史对话，检索关键词"你好 怎么练"
- AI回复："多练手掌摆动，动作轻柔～"（结合历史对话检索）

---

## 四、简化技巧与避坑指南

### 4.1 知识库维护简化

1. **初期无需复杂数据库**：
   - 用本地JSON+文本文件
   - 新增知识直接编辑文件
   - 重新构建FAISS向量库（仅需1行代码）

2. **知识数量**：
   - 5-10条核心知识即可启动
   - 后续逐步扩充
   - 无需一开始追求全面

3. **知识更新流程**：
   ```python
   # 更新结构化知识：直接编辑JSON文件
   # 更新非结构化知识：编辑txt文件，然后：
   rag_service.rebuild_vector_db()  # 重新构建向量库
   ```

### 4.2 避坑指南

1. **API密钥统一**：
   - ✅ Embedding和大模型用同一个通义千问API密钥
   - ✅ 无需额外申请

2. **检索结果去重**：
   - ✅ `k=2`限制返回2条结果
   - ✅ 避免信息过载，影响AI回复简洁性

3. **本地向量库**：
   - ✅ FAISS无需部署，文件形式存储
   - ✅ 适合本地开发测试
   - ✅ 后续部署时可替换为Chroma/PGVector

4. **错误处理**：
   ```python
   def rag_retrieval_node(state: dict) -> dict:
       try:
           # 核心检索逻辑
           rag_results = self.rag_service.retrieve(query, sign_name)
       except Exception as e:
           print(f"RAG检索失败：{e}")
           return {**state, "rag_retrieval_results": "暂无相关知识"}
   ```

5. **对话历史管理**：
   - ✅ 限制历史长度（最近10轮）
   - ✅ 设置过期时间（7天）
   - ✅ 避免Redis内存溢出

### 4.3 扩展简化

1. **新增知识**：
   - 步骤1：在JSON/文本中添加知识
   - 步骤2：重新运行"构建FAISS向量库"代码
   - ✅ 无需修改工作流

2. **替换知识库**：
   - 从FAISS迁移到Chroma：仅需修改`RAGService`的初始化代码
   - 工作流节点无需改动

3. **多用户隔离**：
   - 使用`user_id`区分不同用户的对话历史
   - Redis key格式：`chat_history:{user_id}`

---

## 五、文件结构

```
backend/
├── knowledge_base/
│   ├── sign_structured_kb.json    # 结构化知识（JSON）
│   ├── sign_unstructured_kb.txt  # 非结构化知识（文本）
│   └── faiss_db/                  # FAISS向量库（自动生成）
│       ├── index.faiss
│       └── index.pkl
├── services/
│   ├── knowledge/
│   │   └── rag_service.py         # RAG检索服务
│   ├── interaction/
│   │   └── ai_service.py          # AI对话服务
│   └── workflow/
│       └── dialogue_workflow.py   # 对话模式工作流
└── .env                           # 环境变量（API密钥）
```

---

## 六、总结：AI对话+RAG方案的核心优势

### 6.1 技术优势

1. **极简落地**：
   - RAG用本地文件+FAISS实现
   - 无需部署向量数据库
   - 1天即可完成整合

2. **知识精准赋能**：
   - AI不再靠通用大模型"瞎猜"手语知识
   - 回复有明确知识库支撑
   - 结合对话历史，上下文理解更准确

3. **无缝集成**：
   - RAG作为独立节点嵌入Langgraph工作流
   - 和原有节点无冲突
   - 后续可灵活替换知识库

4. **低成本迭代**：
   - 新增/修改手语知识仅需编辑文件
   - 无需微调大模型或重构代码
   - 知识库更新不影响工作流

### 6.2 与项目架构的完美契合

- ✅ **对话模式**：RAG检索 + AI对话 + 多轮记忆
- ✅ **翻译模式**：不涉及RAG（纯ML识别）
- ✅ **学习模式**：不涉及RAG（直接对比分析）

### 6.3 后续优化方向（可选）

1. **知识库扩展**：
   - 从5-10条扩展到50-100条
   - 添加更多学习技巧和常见问题

2. **向量库升级**：
   - 从FAISS迁移到Chroma（支持持久化）
   - 或使用PGVector（PostgreSQL扩展）

3. **检索优化**：
   - 混合检索（向量+关键词）
   - 重排序（Rerank）提升相关性

4. **对话优化**：
   - 更智能的提示词工程
   - 支持多模态输入（图片+文本）

但对于MVP和基础功能，当前方案已经完全够用！

---

**文档版本**：v1.0  
**最后更新**：2025-01-XX  
**维护者**：开发团队

