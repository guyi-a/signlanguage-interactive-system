// 主逻辑文件
console.log('手语学习系统 - 主逻辑加载完成');

// 页面初始化
document.addEventListener('DOMContentLoaded', function() {
    console.log('页面加载完成');
    
    // 根据当前页面执行相应的初始化
    const currentPage = window.location.pathname.split('/').pop();
    
    switch(currentPage) {
        case 'index.html':
        case '':
            initHomePage();
            break;
        case 'learning.html':
            initLearningPage();
            break;
        case 'translation.html':
            initTranslationPage();
            break;
        case 'dialogue.html':
            initDialoguePage();
            break;
    }
});

// 首页初始化
function initHomePage() {
    console.log('初始化首页');
    // 首页无需特殊逻辑
}

// 学习中心页面初始化
function initLearningPage() {
    console.log('初始化学习中心页面');
    
    let allGestures = [];  // 所有ASL手势
    let currentGestureIndex = -1;  // 当前选中的手势索引
    let currentGesture = null;  // 当前手势对象
    
    // 加载ASL手势数据（直接使用前端生成，不再调用后端）
    function loadASLGestures() {
        allGestures = generateDefaultGestures();
        renderGestureList();
        console.log('ASL手势数据加载成功:', allGestures.length, '个手势');
        
        // 自动选择第一个手势（避免显示占位符）
        if (allGestures.length > 0) {
            selectGesture(0);
        }
    }
    
    // 生成默认的38个手势（如果API失败）
    function generateDefaultGestures() {
        const gestures = [];
        // A-Z (26个)
        for (let i = 0; i < 26; i++) {
            gestures.push({
                id: i,
                name: String.fromCharCode(65 + i),
                category: '字母',
                description: `字母${String.fromCharCode(65 + i)}的手语手势`,
                recognized_text: String.fromCharCode(65 + i)
            });
        }
        // 0-9 (10个)
        for (let i = 0; i < 10; i++) {
            gestures.push({
                id: 26 + i,
                name: String(i),
                category: '数字',
                description: `数字${i}的手语手势`,
                recognized_text: String(i)
            });
        }
        // SPACE 和 PERIOD 已删除
        return gestures;
    }
    
    // 渲染手势列表
    function renderGestureList() {
        const alphabetGrid = document.getElementById('alphabetGrid');
        const numberGrid = document.getElementById('numberGrid');
        
        if (!alphabetGrid || !numberGrid) {
            console.error('找不到手势列表容器');
            return;
        }
        
        // 清空
        alphabetGrid.innerHTML = '';
        numberGrid.innerHTML = '';
        
        // 分类渲染
        allGestures.forEach((gesture, index) => {
            const gestureItem = document.createElement('div');
            gestureItem.className = 'gesture-item';
            gestureItem.textContent = gesture.name;
            gestureItem.dataset.index = index;
            // 防止文本选择
            gestureItem.style.userSelect = 'none';
            gestureItem.style.webkitUserSelect = 'none';
            gestureItem.addEventListener('click', (e) => {
                e.preventDefault();
                e.stopPropagation();
                selectGesture(index);
            });
            
            if (gesture.category === '字母') {
                alphabetGrid.appendChild(gestureItem);
            } else if (gesture.category === '数字') {
                numberGrid.appendChild(gestureItem);
            }
            // 特殊字符分类已删除，不再渲染
        });
    }
    
    // 选择手势
    function selectGesture(index) {
        if (index < 0 || index >= allGestures.length) return;
        
        currentGestureIndex = index;
        currentGesture = allGestures[index];
        
        // 更新选中状态
        document.querySelectorAll('.gesture-item').forEach((item, i) => {
            item.classList.toggle('active', i === index);
        });
        
        // 更新显示
        const gestureDescription = document.getElementById('gestureDescription');
        const gestureImage = document.getElementById('gestureImage');
        const imagePlaceholder = document.getElementById('imagePlaceholder');
        
        if (gestureDescription) {
            gestureDescription.textContent = currentGesture.description || `这是${currentGesture.name}的手语手势`;
        }
        
        // 显示图片
        if (gestureImage && imagePlaceholder) {
            // 图片路径：/static/images/asl/{gesture_name}.png
            // 支持：A-Z (A.png, B.png, ...), 0-9 (0.png, 1.png, ...)
            const imagePath = `/static/images/asl/${currentGesture.name}.png`;
            gestureImage.src = imagePath;
            gestureImage.alt = `${currentGesture.name} 手语手势`;
            
            // 图片加载成功/失败处理
            gestureImage.onload = () => {
                imagePlaceholder.style.display = 'none';
                gestureImage.style.display = 'block';
            };
            gestureImage.onerror = () => {
                // 图片不存在，显示占位符
                imagePlaceholder.style.display = 'flex';
                gestureImage.style.display = 'none';
            };
        }
    }
    
    // 上一个手势
    function prevGesture() {
        if (allGestures.length === 0) return;
        const newIndex = currentGestureIndex <= 0 ? allGestures.length - 1 : currentGestureIndex - 1;
        selectGesture(newIndex);
    }
    
    // 下一个手势
    function nextGesture() {
        if (allGestures.length === 0) return;
        const newIndex = currentGestureIndex >= allGestures.length - 1 ? 0 : currentGestureIndex + 1;
        selectGesture(newIndex);
    }
    
    // 绑定事件
    document.getElementById('prevBtn')?.addEventListener('click', prevGesture);
    document.getElementById('nextBtn')?.addEventListener('click', nextGesture);
    
    // 键盘快捷键
    document.addEventListener('keydown', (e) => {
        if (e.key === 'ArrowLeft') prevGesture();
        if (e.key === 'ArrowRight') nextGesture();
    });
    
    // 初始化：加载手势数据
    loadASLGestures();
}

