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
    
    const video = document.getElementById('userVideo');
    const canvas = document.getElementById('gestureCanvas');
    const cameraManager = new CameraManager(video);
    const mediaPipeHands = new MediaPipeHands(video, canvas);
    const gestureCanvas = new GestureCanvas(canvas);
    
    let currentGesture = null;
    let isRecording = false;
    let isCameraActive = false;
    let lastCompareTime = 0;  // 上次对比时间（用于节流）
    const COMPARE_THROTTLE = 500;  // 对比API调用间隔（500ms）
    
    const startBtn = document.getElementById('startCameraBtn');
    const stopBtn = document.getElementById('stopCameraBtn');
    
    // 开启摄像头按钮
    startBtn?.addEventListener('click', async function() {
        try {
            await cameraManager.start();
            await mediaPipeHands.start();
            isCameraActive = true;
            startBtn.disabled = true;
            stopBtn.disabled = false;
        } catch (error) {
            console.error('摄像头启动失败:', error);
            alert('无法启动摄像头，请检查权限设置');
        }
    });
    
    // 关闭摄像头按钮
    stopBtn?.addEventListener('click', function() {
        // 先停止MediaPipe（会清空画布）
        mediaPipeHands.stop();
        
        // 再停止摄像头
        cameraManager.stop();
        
        // 清空手势画布
        gestureCanvas.clear();
        
        isCameraActive = false;
        startBtn.disabled = false;
        stopBtn.disabled = true;
    });
    
    // 设置MediaPipe结果回调
    mediaPipeHands.setOnResults((results) => {
        if (results.multiHandLandmarks && results.multiHandLandmarks.length > 0) {
            // 传递所有手的关键点（支持多手显示）
            gestureCanvas.drawUserGesture(results.multiHandLandmarks);
            
            // 如果选择了标准手势，进行对比（添加节流控制，避免频繁调用）
            // 使用第一只手进行对比
            if (currentGesture && !isRecording) {
                const now = Date.now();
                if (now - lastCompareTime >= COMPARE_THROTTLE) {
                    lastCompareTime = now;
                    const imageData = mediaPipeHands.captureImage();
                    if (imageData) {
                        compareWithStandard(imageData);
                    }
                }
            }
        }
    });
    
    // 选择手势
    document.querySelectorAll('.learning-menu li').forEach(item => {
        item.addEventListener('click', function() {
            const gestureName = this.textContent.trim();
            if (gestureName && gestureName !== '基础词汇' && gestureName !== '句子练习' && gestureName !== '场景对话') {
                selectGesture(gestureName);
            }
        });
    });
    
    async function selectGesture(gestureName) {
        currentGesture = gestureName;
        document.getElementById('currentGestureName').textContent = `当前词汇：${gestureName}`;
        feedbackService.showLoading(document.getElementById('gestureDescription'));
        
        try {
            const template = await apiClient.getStandardGesture(gestureName);
            document.getElementById('gestureDescription').textContent = template.description || '开始学习这个手势';
        } catch (error) {
            document.getElementById('gestureDescription').textContent = '请对着摄像头做手势，系统会给出反馈';
        }
    }
    
    async function compareWithStandard(imageData) {
        if (!currentGesture) return;
        
        try {
            const result = await apiClient.compareGesture(imageData, currentGesture);
            feedbackService.showLearningFeedback(result, document.getElementById('suggestionsList'));
        } catch (error) {
            console.error('对比失败:', error);
        }
    }
    
    // 控制按钮
    document.getElementById('recordBtn')?.addEventListener('click', function() {
        isRecording = !isRecording;
        this.textContent = isRecording ? '停止录制' : '开始录制';
    });
}

