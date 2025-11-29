// API客户端 - 与后端通信
class APIClient {
    constructor(baseURL = '') {
        this.baseURL = baseURL;
    }
    
    /**
     * 从video元素捕获图像并转换为base64
     * @param {HTMLVideoElement} videoElement 视频元素
     * @returns {string} base64编码的图像数据（不含前缀）
     */
    captureImageFromVideo(videoElement) {
        const canvas = document.createElement('canvas');
        canvas.width = videoElement.videoWidth;
        canvas.height = videoElement.videoHeight;
        const ctx = canvas.getContext('2d');
        ctx.drawImage(videoElement, 0, 0);
        
        const imageData = canvas.toDataURL('image/jpeg', 0.8);
        // 移除 data:image/jpeg;base64, 前缀
        return imageData.split(',')[1];
    }
    
    /**
     * 手势识别接口（接收关键点向量）
     * @param {Array<number>} landmarksVector 42维关键点向量
     * @returns {Promise<Object>} 识别结果
     */
    async recognizeGesture(landmarksVector) {
        try {
            const response = await fetch(`${this.baseURL}/api/translation/recognize`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    landmarks_vector: landmarksVector
                })
            });
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            return await response.json();
        } catch (error) {
            console.error('识别请求失败:', error);
            throw error;
        }
    }
    
    /**
     * 创建新的对话会话
     * @returns {Promise<Object>} 会话信息（包含chat_id）
     */
    async createSession() {
        try {
            const response = await fetch(`${this.baseURL}/api/session/create`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({})
            });
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            return await response.json();
        } catch (error) {
            console.error('创建会话失败:', error);
            throw error;
        }
    }
    
    /**
     * AI对话接口（非流式，文本输入）
     * @param {string} message 用户消息
     * @param {string} chat_id 对话ID（必须）
     * @returns {Promise<Object>} AI回复
     */
    async chatWithText(message, chat_id) {
        try {
            const response = await fetch(`${this.baseURL}/api/dialogue/invoke`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    message: message,
                    chat_id: chat_id
                })
            });
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            return await response.json();
        } catch (error) {
            console.error('AI对话请求失败:', error);
            throw error;
        }
    }
    
    /**
     * AI对话接口（流式，文本输入）
     * @param {string} message 用户消息
     * @param {string} chat_id 对话ID（必须）
     * @param {Function} onChunk 接收流式数据的回调函数 (chunk: string) => void
     * @param {Function} onComplete 流式完成时的回调函数 (fullText: string) => void
     * @param {Function} onError 错误回调函数 (error: Error) => void
     */
    async streamChatWithText(message, chat_id, onChunk, onComplete, onError) {
        try {
            const response = await fetch(`${this.baseURL}/api/dialogue/stream`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    message: message,
                    chat_id: chat_id
                })
            });
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            const reader = response.body.getReader();
            const decoder = new TextDecoder();
            let fullText = '';
            let buffer = '';
            
            while (true) {
                const { done, value } = await reader.read();
                
                if (done) {
                    break;
                }
                
                buffer += decoder.decode(value, { stream: true });
                const lines = buffer.split('\n');
                buffer = lines.pop() || ''; // 保留最后一个不完整的行
                
                for (const line of lines) {
                    if (line.startsWith('data: ')) {
                        const data = line.slice(6).trim();
                        if (!data) continue;
                        
                        try {
                            const json = JSON.parse(data);
                            
                            // 检查状态
                            if (json.status === 'done') {
                                if (onComplete) {
                                    // 传递chat_id（如果后端返回了）
                                    onComplete(fullText, json.chat_id);
                                }
                                return;
                            } else if (json.status === 'error') {
                                if (onError) {
                                    onError(new Error(json.content || '未知错误'));
                                }
                                return;
                            } else if (json.status === 'streaming' && json.content) {
                                fullText += json.content;
                                if (onChunk) {
                                    onChunk(json.content);
                                }
                            }
                        } catch (e) {
                            // 忽略JSON解析错误
                            console.warn('解析流式数据失败:', e, data);
                        }
                    }
                }
            }
            
            if (onComplete) {
                onComplete(fullText);
            }
        } catch (error) {
            console.error('流式AI对话请求失败:', error);
            if (onError) {
                onError(error);
            } else {
                throw error;
            }
        }
    }
    
    /**
     * 获取所有对话列表
     * @returns {Promise<Object>} 对话列表
     */
    async getChatList() {
        try {
            const response = await fetch(`${this.baseURL}/api/session/chats`, {
                method: 'GET'
            });
            return await response.json();
        } catch (error) {
            console.error('获取对话列表失败:', error);
            return { status: 'error', chats: [], message: error.message };
        }
    }
    
    /**
     * 获取指定对话的所有消息
     * @param {string} chat_id 对话ID
     * @returns {Promise<Object>} 对话消息
     */
    async getChatMessages(chat_id) {
        try {
            const response = await fetch(`${this.baseURL}/api/session/chats/${chat_id}/messages`, {
                method: 'GET'
            });
            return await response.json();
        } catch (error) {
            console.error('获取对话消息失败:', error);
            return { status: 'error', messages: [], message: error.message };
        }
    }
    
    /**
     * 删除指定对话
     * @param {string} chat_id 对话ID
     * @returns {Promise<Object>} 删除结果
     */
    async deleteChat(chat_id) {
        try {
            const response = await fetch(`${this.baseURL}/api/session/chats/${chat_id}`, {
                method: 'DELETE'
            });
            return await response.json();
        } catch (error) {
            console.error('删除对话失败:', error);
            return { status: 'error', message: error.message };
        }
    }
    
    /**
     * Agent对话接口（非流式，文本输入）
     * @param {string} message 用户消息
     * @param {string} chat_id 对话ID（必须）
     * @returns {Promise<Object>} AI回复
     */
    async chatWithTextAgent(message, chat_id) {
        try {
            const response = await fetch(`${this.baseURL}/api/agent/invoke`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    message: message,
                    chat_id: chat_id
                })
            });
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            return await response.json();
        } catch (error) {
            console.error('Agent对话请求失败:', error);
            throw error;
        }
    }
    
    /**
     * Agent对话接口（流式，文本输入）
     * @param {string} message 用户消息
     * @param {string} chat_id 对话ID（必须）
     * @param {Function} onChunk 接收流式数据的回调函数 (chunk: string) => void
     * @param {Function} onComplete 流式完成时的回调函数 (fullText: string, chat_id?: string) => void
     * @param {Function} onError 错误回调函数 (error: Error) => void
     */
    async streamChatWithTextAgent(message, chat_id, onChunk, onComplete, onError) {
        try {
            const response = await fetch(`${this.baseURL}/api/agent/stream`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    message: message,
                    chat_id: chat_id
                })
            });
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            const reader = response.body.getReader();
            const decoder = new TextDecoder();
            let fullText = '';
            let buffer = '';
            
            while (true) {
                const { done, value } = await reader.read();
                
                if (done) {
                    break;
                }
                
                buffer += decoder.decode(value, { stream: true });
                const lines = buffer.split('\n');
                buffer = lines.pop() || ''; // 保留最后一个不完整的行
                
                for (const line of lines) {
                    if (line.startsWith('data: ')) {
                        const data = line.slice(6).trim();
                        if (!data) continue;
                        
                        try {
                            const json = JSON.parse(data);
                            
                            // 检查状态
                            if (json.status === 'done') {
                                if (onComplete) {
                                    // 传递chat_id（如果后端返回了）
                                    onComplete(fullText, json.chat_id);
                                }
                                return;
                            } else if (json.status === 'error') {
                                if (onError) {
                                    onError(new Error(json.content || '未知错误'));
                                }
                                return;
                            } else if (json.status === 'streaming' && json.content) {
                                fullText += json.content;
                                if (onChunk) {
                                    onChunk(json.content);
                                }
                            }
                        } catch (e) {
                            // 忽略JSON解析错误
                            console.warn('解析流式数据失败:', e, data);
                        }
                    }
                }
            }
            
            if (onComplete) {
                onComplete(fullText);
            }
        } catch (error) {
            console.error('流式Agent对话请求失败:', error);
            if (onError) {
                onError(error);
            } else {
                throw error;
            }
        }
    }
    
    /**
     * 健康检查
     * @returns {Promise<Object>} 服务状态
     */
    async healthCheck() {
        try {
            const response = await fetch(`${this.baseURL}/health`, {
                method: 'GET'
            });
            return await response.json();
        } catch (error) {
            console.error('健康检查失败:', error);
            return { status: 'error', message: error.message };
        }
    }
}

// 全局API客户端实例
const apiClient = new APIClient();