// 实时翻译页面初始化
function initTranslationPage() {
    console.log('初始化实时翻译页面');
    
    const video = document.getElementById('signInputVideo');
    const canvas = document.getElementById('signInputCanvas');
    
    if (!video || !canvas) {
        console.error('找不到必要的DOM元素:', { video: !!video, canvas: !!canvas });
        return;
    }
    
    const cameraManager = new CameraManager(video);
    const mediaPipeHands = new MediaPipeHands(video, canvas);
    // apiClient 已在 api_client.js 中全局定义，直接使用即可
    
    let isTranslating = false;
    let isCameraActive = false;
    let lastRecognizeTime = 0;  // 上次识别时间（用于节流）
    const RECOGNIZE_THROTTLE = 33;  // 识别API调用间隔（33ms，约30fps，与参考项目一致）
    
    // 稳定化缓冲（参考项目逻辑）
    let stabilizationBuffer = [];  // 存储最近30帧的识别结果
    const BUFFER_SIZE = 30;  // 缓冲区大小（约1秒，假设30fps）
    const STABILIZATION_THRESHOLD = 25;  // 稳定化阈值（30帧中需要25帧相同才认为稳定，与参考项目一致）
    let lastStableChar = null;  // 上次稳定并已注册的字符（用于防止重复添加）
    
    // 句子累积（不再使用单词中间步骤）
    let sentence = "";  // 当前句子
    
    const startBtn = document.getElementById('startCameraBtn');
    const stopBtn = document.getElementById('stopCameraBtn');
    
    // 开启摄像头按钮
    startBtn?.addEventListener('click', async function() {
        if (isCameraActive) return; // 防止重复点击
        
        startBtn.disabled = true;
        try {
            // 先启动摄像头
            await cameraManager.start();
            
            // 等待视频元素准备好
            await new Promise((resolve) => {
                if (video.readyState >= video.HAVE_CURRENT_DATA) {
                    resolve();
                } else {
                    video.addEventListener('loadeddata', resolve, { once: true });
                }
            });
            
            // 再启动MediaPipe
            await mediaPipeHands.start();
            
            isCameraActive = true;
            startBtn.disabled = true;
            stopBtn.disabled = false;
        } catch (error) {
            console.error('摄像头启动失败:', error);
            alert('无法启动摄像头，请检查权限设置');
            isCameraActive = false;
            startBtn.disabled = false;
            stopBtn.disabled = true;
        }
    });
    
    // 关闭摄像头按钮
    stopBtn?.addEventListener('click', function() {
        if (!isCameraActive) return; // 防止重复点击
        
        // 先停止MediaPipe（会清空画布）
        mediaPipeHands.stop();
        
        // 再停止摄像头
        cameraManager.stop();
        
        // 重置识别状态
        resetSentence();
        stabilizationBuffer = [];
        lastStableChar = null;
        
        isCameraActive = false;
        startBtn.disabled = false;
        stopBtn.disabled = true;
    });
    
    // 设置MediaPipe结果回调
    mediaPipeHands.setOnResults((results) => {
        if (results.multiHandLandmarks && results.multiHandLandmarks.length > 0) {
            // 实时识别（使用稳定化缓冲机制，降低识别频率）
            if (!isTranslating) {
                const now = Date.now();
                if (now - lastRecognizeTime >= RECOGNIZE_THROTTLE) {
                    lastRecognizeTime = now;
                    const landmarks = results.multiHandLandmarks[0];
                    const vector = mediaPipeHands.extractVector(landmarks);
                    if (vector) {
                        recognizeGestureWithStabilization(vector);
                    }
                }
            }
        } else {
            // 没有检测到手部，清空当前字母显示
            updateCurrentAlphabet('N/A');
        }
    });
    
    /**
     * 带稳定化缓冲的手势识别（参考项目逻辑）
     * 支持单词和句子累积
     */
    async function recognizeGestureWithStabilization(vector) {
        if (isTranslating) return;
        
        isTranslating = true;
        
        try {
            // 调用识别API
            const result = await apiClient.recognizeGesture(vector);
            
            // 如果识别成功，添加到稳定化缓冲区
            if (result.status === 'success' && result.recognized_text) {
                const predictedChar = result.recognized_text;
                
                // 识别出来就输出日志
                console.log('识别结果:', predictedChar, `置信度: ${result.confidence?.toFixed(2) || 'N/A'}`);
                
                // 添加到缓冲区
                stabilizationBuffer.push(predictedChar);
                if (stabilizationBuffer.length > BUFFER_SIZE) {
                    stabilizationBuffer.shift();  // 移除最旧的
                }
                
                // 显示当前预测（让用户知道系统在工作）
                if (stabilizationBuffer.length >= 5) {
                    updateCurrentAlphabet(predictedChar);
                }
                
                // 检查是否稳定（缓冲区中该字符出现次数超过阈值）
                const charCount = stabilizationBuffer.filter(c => c === predictedChar).length;
                console.log(`字符 "${predictedChar}" 出现次数: ${charCount}/${BUFFER_SIZE}，阈值: ${STABILIZATION_THRESHOLD + 1}`);
                
                if (charCount > STABILIZATION_THRESHOLD) {
                    // 字符已稳定，立即更新"当前字母"显示
                    updateCurrentAlphabet(predictedChar);
                    
                    // 只要"当前字母"显示了（字符稳定），就立即加到句子中
                    // 只在新字符稳定时添加，防止同一字符重复添加
                    if (lastStableChar !== predictedChar) {
                        lastStableChar = predictedChar;
                        // 立即加到句子中
                        handleCharacterRegistration(predictedChar);
                        console.log('✓ 识别成功并已加到句子:', predictedChar, `置信度: ${result.confidence?.toFixed(2)}`, `(稳定度: ${charCount}/${BUFFER_SIZE})`);
                    }
                } else {
                    // 不稳定，不输出日志（减少噪音）
                    // 只在缓冲区满且字符出现次数很少时输出一次调试信息
                    if (stabilizationBuffer.length === BUFFER_SIZE && charCount <= 5) {
                        console.log(`字符 "${predictedChar}" 不稳定，出现次数: ${charCount}/${BUFFER_SIZE}，需要 ${STABILIZATION_THRESHOLD + 1} 次才稳定`);
                    }
                }
            } else {
                // 识别失败，清空缓冲区（减少日志输出）
                // console.log('识别失败，结果:', result);  // 注释掉，减少日志噪音
                stabilizationBuffer = [];
                updateCurrentAlphabet('---');
            }
        } catch (error) {
            console.error('识别请求失败:', error);
            updateCurrentAlphabet('---');
        } finally {
            isTranslating = false;
        }
    }
    
    /**
     * 更新当前字母显示
     */
    function updateCurrentAlphabet(char) {
        const alphabetElement = document.getElementById('currentAlphabet');
        if (alphabetElement) {
            alphabetElement.textContent = char;
        }
    }
    
    /**
     * 处理字符注册（直接加到句子中）
     */
    function handleCharacterRegistration(char) {
        console.log('处理字符注册:', char, '当前句子:', sentence);
        
        // 直接将字符加到句子中（包括空格和句号）
        sentence += char;
        updateCurrentSentence(sentence);
        console.log('添加字符后，当前句子:', sentence);
    }
    
    /**
     * 更新当前句子显示
     */
    function updateCurrentSentence(sent) {
        const sentenceElement = document.getElementById('currentSentence');
        if (sentenceElement) {
            sentenceElement.textContent = sent || "";
            console.log('更新句子显示:', sent);  // 调试日志
        } else {
            console.error('找不到currentSentence元素');  // 调试日志
        }
    }
    
    /**
     * 重置句子（清空句子）
     */
    function resetSentence() {
        sentence = "";
        updateCurrentSentence("");
        updateCurrentAlphabet("---");
    }
    
    /**
     * 语音播报句子（使用Web Speech API）
     */
    function speakSentence() {
        const textToSpeak = sentence.trim();
        if (!textToSpeak) {
            alert('没有可播报的内容');
            return;
        }
        
        if ('speechSynthesis' in window) {
            const utterance = new SpeechSynthesisUtterance(textToSpeak);
            utterance.lang = 'en-US';  // ASL对应英语
            utterance.rate = 1.0;
            utterance.pitch = 1.0;
            speechSynthesis.speak(utterance);
        } else {
            alert('您的浏览器不支持语音播报功能');
        }
    }
    
    // 重置句子按钮
    const resetBtn = document.getElementById('resetSentenceBtn');
    resetBtn?.addEventListener('click', resetSentence);
    
    // 语音播报按钮
    const speakBtn = document.getElementById('speakSentenceBtn');
    speakBtn?.addEventListener('click', speakSentence);
    
    // 文字转手语功能已移除（不再需要）
}