// 实时翻译页面初始化
function initTranslationPage() {
    console.log('初始化实时翻译页面');
    
    const video = document.getElementById('signInputVideo');
    const canvas = document.getElementById('signInputCanvas');
    const cameraManager = new CameraManager(video);
    const mediaPipeHands = new MediaPipeHands(video, canvas);
    
    let isTranslating = false;
    let isCameraActive = false;
    const BUFFER_SIZE = 10;  // 缓冲10帧后识别一次
    let vectorsBuffer = [];  // 关键点向量序列缓冲区
    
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
        
        // 清空向量缓冲区
        vectorsBuffer = [];
        
        isCameraActive = false;
        startBtn.disabled = false;
        stopBtn.disabled = true;
    });
    
    // 设置MediaPipe结果回调
    mediaPipeHands.setOnResults((results) => {
        if (results.multiHandLandmarks && results.multiHandLandmarks.length > 0) {
            // 直接从MediaPipe结果中提取63维向量（不需要捕获图像）
            const landmarks = results.multiHandLandmarks[0];
            const vector = mediaPipeHands.extractVector(landmarks);
            
            if (vector) {
                vectorsBuffer.push(vector);
                
                // 缓冲足够帧数后，进行识别
                if (vectorsBuffer.length >= BUFFER_SIZE && !isTranslating) {
                    translateSequence();
                }
            }
        }
    });
    
    async function translateSequence() {
        if (isTranslating) return;
        
        isTranslating = true;
        feedbackService.showLoading(document.getElementById('signToTextResult'));
        
        try {
            // 发送关键点向量序列（数据量小，传输快）
            const result = await apiClient.translateSequence(vectorsBuffer);
            
            if (result.translated_text) {
                feedbackService.showText(result.translated_text, document.getElementById('signToTextResult'));
                // 可选：语音播报
                // await feedbackService.speak(result.translated_text);
            }
            
            // 清空缓冲区
            vectorsBuffer = [];
        } catch (error) {
            console.error('翻译失败:', error);
            feedbackService.showError('翻译失败，请重试', document.getElementById('signToTextResult'));
        } finally {
            isTranslating = false;
        }
    }
    
    // 文字转手语（占位）
    document.getElementById('translateToSignBtn')?.addEventListener('click', async function() {
        const text = document.getElementById('textInput').value;
        if (!text) {
            alert('请输入要转换的文字');
            return;
        }
        
        // TODO: 实现文字转手语动画
        console.log('文字转手语:', text);
    });
}

// AI对话页面初始化
function initDialoguePage() {
    console.log('初始化AI对话页面');
    
    const video = document.getElementById('userDialogueVideo');
    const canvas = document.getElementById('userDialogueCanvas');
    const cameraManager = new CameraManager(video);
    const mediaPipeHands = new MediaPipeHands(video, canvas);
    
    let isProcessing = false;
    let isCameraActive = false;
    const user_id = 'user_' + Date.now();  // 生成用户ID
    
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
        
        // 清空当前向量数据
        currentVector = null;
        
        isCameraActive = false;
        startBtn.disabled = false;
        stopBtn.disabled = true;
    });
    
    let currentVector = null;  // 当前关键点向量
    
    // 设置MediaPipe结果回调
    mediaPipeHands.setOnResults((results) => {
        if (results.multiHandLandmarks && results.multiHandLandmarks.length > 0) {
            // 直接从MediaPipe结果中提取63维向量（不需要捕获图像）
            const landmarks = results.multiHandLandmarks[0];
            const vector = mediaPipeHands.extractVector(landmarks);
            if (vector) {
                currentVector = vector;
            }
        }
    });
    
    // 提交回应按钮
    document.getElementById('submitResponseBtn')?.addEventListener('click', async function() {
        if (!currentVector) {
            alert('请先做手势');
            return;
        }
        
        if (isProcessing) {
            alert('正在处理中，请稍候...');
            return;
        }
        
        await sendToAI(currentVector);
    });
    
    // 重新录制按钮
    document.getElementById('retryBtn')?.addEventListener('click', function() {
        currentVector = null;
        feedbackService.showText('等待识别...', document.getElementById('userSignResult'));
    });
    
    async function sendToAI(landmarksVector) {
        isProcessing = true;
        feedbackService.showLoading(document.getElementById('userSignResult'));
        feedbackService.showLoading(document.getElementById('aiTextMessage'));
        
        try {
            const result = await apiClient.chatWithAI(landmarksVector, user_id);
            
            // 显示用户识别结果
            if (result.recognized_text) {
                feedbackService.showText(result.recognized_text, document.getElementById('userSignResult'));
            }
            
            // 显示AI回复
            if (result.ai_reply) {
                feedbackService.showText(result.ai_reply, document.getElementById('aiTextMessage'));
                // 语音播报AI回复
                await feedbackService.speak(result.ai_reply);
            }
            
            // 更新对话历史
            updateDialogueHistory(result);
            
        } catch (error) {
            console.error('AI对话失败:', error);
            feedbackService.showError('对话失败，请重试', document.getElementById('aiTextMessage'));
        } finally {
            isProcessing = false;
        }
    }
    
    function updateDialogueHistory(result) {
        const historyList = document.getElementById('dialogueHistoryList');
        if (!historyList) return;
        
        const historyItem = document.createElement('div');
        historyItem.className = 'history-item';
        historyItem.innerHTML = `
            <div class="user-message">用户: ${result.recognized_text || '[未知手势]'}</div>
            <div class="ai-message">AI: ${result.ai_reply || '无回复'}</div>
        `;
        
        historyList.insertBefore(historyItem, historyList.firstChild);
        
        // 限制历史记录数量
        while (historyList.children.length > 10) {
            historyList.removeChild(historyList.lastChild);
        }
    }
}

