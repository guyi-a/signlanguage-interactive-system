// 反馈显示模块（文字、语音、动画）
class FeedbackService {
    constructor() {
        this.audioContext = null;
        this.currentAudio = null;
    }
    
    /**
     * 显示文字反馈
     * @param {string} text 文字内容
     * @param {HTMLElement} targetElement 目标元素
     */
    showText(text, targetElement) {
        if (targetElement) {
            targetElement.textContent = text;
            targetElement.style.display = 'block';
        }
    }
    
    /**
     * 语音播报（使用Web Speech API）
     * @param {string} text 要播报的文字
     * @param {string} lang 语言（默认'zh-CN'）
     */
    async speak(text, lang = 'zh-CN') {
        if (!('speechSynthesis' in window)) {
            console.warn('浏览器不支持语音合成');
            return;
        }
        
        // 停止当前播放
        if (this.currentAudio) {
            window.speechSynthesis.cancel();
        }
        
        return new Promise((resolve) => {
            const utterance = new SpeechSynthesisUtterance(text);
            utterance.lang = lang;
            utterance.rate = 1.0;  // 语速
            utterance.pitch = 1.0;  // 音调
            utterance.volume = 1.0;  // 音量
            
            utterance.onend = () => {
                this.currentAudio = null;
                resolve();
            };
            
            utterance.onerror = (error) => {
                console.error('语音播报失败:', error);
                this.currentAudio = null;
                resolve();
            };
            
            this.currentAudio = utterance;
            window.speechSynthesis.speak(utterance);
        });
    }
    
    /**
     * 停止语音播报
     */
    stopSpeaking() {
        if (window.speechSynthesis) {
            window.speechSynthesis.cancel();
            this.currentAudio = null;
        }
    }
    
    /**
     * 显示手语动画（占位，后续实现）
     * @param {string} gestureName 手势名称
     * @param {HTMLElement} canvasElement Canvas元素
     */
    showSignLanguageAnimation(gestureName, canvasElement) {
        // TODO: 实现手语动画播放
        console.log('显示手语动画:', gestureName);
    }
    
    /**
     * 显示识别结果（带置信度）
     * @param {Object} result 识别结果 {text, confidence, sign_name}
     * @param {HTMLElement} targetElement 目标元素
     */
    showRecognitionResult(result, targetElement) {
        if (!targetElement) return;
        
        if (result.confidence && result.confidence > 0) {
            const confidencePercent = (result.confidence * 100).toFixed(1);
            targetElement.innerHTML = `
                <div class="result-text">${result.text || result.recognized_text || '[未知手势]'}</div>
                <div class="result-confidence">置信度: ${confidencePercent}%</div>
            `;
        } else {
            targetElement.textContent = result.text || result.recognized_text || '[未知手势]';
        }
    }
    
    /**
     * 显示学习反馈
     * @param {Object} feedback 反馈数据 {similarity, suggestions, differences}
     * @param {HTMLElement} targetElement 目标元素
     */
    showLearningFeedback(feedback, targetElement) {
        if (!targetElement) return;
        
        const similarityPercent = (feedback.similarity * 100).toFixed(1);
        let html = `
            <div class="similarity-display">
                <strong>相似度: ${similarityPercent}%</strong>
            </div>
        `;
        
        if (feedback.suggestions && feedback.suggestions.length > 0) {
            html += '<ul class="suggestions-list">';
            feedback.suggestions.forEach(suggestion => {
                html += `<li>${suggestion}</li>`;
            });
            html += '</ul>';
        }
        
        targetElement.innerHTML = html;
    }
    
    /**
     * 显示错误信息
     * @param {string} message 错误信息
     * @param {HTMLElement} targetElement 目标元素
     */
    showError(message, targetElement) {
        if (targetElement) {
            targetElement.textContent = `错误: ${message}`;
            targetElement.style.color = '#e74c3c';
        }
    }
    
    /**
     * 显示加载状态
     * @param {HTMLElement} targetElement 目标元素
     */
    showLoading(targetElement) {
        if (targetElement) {
            targetElement.textContent = '处理中...';
            targetElement.style.color = '#3498db';
        }
    }
}

// 全局反馈服务实例
const feedbackService = new FeedbackService();