// AI对话页面初始化
function initDialoguePage() {
    console.log('初始化AI对话页面');
    
    const user_id = 'user_' + Date.now();  // 生成用户ID
    let currentChatId = null;  // 当前对话ID
    let chatHistory = [];  // 当前对话的消息历史
    
    const messageInput = document.getElementById('messageInput');
    const sendBtn = document.getElementById('sendBtn');
    const newChatBtn = document.getElementById('newChatBtn');
    const dialogueMessages = document.getElementById('dialogueMessages');
    const historyList = document.getElementById('historyList');
    
    // 初始化选项切换状态
    function initOptionToggles() {
        const streamMode = document.getElementById('streamMode');
        const agentMode = document.getElementById('agentMode');
        const streamToggle = document.querySelector('[data-option="stream"]');
        const agentToggle = document.querySelector('[data-option="agent"]');
        
        // 更新提示语的函数
        function updateHint(toggle, checked) {
            const hint = toggle?.querySelector('.option-hint');
            if (hint) {
                if (toggle.dataset.option === 'stream') {
                    hint.textContent = checked ? '点击关闭' : '点击启用';
                } else if (toggle.dataset.option === 'agent') {
                    hint.textContent = checked ? '点击关闭' : '点击启用';
                }
            }
        }
        
        // 更新初始状态
        if (streamMode?.checked) {
            streamToggle?.classList.add('active');
            updateHint(streamToggle, true);
        } else {
            updateHint(streamToggle, false);
        }
        
        if (agentMode?.checked) {
            agentToggle?.classList.add('active');
            updateHint(agentToggle, true);
        } else {
            updateHint(agentToggle, false);
        }
        
        // 监听流式回复切换
        streamMode?.addEventListener('change', function() {
            if (this.checked) {
                streamToggle?.classList.add('active');
                updateHint(streamToggle, true);
            } else {
                streamToggle?.classList.remove('active');
                updateHint(streamToggle, false);
            }
        });
        
        // 监听 Agent 切换
        agentMode?.addEventListener('change', function() {
            if (this.checked) {
                agentToggle?.classList.add('active');
                updateHint(agentToggle, true);
            } else {
                agentToggle?.classList.remove('active');
                updateHint(agentToggle, false);
            }
        });
    }
    
    // 初始化选项切换
    initOptionToggles();
    
    // 新对话按钮
    newChatBtn?.addEventListener('click', () => {
        startNewChat();
    });
    
    // 发送按钮
    sendBtn?.addEventListener('click', () => {
        sendMessage();
    });
    
    // 回车发送（Shift+Enter换行）
    messageInput?.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });
    
    // 自动调整输入框高度
    messageInput?.addEventListener('input', function() {
        this.style.height = 'auto';
        this.style.height = Math.min(this.scrollHeight, 120) + 'px';
    });
    
    // 开始新对话（创建session）
    async function startNewChat() {
        try {
            // 调用后端接口创建新会话
            const result = await apiClient.createSession();
            if (result.status === 'success' && result.chat_id) {
                currentChatId = result.chat_id;
                chatHistory = [];
                dialogueMessages.innerHTML = '<div class="welcome-message"><p>开始新的对话吧！</p></div>';
                messageInput.value = '';
                messageInput.style.height = 'auto';
                updateHistoryList();
                console.log('新会话创建成功:', currentChatId);
            } else {
                console.error('创建会话失败:', result);
                alert('创建会话失败，请重试');
            }
        } catch (error) {
            console.error('创建会话失败:', error);
            alert('创建会话失败，请重试');
        }
    }
    
    // 发送消息
    async function sendMessage() {
        const message = messageInput?.value.trim();
        if (!message) return;
        
        // 如果没有chat_id，先创建会话
        if (!currentChatId) {
            try {
                const result = await apiClient.createSession();
                if (result.status === 'success' && result.chat_id) {
                    currentChatId = result.chat_id;
                    console.log('自动创建会话:', currentChatId);
                } else {
                    addMessage('ai', '创建会话失败，请重试。');
                    sendBtn.disabled = false;
                    return;
                }
            } catch (error) {
                console.error('创建会话失败:', error);
                addMessage('ai', '创建会话失败，请重试。');
                sendBtn.disabled = false;
                return;
            }
        }
        
        // 添加用户消息到界面
        addMessage('user', message);
        
        // 保存用户消息到历史
        chatHistory.push({ role: 'user', content: message });
        
        // 清空输入框
        messageInput.value = '';
        messageInput.style.height = 'auto';
        
        // 禁用发送按钮
        sendBtn.disabled = true;
        
        // 检查是否使用流式模式和Agent模式
        const streamMode = document.getElementById('streamMode')?.checked ?? true;
        const agentMode = document.getElementById('agentMode')?.checked ?? false;
        
        try {
            if (streamMode) {
                // 流式模式
                const aiMessageId = addMessage('ai', '', true); // 创建空的AI消息
                let fullReply = '';
                
                // 根据agentMode选择不同的API
                const streamFunction = agentMode 
                    ? apiClient.streamChatWithTextAgent.bind(apiClient)
                    : apiClient.streamChatWithText.bind(apiClient);
                
                await streamFunction(
                    message,
                    currentChatId,
                    // onChunk: 每次收到数据块时更新消息
                    (chunk) => {
                        fullReply += chunk;
                        updateMessageContent(aiMessageId, fullReply);
                    },
                    // onComplete: 流式完成（接收chat_id）
                    (fullText, returnedChatId) => {
                        fullReply = fullText;
                        chatHistory.push({ role: 'assistant', content: fullText });
                        // 更新chat_id（如果后端返回了新的）
                        if (returnedChatId) {
                            currentChatId = returnedChatId;
                        }
                        updateHistoryList();
                        sendBtn.disabled = false;
                    },
                    // onError: 错误处理
                    (error) => {
                        console.error('流式对话失败:', error);
                        updateMessageContent(aiMessageId, '抱歉，发送失败，请重试。');
                        sendBtn.disabled = false;
                    }
                );
            } else {
                // 非流式模式
                const thinkingId = addMessage('ai', '思考中...', true);
                
                // 根据agentMode选择不同的API
                const result = agentMode
                    ? await apiClient.chatWithTextAgent(message, currentChatId)
                    : await apiClient.chatWithText(message, currentChatId);
                
                // 移除"思考中"消息
                removeMessage(thinkingId);
                
                // 添加AI回复
                if (result.status === 'success' && result.ai_reply) {
                    addMessage('ai', result.ai_reply);
                    chatHistory.push({ role: 'assistant', content: result.ai_reply });
                    
                    // 更新chat_id（如果后端返回了新的）
                    if (result.chat_id) {
                        currentChatId = result.chat_id;
                    }
                } else {
                    addMessage('ai', result.message || '抱歉，我暂时无法回复。');
                }
                
                // 更新历史列表
                updateHistoryList();
                sendBtn.disabled = false;
            }
        } catch (error) {
            console.error('发送消息失败:', error);
            addMessage('ai', '发送失败，请重试。');
            sendBtn.disabled = false;
        }
    }
    
    // 添加消息到对话区域
    function addMessage(role, content, isThinking = false) {
        const messageId = 'msg_' + Date.now() + '_' + Math.random();
        const messageItem = document.createElement('div');
        messageItem.className = `message-item ${role}`;
        messageItem.id = messageId;
        
        const avatar = document.createElement('div');
        avatar.className = 'message-avatar';
        avatar.textContent = role === 'user' ? '我' : 'AI';
        
        const messageContent = document.createElement('div');
        messageContent.className = 'message-content';
        messageContent.textContent = content;
        if (isThinking && role === 'ai') {
            messageContent.classList.add('thinking');
        }
        
        messageItem.appendChild(avatar);
        messageItem.appendChild(messageContent);
        
        // 移除欢迎消息
        const welcomeMsg = dialogueMessages.querySelector('.welcome-message');
        if (welcomeMsg) {
            welcomeMsg.remove();
        }
        
        dialogueMessages.appendChild(messageItem);
        
        // 滚动到底部
        dialogueMessages.scrollTop = dialogueMessages.scrollHeight;
        
        return messageId;
    }
    
    // 更新消息内容（用于流式更新）
    function updateMessageContent(messageId, content) {
        const messageItem = document.getElementById(messageId);
        if (messageItem) {
            const messageContent = messageItem.querySelector('.message-content');
            if (messageContent) {
                messageContent.textContent = content;
                messageContent.classList.remove('thinking');
                // 滚动到底部
                dialogueMessages.scrollTop = dialogueMessages.scrollHeight;
            }
        }
    }
    
    // 移除消息
    function removeMessage(messageId) {
        const message = document.getElementById(messageId);
        if (message) {
            message.remove();
        }
    }
    
    // 加载对话列表
    async function loadChatList() {
        try {
            const result = await apiClient.getChatList();
            if (result.status === 'success' && result.chats) {
                renderChatList(result.chats);
            } else {
                console.error('加载对话列表失败:', result);
            }
        } catch (error) {
            console.error('加载对话列表失败:', error);
        }
    }
    
    // 渲染对话列表
    function renderChatList(chats) {
        if (!historyList) return;
        
        historyList.innerHTML = '';
        
        // 如果没有对话，显示空状态
        if (!chats || chats.length === 0) {
            const emptyItem = document.createElement('div');
            emptyItem.className = 'history-item-empty';
            emptyItem.textContent = '暂无对话历史';
            historyList.appendChild(emptyItem);
            return;
        }
        
        // 渲染每个对话项
        chats.forEach(chat => {
            const historyItem = document.createElement('div');
            historyItem.className = `history-item-new ${chat.chat_id === currentChatId ? 'active' : ''}`;
            historyItem.dataset.chatId = chat.chat_id;
            
            // 预览文本（取第一条用户消息的前30个字符）
            const preview = chat.preview || '新对话';
            const previewText = preview.length > 30 ? preview.substring(0, 30) + '...' : preview;
            
            historyItem.innerHTML = `
                <div class="history-item-header">
                    <div class="history-item-title">${previewText}</div>
                    <button class="history-item-delete" data-chat-id="${chat.chat_id}" title="删除对话">×</button>
                </div>
                <div class="history-item-preview">${chat.message_count || 0} 条消息</div>
            `;
            
            // 点击切换对话
            historyItem.addEventListener('click', (e) => {
                // 如果点击的是删除按钮，不切换对话
                if (e.target.classList.contains('history-item-delete')) {
                    return;
                }
                switchToChat(chat.chat_id);
            });
            
            // 删除按钮事件
            const deleteBtn = historyItem.querySelector('.history-item-delete');
            deleteBtn?.addEventListener('click', async (e) => {
                e.stopPropagation(); // 阻止冒泡
                if (confirm('确定要删除这个对话吗？')) {
                    await deleteChat(chat.chat_id);
                }
            });
            
            historyList.appendChild(historyItem);
        });
    }
    
    // 切换到指定对话
    async function switchToChat(chat_id) {
        if (chat_id === currentChatId) {
            return; // 已经是当前对话，无需切换
        }
        
        try {
            // 加载该对话的消息
            const result = await apiClient.getChatMessages(chat_id);
            if (result.status === 'success' && result.messages) {
                currentChatId = chat_id;
                chatHistory = result.messages;
                
                // 清空并重新渲染消息
                dialogueMessages.innerHTML = '';
                if (chatHistory.length === 0) {
                    dialogueMessages.innerHTML = '<div class="welcome-message"><p>开始新的对话吧！</p></div>';
                } else {
                    chatHistory.forEach(msg => {
                        addMessage(msg.role, msg.content);
                    });
                }
                
                // 更新历史列表（高亮当前对话）
                await loadChatList();
                
                console.log('切换到对话:', chat_id);
            } else {
                console.error('加载对话消息失败:', result);
                alert('加载对话失败，请重试');
            }
        } catch (error) {
            console.error('切换对话失败:', error);
            alert('切换对话失败，请重试');
        }
    }
    
    // 删除对话
    async function deleteChat(chat_id) {
        try {
            const result = await apiClient.deleteChat(chat_id);
            if (result.status === 'success') {
                // 如果删除的是当前对话，切换到新对话
                if (chat_id === currentChatId) {
                    await startNewChat();
                }
                // 重新加载列表
                await loadChatList();
                console.log('对话已删除:', chat_id);
            } else {
                console.error('删除对话失败:', result);
                alert('删除失败，请重试');
            }
        } catch (error) {
            console.error('删除对话失败:', error);
            alert('删除失败，请重试');
        }
    }
    
    // 更新历史列表（简化版，用于发送消息后更新）
    async function updateHistoryList() {
        // 重新加载完整的对话列表
        await loadChatList();
    }
    
    // 初始化：加载对话列表，如果没有则创建新对话
    async function initDialogue() {
        try {
            // 先加载对话列表
            await loadChatList();
            
            // 如果没有对话，创建新对话
            const result = await apiClient.getChatList();
            if (result.status === 'success' && (!result.chats || result.chats.length === 0)) {
                await startNewChat();
            } else if (result.chats && result.chats.length > 0) {
                // 如果有对话，切换到最新的对话
                await switchToChat(result.chats[0].chat_id);
            }
        } catch (error) {
            console.error('初始化对话页面失败:', error);
            // 如果加载失败，尝试创建新对话
            startNewChat().catch(err => {
                console.error('初始化创建会话失败:', err);
                dialogueMessages.innerHTML = '<div class="welcome-message"><p style="color: red;">会话初始化失败，请刷新页面重试</p></div>';
            });
        }
    }
    
    // 执行初始化
    initDialogue();
}

