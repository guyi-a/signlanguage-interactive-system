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
     * @param {Array<number>} landmarksVector 63维关键点向量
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
     * 手势序列翻译接口（接收关键点向量序列）
     * @param {Array<Array<number>>} vectorsSequence 连续多帧的63维关键点向量数组
     * @returns {Promise<Object>} 翻译结果
     */
    async translateSequence(vectorsSequence) {
        try {
            const response = await fetch(`${this.baseURL}/api/translation/translate`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    vectors_sequence: vectorsSequence
                })
            });
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            return await response.json();
        } catch (error) {
            console.error('翻译请求失败:', error);
            throw error;
        }
    }
    
    /**
     * AI对话接口（接收关键点向量）
     * @param {Array<number>} landmarksVector 63维关键点向量
     * @param {string} user_id 用户ID
     * @returns {Promise<Object>} AI回复
     */
    async chatWithAI(landmarksVector, user_id = 'default') {
        try {
            const response = await fetch(`${this.baseURL}/api/dialogue/chat`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    landmarks_vector: landmarksVector,
                    user_id: user_id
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
     * 学习模式：获取标准手势模板
     * @param {string} gestureName 手势名称
     * @returns {Promise<Object>} 标准模板
     */
    async getStandardGesture(gestureName) {
        try {
            const response = await fetch(`${this.baseURL}/api/learning/template/${gestureName}`, {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                }
            });
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            return await response.json();
        } catch (error) {
            console.error('获取标准手势失败:', error);
            throw error;
        }
    }
    
    /**
     * 学习模式：对比用户手势与标准手势（接收关键点向量）
     * @param {Array<number>} landmarksVector 63维关键点向量
     * @param {string} gestureName 标准手势名称
     * @returns {Promise<Object>} 对比结果
     */
    async compareGesture(landmarksVector, gestureName) {
        try {
            const response = await fetch(`${this.baseURL}/api/learning/compare`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    landmarks_vector: landmarksVector,
                    gesture_name: gestureName
                })
            });
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            return await response.json();
        } catch (error) {
            console.error('手势对比失败:', error);
            throw error;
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

